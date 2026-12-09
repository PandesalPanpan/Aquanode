#include "transport.h"
#include "config.h"
#include "clock.h"
#include "mqtt_config.h"
#include "wifi_setup.h"

#include <ArduinoJson.h>
#include <Preferences.h>
#include <WiFi.h>
#include <atomic>
#include <errno.h>
#include <esp_system.h>
#include <mqtt_client.h>

// Declared directly instead of #include <esp_crt_bundle.h>: in Arduino-ESP32, WiFiClientSecure ships a
// header of the same name that shadows ESP-IDF's header and renames the function. Linking directly to
// ESP-IDF's esp_crt_bundle_attach uses the full root CA bundle already embedded in libmbedtls.a.
extern "C" esp_err_t esp_crt_bundle_attach(void* conf);

#ifndef AQUANODE_MQTT_URI
#define AQUANODE_MQTT_URI ""
#endif
#ifndef AQUANODE_MQTT_USERNAME
#define AQUANODE_MQTT_USERNAME ""
#endif
#ifndef AQUANODE_MQTT_PASSWORD
#define AQUANODE_MQTT_PASSWORD ""
#endif
#ifndef AQUANODE_MQTT_CA
#define AQUANODE_MQTT_CA ""
#endif

static constexpr size_t MESSAGE_BYTES = 1536;
static constexpr size_t COMMAND_ID_BYTES = 25;

struct IncomingMessage {
  bool settings;
  char payload[MESSAGE_BYTES];
};

enum class CommandOutcome : uint8_t { empty, claimed, done, expired, failed };
struct CommandRecord {
  uint64_t ts;
  char id[COMMAND_ID_BYTES];
  CommandOutcome outcome;
};

static SettingsHandler settingsCb;
static CommandHandler commandCb;
static esp_mqtt_client_handle_t mqtt;
static QueueHandle_t incoming;
static std::atomic<bool> connected{false};
static std::atomic<uint8_t> lastMqttError{static_cast<uint8_t>(mqttcfg::ErrorKind::none)};
static std::atomic<int> lastMqttErrno{0};
static Preferences ledger;
static bool ledgerReady;
static CommandRecord commands[24] = {};
static uint32_t bootIdHigh, bootIdLow, sequence;
static uint32_t lastMqttStartTry;
static bool mqttStarted;
static String lastSettings;
static bool bootPending = true;

// Active MQTT config & topics (updated only while the MQTT task is stopped).
static mqttcfg::Config activeCfg;
static bool activeConfigured = false;
static bool usingSavedCfg = false;
static mqttcfg::TlsMode activeTlsMode = mqttcfg::TlsMode::none;
static String topicPrefix;
static String settingsTopic;
static String commandsTopic;
static String clientId;

static bool validId(const char* id) {
  size_t length = strlen(id);
  return length > 0 && length < COMMAND_ID_BYTES &&
    strspn(id, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-") == length;
}

static bool expired(uint64_t ts, uint64_t now) {
  return ts > now ? ts - now > 30000 : now - ts >= COMMAND_EXPIRE_MS;
}

static bool saveLedger() {
  return ledgerReady && ledger.putBytes("recent", commands, sizeof(commands)) == sizeof(commands);
}

static const char* const COMMAND_TYPES[] = {
  "feed_now", "pump_on", "pump_off", "cal_turbidity", "cal_ph", "cal_reset_turbidity", "cal_reset_ph",
};

bool knownCommand(const char* type) {
  for (const char* known : COMMAND_TYPES) if (strcmp(type, known) == 0) return true;
  return false;
}

static const char* commandResult(const char* id, const char* type, uint64_t ts, float arg, String& reason) {
  CommandRecord* slot = nullptr;
  const uint64_t now = nowMs();
  for (CommandRecord& entry : commands) {
    if (entry.outcome != CommandOutcome::empty && strcmp(entry.id, id) == 0) {
      switch (entry.outcome) {
        case CommandOutcome::done: return "done";
        case CommandOutcome::expired: return "expired";
        case CommandOutcome::failed: reason = "already tried: it did not work"; return "failed";
        default: return "uncertain";
      }
    }
    if (!slot && (entry.outcome == CommandOutcome::empty || expired(entry.ts, now))) slot = &entry;
  }
  if (expired(ts, now)) return "expired";
  if (!strncmp(type, "cal_", 4) && now > ts && now - ts > CAL_COMMAND_EXPIRE_MS) return "expired";
  if (!knownCommand(type)) { reason = "this firmware does not know that command"; return "failed"; }
  if (!slot) return "failed";

  // Claim before moving hardware. A reset between claim and completion makes the outcome uncertain.
  const CommandRecord previous = *slot;
  *slot = {};
  slot->ts = ts;
  strlcpy(slot->id, id, sizeof(slot->id));
  slot->outcome = CommandOutcome::claimed;
  if (!saveLedger()) {
    *slot = previous;
    return "failed";
  }

  const char* result = commandCb(type, ts, arg, reason);
  slot->outcome = !strcmp(result, "done") ? CommandOutcome::done
                : !strcmp(result, "failed") ? CommandOutcome::failed : CommandOutcome::expired;
  if (!saveLedger()) {
    slot->outcome = CommandOutcome::claimed;
    return "uncertain";
  }
  return result;
}

static bool publish(const char* topic, const JsonDocument& document) {
  if (!transportReady()) return false;
  const String fullTopic = topicPrefix + topic;
  String body;
  serializeJson(document, body);
  return esp_mqtt_client_enqueue(mqtt, fullTopic.c_str(), body.c_str(), body.length(), 1, 0, true) >= 0;
}

static void receiveMessage(esp_mqtt_event_handle_t event) {
  // The MQTT task owns this assembly buffer. Callbacks run on the Arduino loop after queueing.
  static IncomingMessage message;
  static bool receiving;
  if (event->current_data_offset == 0) {
    const String topic(event->topic, event->topic_len);
    message.settings = topic == settingsTopic;
    receiving = (message.settings || topic == commandsTopic) &&
      event->total_data_len > 0 && event->total_data_len < sizeof(message.payload);
  }
  if (!receiving) return;
  memcpy(message.payload + event->current_data_offset, event->data, event->data_len);
  const size_t end = event->current_data_offset + event->data_len;
  if (end == event->total_data_len) {
    message.payload[end] = '\0';
    if (xQueueSend(incoming, &message, 0) != pdTRUE) Serial.println("[mqtt] inbox full");
    receiving = false;
  }
}

static mqttcfg::ErrorKind classifyError(const esp_mqtt_error_codes_t* err, int& sockErr) {
  sockErr = 0;
  if (!err) return mqttcfg::ErrorKind::networkError;
  if (err->error_type == MQTT_ERROR_TYPE_CONNECTION_REFUSED) {
    switch (err->connect_return_code) {
      case MQTT_CONNECTION_REFUSE_BAD_USERNAME:       return mqttcfg::ErrorKind::badCredentials;
      case MQTT_CONNECTION_REFUSE_NOT_AUTHORIZED:     return mqttcfg::ErrorKind::notAuthorized;
      case MQTT_CONNECTION_REFUSE_ID_REJECTED:        return mqttcfg::ErrorKind::idRejected;
      case MQTT_CONNECTION_REFUSE_SERVER_UNAVAILABLE: return mqttcfg::ErrorKind::serverUnavailable;
      case MQTT_CONNECTION_REFUSE_PROTOCOL:           return mqttcfg::ErrorKind::protocolMismatch;
      default:                                        return mqttcfg::ErrorKind::notAuthorized;
    }
  }
  if (err->error_type == MQTT_ERROR_TYPE_TCP_TRANSPORT) {
    if (err->esp_tls_cert_verify_flags != 0) return mqttcfg::ErrorKind::tlsCertFailed;
    sockErr = err->esp_transport_sock_errno;
    if (sockErr == ECONNREFUSED) return mqttcfg::ErrorKind::connRefused;
    if (sockErr == EHOSTUNREACH || sockErr == ENETUNREACH) return mqttcfg::ErrorKind::hostUnreachable;
    if (sockErr == ETIMEDOUT || sockErr == EAGAIN) return mqttcfg::ErrorKind::timedOut;
    if (err->esp_tls_last_esp_err != 0 || err->esp_tls_stack_err != 0) return mqttcfg::ErrorKind::tlsHandshakeFailed;
    return mqttcfg::ErrorKind::networkError;
  }
  return mqttcfg::ErrorKind::networkError;
}

static void onMqttEvent(void*, esp_event_base_t, int32_t id, void* data) {
  const auto event = static_cast<esp_mqtt_event_handle_t>(data);
  switch (id) {
    case MQTT_EVENT_CONNECTED:
      esp_mqtt_client_subscribe(event->client, settingsTopic.c_str(), 1);
      esp_mqtt_client_subscribe(event->client, commandsTopic.c_str(), 1);
      lastMqttError = static_cast<uint8_t>(mqttcfg::ErrorKind::none);
      lastMqttErrno = 0;
      connected = true;
      Serial.println("[mqtt] connected");
      break;
    case MQTT_EVENT_DISCONNECTED:
      connected = false;
      Serial.println("[mqtt] disconnected");
      break;
    case MQTT_EVENT_ERROR: {
      int sockErr = 0;
      const mqttcfg::ErrorKind kind = classifyError(event->error_handle, sockErr);
      lastMqttError = static_cast<uint8_t>(kind);
      lastMqttErrno = sockErr;
      Serial.printf("[mqtt] error: %s (errno %d)\n", mqttcfg::errorText(kind), sockErr);
      break;
    }
    case MQTT_EVENT_DATA:
      receiveMessage(event);
      break;
  }
}

static mqttcfg::Config builtInMqttConfig() {
  mqttcfg::Config c;
  strlcpy(c.uri, AQUANODE_MQTT_URI, sizeof(c.uri));
  strlcpy(c.user, AQUANODE_MQTT_USERNAME, sizeof(c.user));
  strlcpy(c.pass, AQUANODE_MQTT_PASSWORD, sizeof(c.pass));
  strlcpy(c.deviceId, DEVICE_ID, sizeof(c.deviceId));
  return c;
}

static bool loadSavedMqtt(mqttcfg::Config& out) {
  Preferences p;
  if (!p.begin("aq-mqtt", true)) return false;
  const bool custom = p.getBool("custom", false);
  if (!custom) { p.end(); return false; }
  String uri = p.getString("uri", "");
  String user = p.getString("user", "");
  String pass = p.getString("pass", "");
  String dev = p.getString("dev", "");
  p.end();
  return mqttcfg::makeConfig(uri.c_str(), user.c_str(), pass.c_str(), dev.c_str(), DEVICE_ID, out);
}

bool mqttConfigHasSaved() {
  mqttcfg::Config saved;
  return loadSavedMqtt(saved);
}

bool mqttConfigActive(mqttcfg::Config& out, bool& usingSaved) {
  mqttcfg::Config saved;
  const bool hasSaved = loadSavedMqtt(saved);
  return mqttcfg::resolveConfig(hasSaved, saved, builtInMqttConfig(), out, usingSaved);
}

static void teardownMqtt() {
  if (mqtt) {
    if (mqttStarted) esp_mqtt_client_stop(mqtt);
    esp_mqtt_client_destroy(mqtt);
    mqtt = nullptr;
  }
  connected = false;
  lastMqttError = static_cast<uint8_t>(mqttcfg::ErrorKind::none);
  lastMqttErrno = 0;
  mqttStarted = false;
  lastMqttStartTry = 0;
  lastSettings = "";
  bootPending = true;
  if (incoming) xQueueReset(incoming);
}

static void configureMqtt() {
  activeConfigured = mqttConfigActive(activeCfg, usingSavedCfg);
  if (!activeConfigured) {
    activeTlsMode = mqttcfg::TlsMode::none;
    Serial.println("[mqtt] no broker configured (set AQUANODE_MQTT_URI in secrets.h or use Setup Mode -> Advanced MQTT)");
    return;
  }
  if (!incoming) incoming = xQueueCreate(4, sizeof(IncomingMessage));
  if (!incoming) return;

  topicPrefix = String("aquanode/") + activeCfg.deviceId + "/";
  settingsTopic = topicPrefix + "settings";
  commandsTopic = topicPrefix + "commands";
  clientId = String("aquanode-esp32-") + activeCfg.deviceId;
  activeTlsMode = mqttcfg::chooseTlsMode(activeCfg.uri, AQUANODE_MQTT_URI, AQUANODE_MQTT_CA);

  esp_mqtt_client_config_t config = {};
  config.uri = activeCfg.uri;
  if (activeTlsMode == mqttcfg::TlsMode::customCa) {
    config.cert_pem = AQUANODE_MQTT_CA;
  } else if (activeTlsMode == mqttcfg::TlsMode::caBundle) {
    config.crt_bundle_attach = esp_crt_bundle_attach;
  }
  if (activeCfg.user[0]) config.username = activeCfg.user;
  if (activeCfg.pass[0]) config.password = activeCfg.pass;
  config.client_id = clientId.c_str();
  config.keepalive = 15;
  config.network_timeout_ms = 10000;
  config.reconnect_timeout_ms = 3000;
  config.protocol_ver = MQTT_PROTOCOL_V_3_1_1;
  mqtt = esp_mqtt_client_init(&config);
  if (mqtt) esp_mqtt_client_register_event(mqtt, MQTT_EVENT_ANY, onMqttEvent, nullptr);
  Serial.printf("[mqtt] broker %s | device %s | %s | source: %s\n",
                activeCfg.uri, activeCfg.deviceId, mqttcfg::tlsModeText(activeTlsMode),
                usingSavedCfg ? "saved (NVS)" : "built-in");
}

void mqttReload() {
#if ENABLE_CLOUD
  teardownMqtt();
  configureMqtt();
#endif
}

bool mqttConfigSave(const char* uri, const char* user, const char* pass, bool clearPass, const char* deviceId) {
  mqttcfg::Config current;
  bool wasSaved = false;
  mqttConfigActive(current, wasSaved);
  mqttcfg::Config updated;
  if (!mqttcfg::applyFormUpdate(current, uri, user, pass, clearPass, deviceId, DEVICE_ID, updated)) return false;
  Preferences p;
  if (!p.begin("aq-mqtt", false)) return false;
  p.putBool("custom", true);
  p.putString("uri", updated.uri);
  p.putString("user", updated.user);
  p.putString("pass", updated.pass);
  p.putString("dev", updated.deviceId);
  p.end();
  Serial.printf("[mqtt] saved broker \"%s\" (device \"%s\") to flash\n", updated.uri, updated.deviceId);
  mqttReload();
  return true;
}

void mqttConfigReset() {
  Preferences p;
  if (p.begin("aq-mqtt", false)) {
    p.clear();
    p.end();
  }
  Serial.println("[mqtt] saved broker cleared; using built-in defaults");
  mqttReload();
}

MqttStatus mqttStatus() {
  MqttStatus s;
  mqttcfg::Config cfg;
  s.configured = mqttConfigActive(cfg, s.usingSaved);
  s.tlsMode = s.configured ? mqttcfg::chooseTlsMode(cfg.uri, AQUANODE_MQTT_URI, AQUANODE_MQTT_CA)
                           : mqttcfg::TlsMode::none;
  s.lastError = static_cast<mqttcfg::ErrorKind>(lastMqttError.load());
  s.lastErrno = lastMqttErrno.load();
  s.state = mqttcfg::computeConnState(s.configured, wifiConnected(), clockSynced(), connected.load(), s.lastError);
  return s;
}

void mqttPrint() {
  mqttcfg::Config cfg;
  bool saved = false;
  if (!mqttConfigActive(cfg, saved)) {
    Serial.println("[mqtt] not configured (use Setup Mode -> Advanced MQTT, or set secrets.h)");
    return;
  }
  const MqttStatus st = mqttStatus();
  Serial.printf("[mqtt] %s | broker %s | user %s | pass %s | device %s | %s | source: %s\n",
                mqttcfg::connStateText(st.state),
                cfg.uri,
                cfg.user[0] ? cfg.user : "(none)",
                cfg.pass[0] ? "(set)" : "(none)",
                cfg.deviceId,
                mqttcfg::tlsModeText(st.tlsMode),
                saved ? "saved (NVS)" : "built-in");
  if (st.lastError != mqttcfg::ErrorKind::none) {
    Serial.printf("[mqtt] last error: %s (errno %d)\n", mqttcfg::errorText(st.lastError), st.lastErrno);
  }
}

void transportBegin(SettingsHandler onSettings, CommandHandler onCommand) {
  settingsCb = onSettings;
  commandCb = onCommand;
#if ENABLE_CLOUD
  bootIdHigh = esp_random();
  bootIdLow = esp_random();
  ledgerReady = ledger.begin("aq-commands");
  if (ledgerReady && ledger.isKey("recent") &&
      ledger.getBytes("recent", commands, sizeof(commands)) != sizeof(commands)) {
    ledgerReady = false;
  }
  if (!ledgerReady) Serial.println("[mqtt] command storage unavailable");

  wifiBegin();   // saved Wi-Fi, or Setup Mode when none is saved
  configTzTime(TZ_INFO, "pool.ntp.org", "time.google.com");
  configureMqtt();
#else
  Serial.println("[cloud] disabled (ENABLE_CLOUD 0)");
#endif
}

bool transportReady() {
  return connected && WiFi.status() == WL_CONNECTED && clockSynced();
}

static void applyMessage(const IncomingMessage& message) {
  if (message.settings) {
    if (lastSettings != message.payload) {
      lastSettings = message.payload;
      settingsCb(lastSettings);
    }
    return;
  }
  JsonDocument document;
  if (deserializeJson(document, message.payload)) return;
  const char* id = document["id"] | "";
  if (!validId(id) || !document["ts"].is<uint64_t>()) return;
  const float arg = document["buffer"].is<float>() ? document["buffer"].as<float>() : NAN;
  String reason;
  const char* result = commandResult(id, document["type"] | "", document["ts"].as<uint64_t>(), arg, reason);
  JsonDocument response;
  response["id"] = id;
  response["status"] = result;
  response["doneTs"] = nowMs();
  if (reason.length()) response["reason"] = reason;
  publish("command-results", response);
}

void transportLoop() {
#if ENABLE_CLOUD
  wifiLoop();    // reconnects, BOOT button, setup page
  if (!wifiConnected()) return;
  if (!mqtt || !clockSynced()) return;   // never publish with a guessed clock
  if (!mqttStarted && (lastMqttStartTry == 0 || millis() - lastMqttStartTry >= 3000)) {
    lastMqttStartTry = millis();
    mqttStarted = esp_mqtt_client_start(mqtt) == ESP_OK;
  }
  if (!transportReady()) return;
  if (bootPending) {
    JsonDocument event;
    event["id"] = String(bootIdHigh, HEX) + "-" + String(bootIdLow, HEX) + "-0";
    event["type"] = "boot";
    event["reason"] = FW_VERSION;
    event["ts"] = nowMs();
    bootPending = !publish("events", event);
  }
  IncomingMessage message;
  if (xQueueReceive(incoming, &message, 0) == pdTRUE) applyMessage(message);
#endif
}

static String sampleId() {
  char id[COMMAND_ID_BYTES];
  snprintf(id, sizeof(id), "%08lx%08lx%08lx",
           (unsigned long)bootIdHigh, (unsigned long)bootIdLow, (unsigned long)++sequence);
  return String(id);
}

static void setNum(JsonDocument& document, const char* key, float value) {
  if (isnan(value)) document[key] = nullptr;
  else document[key] = value;
}

void sendReading(const Reading& r) {
  if (!transportReady()) return;
  JsonDocument document;
  document["id"] = sampleId();
  setNum(document, "ph", r.ph);
  setNum(document, "tempC", r.tempC);
  setNum(document, "turbidityNTU", r.turbidityNTU);
  setNum(document, "turbidityV", r.turbidityV);
  setNum(document, "phV", r.phV);
  document["ts"] = r.ts;
  publish("readings", document);
}

void sendStatus(const Status& s) {
  if (!transportReady()) return;
  JsonDocument document;
  document["online"] = true;
  document["lastSeen"] = nowMs();
  document["pumpOn"] = s.pumpOn;
  document["fw"] = FW_VERSION;
  document["wifi"] = WiFi.SSID();
  document["ip"] = WiFi.localIP().toString();
  if (s.lastFeedTs) document["lastFeedTs"] = s.lastFeedTs;
  // Calibration (measured and kept by the device). ts 0 = never calibrated, config.h values in use.
  const Calibration& c = s.cal;
  JsonObject turb = document["cal"]["turbidity"].to<JsonObject>();
  turb["offsetV"] = c.turbOffsetV;
  if (!isnan(c.turbClearV)) turb["clearV"] = c.turbClearV;
  if (c.turbTs) turb["ts"] = c.turbTs;
  JsonObject ph = document["cal"]["ph"].to<JsonObject>();
  ph["slope"] = c.phSlope;
  ph["offset"] = c.phOffset;
  if (c.phTs) ph["ts"] = c.phTs;
  JsonArray points = ph["points"].to<JsonArray>();
  for (uint8_t i = 0; i < c.phCount; i++) {
    JsonObject point = points.add<JsonObject>();
    point["buffer"] = c.ph[i].buffer;
    point["v"] = c.ph[i].v;
    point["ts"] = c.ph[i].ts;
  }
  publish("status", document);
}

void sendAlert(const char* metric, float value, const Range& r, uint64_t ts) {
  if (!transportReady()) return;
  JsonDocument document;
  document["id"] = sampleId();
  document["metric"] = metric;
  document["value"] = value;
  setNum(document, "min", r.min);
  setNum(document, "max", r.max);
  document["ts"] = ts;
  publish("alerts", document);
}

void sendEvent(const char* type, const String& reason) {
  Serial.printf("[event] %s %s\n", type, reason.c_str());
  if (!transportReady()) return;
  JsonDocument document;
  document["id"] = sampleId();
  document["type"] = type;
  document["ts"] = nowMs();
  if (reason.length()) document["reason"] = reason;
  publish("events", document);
}
