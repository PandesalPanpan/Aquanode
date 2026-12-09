// Wi-Fi and Setup Mode on the ESP32. The decisions live in wifi_setup_logic.h (tested in firmware/test/);
// this file only drives the radio, flash, the BOOT button and the setup page.
#include "wifi_setup.h"
#include "wifi_setup_logic.h"
#include "clock.h"
#include "mqtt_config.h"
#include "config.h"

#include <Arduino.h>
#include <ArduinoJson.h>
#include <DNSServer.h>
#include <ESPmDNS.h>
#include <Preferences.h>
#include <WebServer.h>
#include <WiFi.h>
#include <utility>

using namespace wifisetup;

namespace {

constexpr uint8_t MAX_NETWORKS = 20;
constexpr uint32_t AP_SCAN_DELAY_MS = 1500;   // let AquaNode-Setup beacon before scanning channels
struct ScanEntry { char ssid[SSID_MAX + 1]; int8_t rssi; bool open; };

WebServer server(80);
DNSServer dns;
ScanEntry networks[MAX_NETWORKS];
uint8_t networkCount = 0;
bool scanning = false;
bool pendingScan = false;
uint32_t pendingScanAt = 0;
bool apOpen = false;
bool serverUp = false;
bool lanUp = false;
bool mdnsUp = false;
bool routesReady = false;
bool pendingSetupOpen = false;
uint32_t pendingSetupAt = 0;

class EspRadio : public Radio {
 public:
  bool loadSaved(Credentials& out) override {
    Preferences p;
    if (!p.begin("aq-wifi", true)) return false;
    String ssid = p.getString("ssid", ""), pass = p.getString("pass", "");
    p.end();
    return makeCredentials(ssid.c_str(), pass.c_str(), out);
  }

  void save(const Credentials& c) override {
    Preferences p;
    p.begin("aq-wifi", false);
    p.putString("ssid", c.ssid);
    p.putString("pass", c.pass);
    p.end();
    Serial.printf("[wifi] saved \"%s\"; it is used after every restart\n", c.ssid);
  }

  void forget() override {
    Preferences p;
    p.begin("aq-wifi", false);
    p.clear();
    p.end();
    Serial.println("[wifi] saved Wi-Fi forgotten");
  }

  void join(const Credentials& c) override {
    WiFi.mode(apOpen ? WIFI_AP_STA : WIFI_STA);
    WiFi.setTxPower(WIFI_POWER_11dBm);   // reduce RF current spikes to avoid brownouts on USB/borderline supplies
    WiFi.setAutoReconnect(true);
    WiFi.begin(c.ssid, c.pass);
    Serial.printf("[wifi] joining \"%s\"\n", c.ssid);
  }

  void retry() override { WiFi.reconnect(); }

  void stopJoin() override { WiFi.disconnect(false, false); }

  bool connected() override { return WiFi.status() == WL_CONNECTED; }

  void openAccessPoint() override;
  void closeAccessPoint() override;

  bool phoneConnected() override { return apOpen && WiFi.softAPgetStationNum() > 0; }
};

EspRadio radio;
Controller wifi(radio);
bool loggedConnected = false;
int8_t lastLedState = -1;

void updateStatusLed(uint32_t now) {
#if PIN_STATUS_LED >= 0
  const int8_t on = statusLedOn(wifi.mode(), wifiConnected(), now) ? 1 : 0;
  if (on != lastLedState) {
    lastLedState = on;
    digitalWrite(PIN_STATUS_LED, on ? STATUS_LED_ON : STATUS_LED_OFF);
  }
#else
  (void)now;
#endif
}

void startScan() {
  if (scanning) return;
  WiFi.scanDelete();
  scanning = WiFi.scanNetworks(true) == WIFI_SCAN_RUNNING;
}

// Keeps the strongest entry per name, strongest first. Hidden networks (empty name) are skipped.
void collectScan() {
  if (!scanning) return;
  const int16_t found = WiFi.scanComplete();
  if (found == WIFI_SCAN_RUNNING) return;
  scanning = false;
  if (found < 0) return;
  networkCount = 0;
  for (int16_t i = 0; i < found; i++) {
    const String name = WiFi.SSID(i);
    if (!validSsid(name.c_str())) continue;
    const int8_t rssi = WiFi.RSSI(i);
    ScanEntry* same = nullptr;
    for (uint8_t k = 0; k < networkCount; k++) if (name == networks[k].ssid) same = &networks[k];
    if (same) { if (rssi > same->rssi) same->rssi = rssi; continue; }
    if (networkCount == MAX_NETWORKS) continue;
    ScanEntry& n = networks[networkCount++];
    strlcpy(n.ssid, name.c_str(), sizeof n.ssid);
    n.rssi = rssi;
    n.open = WiFi.encryptionType(i) == WIFI_AUTH_OPEN;
  }
  for (uint8_t a = 1; a < networkCount; a++)
    for (uint8_t b = a; b > 0 && networks[b].rssi > networks[b - 1].rssi; b--) std::swap(networks[b], networks[b - 1]);
  WiFi.scanDelete();
}

const char PAGE_HEAD[] = R"(<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>AquaNode Setup</title><style>
body{font-family:system-ui,sans-serif;max-width:26rem;margin:1.5rem auto;padding:0 1rem;color:#0b2530}
h1{font-size:1.4rem;margin-bottom:.75rem}button,input{font:inherit;width:100%;box-sizing:border-box;padding:.7rem;margin:.25rem 0}
.net{text-align:left;background:#eef6f8;border:1px solid #c6dde3;border-radius:.5rem}
.go{background:#0b7a8a;color:#fff;border:0;border-radius:.5rem}
.alt{background:#eef6f8;color:#0b2530;border:1px solid #c6dde3;border-radius:.5rem}
.bad{color:#b00020}.ok{color:#0b7a50}.warn{color:#9a5b00}small{color:#5a7580}
.card{padding:.75rem;border:1px solid #c6dde3;border-radius:.5rem;background:#f7fbfc;margin-bottom:1rem;font-size:.93rem}
.row{display:flex;justify-content:space-between;gap:.5rem;margin:.2rem 0}
.err{margin:.4rem 0 0;padding:.45rem .6rem;border-radius:.4rem;background:#fdecec;color:#9b1c1c;font-size:.88rem}
details{margin-top:1.1rem;padding:.75rem;border:1px solid #c6dde3;border-radius:.5rem;background:#f7fbfc}
summary{cursor:pointer;font-weight:600}
.chk{display:flex;align-items:center;gap:.4rem;margin:.35rem 0}.chk input{width:auto;margin:0}
</style></head><body>)";

String page(const char* heading = "AquaNode Setup") {
  String h(PAGE_HEAD);
  h += "<h1>";
  htmlEscape(heading, h);
  h += "</h1>";
  return h;
}

void sendPage(String& html) {
  html += "</body></html>";
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "text/html; charset=utf-8", html);
}

void appendStatusCard(String& html) {
  const MqttStatus ms = mqttStatus();
  mqttcfg::Config cfg;
  bool usingSaved = false;
  mqttConfigActive(cfg, usingSaved);
  const bool staUp = wifiConnected();

  html += "<div class=card id=stcard>";
  html += "<div class=row><span><strong>Wi-Fi</strong></span><span id=st-wifi class=";
  html += staUp ? "ok>" : "warn>";
  if (staUp) {
    htmlEscape(WiFi.SSID().c_str(), html);
    html += " (";
    htmlEscape(WiFi.localIP().toString().c_str(), html);
    html += ")";
  } else if (wifi.hasWifi()) {
    html += "Not connected (";
    htmlEscape(wifi.ssid(), html);
    html += ")";
  } else {
    html += "Not configured";
  }
  html += "</span></div>";

  html += "<div class=row><span><strong>Clock</strong></span><span id=st-clk class=";
  html += clockSynced() ? "ok>Synced" : "warn>Waiting for NTP";
  html += "</span></div>";

  html += "<div class=row><span><strong>MQTT</strong></span><span id=st-mqtt class=";
  if (ms.state == mqttcfg::ConnState::connected) html += "ok>";
  else if (ms.state == mqttcfg::ConnState::error) html += "bad>";
  else html += "warn>";
  htmlEscape(mqttcfg::connStateText(ms.state), html);
  html += "</span></div>";

  html += "<div id=st-meta><small>";
  if (ms.configured) {
    htmlEscape(cfg.uri, html);
    html += " &middot; ";
    htmlEscape(cfg.deviceId, html);
    html += " &middot; ";
    htmlEscape(mqttcfg::tlsModeText(ms.tlsMode), html);
  } else {
    html += "No broker configured";
  }
  html += "</small></div>";

  const char* err = mqttcfg::errorText(ms.lastError);
  html += "<div id=st-err class=err";
  if (!err[0]) html += " style=\"display:none\"";
  html += ">";
  if (err[0]) {
    htmlEscape(err, html);
    if (ms.lastErrno) { html += " (errno "; html += String(ms.lastErrno); html += ")"; }
  }
  html += "</div></div>";

  html += R"(<script>
function pollStatus(){fetch('/status').then(r=>r.json()).then(s=>{
const w=document.getElementById('st-wifi'),c=document.getElementById('st-clk'),m=document.getElementById('st-mqtt'),
meta=document.getElementById('st-meta'),e=document.getElementById('st-err');
if(!w)return;
w.className=s.wifiConnected?'ok':'warn';
w.textContent=s.wifiConnected?(s.ssid+' ('+s.ip+')'):(s.ssid?('Not connected ('+s.ssid+')'):'Not configured');
c.className=s.clockSynced?'ok':'warn';
c.textContent=s.clockSynced?'Synced':'Waiting for NTP';
m.className=s.mqttState=='connected'?'ok':(s.mqttState=='error'?'bad':'warn');
m.textContent=s.mqttState;
meta.innerHTML='';const sm=document.createElement('small');
sm.textContent=s.mqttUri?(s.mqttUri+' · '+s.deviceId+' · '+s.mqttTls):'No broker configured';
meta.appendChild(sm);
if(s.mqttError){e.style.display='block';e.textContent=s.mqttError+(s.mqttErrno?(' (errno '+s.mqttErrno+')'):'');}
else{e.style.display='none';e.textContent='';}
}).catch(()=>{});}
setInterval(pollStatus,2000);</script>)";
}

void appendAdvancedMqtt(String& html, bool expand) {
  mqttcfg::Config cfg;
  bool usingSaved = false;
  const bool configured = mqttConfigActive(cfg, usingSaved);
  const bool hasPass = cfg.pass[0] != '\0';

  html += expand ? "<details open>" : "<details>";
  html += "<summary>Advanced: MQTT Broker";
  if (usingSaved) html += " <small>(custom)</small>";
  html += "</summary>";
  html += "<p><small>Active: ";
  if (!configured) html += "not configured";
  else html += usingSaved ? "saved on device" : "built-in default";
  html += "</small></p><form method=post action=\"/mqtt\">";

  html += "<label>Broker URI<input name=uri maxlength=127 required autocapitalize=none autocorrect=off "
          "placeholder=\"mqtts://broker.example.com:8883\" value=\"";
  htmlEscape(cfg.uri, html);
  html += "\"></label>";

  html += "<label>Username<input name=user maxlength=64 autocapitalize=none autocorrect=off "
          "placeholder=\"optional\" value=\"";
  htmlEscape(cfg.user, html);
  html += "\"></label>";

  html += "<label>Password<input name=pass type=password maxlength=64 autocomplete=off placeholder=\"";
  html += hasPass ? "Saved (leave blank to keep)" : "optional";
  html += "\"></label>";
  if (hasPass) {
    html += "<label class=chk><input type=checkbox name=clearpass value=1>Clear saved password</label>";
  }

  html += "<label>Device ID<input name=dev maxlength=24 autocapitalize=none autocorrect=off "
          "placeholder=\"" DEVICE_ID "\" value=\"";
  htmlEscape(cfg.deviceId, html);
  html += "\"></label>";

  html += "<small>Use mqtts:// (verified with built-in trusted CA bundle) or mqtt:// for a local LAN broker. "
          "Changing the Broker URI clears any previous password unless you enter a new one.</small>"
          "<button class=go>Save MQTT</button></form>";

  if (mqttConfigHasSaved()) {
    html += "<form method=post action=\"/mqtt/reset\"><button class=alt>Reset to built-in broker</button></form>";
  }
  html += "</details>";
}

void handleRoot() {
  const bool inSetup = wifi.mode() == Mode::setup;
  if (inSetup) collectScan();
  String html = page(inSetup ? "AquaNode Setup" : "AquaNode Device");
  const String mqttBanner = server.arg("mqtt");
  if (mqttBanner == "saved") html += "<p class=ok>MQTT settings saved. Reconnecting&hellip;</p>";
  else if (mqttBanner == "reset") html += "<p class=ok>MQTT reset to built-in broker. Reconnecting&hellip;</p>";
  else if (mqttBanner == "bad") {
    html += "<p class=bad>Invalid MQTT settings. Broker URI must start with mqtts:// or mqtt:// (no spaces), "
            "and Device ID can use only letters, numbers, - or _ (1-24 chars).</p>";
  }

  appendStatusCard(html);

  if (inSetup) {
    if (wifi.join() == Join::failed) {
      html += "<p class=bad>Could not join &quot;";
      htmlEscape(wifi.pendingSsid(), html);
      html += "&quot;. Check the password and try again.</p>";
      wifi.clearFailure();
    }
    if (wifi.hasWifi() && (mqttBanner == "saved" || mqttBanner == "reset")) {
      html += "<form method=post action=\"/done\"><button class=go>Done &mdash; return to saved Wi-Fi</button></form>";
    }
    html += "<p>Pick your 2.4 GHz Wi-Fi:</p>";
    for (uint8_t i = 0; i < networkCount; i++) {
      html += "<button class=net type=button onclick=\"pick(this)\" data-s=\"";
      htmlEscape(networks[i].ssid, html);
      html += "\">";
      htmlEscape(networks[i].ssid, html);
      html += networks[i].open ? " <small>(open)</small>" : "";
      html += "</button>";
    }
    if (scanning) html += "<p><small>Looking for networks... <a href=\"/\">refresh</a></small></p>";
    else if (!networkCount) html += "<p><small>No networks found. Type the name below.</small></p>";
    html += R"(<p><a href="/scan">Search again</a></p><form method=post action="/save">
<label>Network name<input name=ssid id=ssid maxlength=32 required autocapitalize=none autocorrect=off></label>
<label>Password<input name=pass id=pass type=password maxlength=63 autocomplete=off></label>
<small>Leave empty for an open network.</small><button class=go>Connect</button></form>
<script>function pick(b){document.getElementById('ssid').value=b.dataset.s;document.getElementById('pass').focus()}</script>)";
    appendAdvancedMqtt(html, mqttBanner == "bad");
    if (wifi.hasWifi() && mqttBanner != "saved" && mqttBanner != "reset") {
      html += "<form method=post action=\"/done\" style=\"margin-top:1rem\"><button class=alt>Keep saved Wi-Fi &amp; exit Setup Mode</button></form>";
    }
  } else {
    html += "<p><small>LAN address: http://" LAN_HOSTNAME ".local";
    if (wifiConnected()) { html += " &middot; http://"; htmlEscape(WiFi.localIP().toString().c_str(), html); }
    html += "</small></p>";
    appendAdvancedMqtt(html, true);
    html += "<form method=post action=\"/setup\" style=\"margin-top:1rem\">"
            "<button class=alt>Change Wi-Fi (open Setup Mode)</button></form>";
  }
  sendPage(html);
}

void handleOpenSetup() {
  if (wifi.mode() == Mode::setup) {
    server.sendHeader("Location", "/", true);
    server.send(303, "text/plain", "");
    return;
  }
  String html = page("Opening Setup Mode");
  html += "<p class=ok>Opening Setup Mode now. On your phone, join the Wi-Fi &quot;" SETUP_AP_SSID
          "&quot; and open <strong>http://192.168.4.1</strong>.</p>";
  sendPage(html);
  pendingSetupOpen = true;
  pendingSetupAt = millis();
}

void handleMqttSave() {
  String uri = server.arg("uri"); uri.trim();
  String user = server.arg("user"); user.trim();
  String pass = server.arg("pass");
  const bool clearPass = server.arg("clearpass") == "1";
  String dev = server.arg("dev"); dev.trim();
  const bool ok = mqttConfigSave(uri.c_str(), user.c_str(), pass.c_str(), clearPass, dev.c_str());
  server.sendHeader("Location", ok ? "/?mqtt=saved" : "/?mqtt=bad", true);
  server.send(303, "text/plain", "");
}

void handleMqttReset() {
  mqttConfigReset();
  server.sendHeader("Location", "/?mqtt=reset", true);
  server.send(303, "text/plain", "");
}

void handleDone() {
  String html = page();
  if (!wifi.requestClose(millis())) {
    server.sendHeader("Location", "/", true);
    server.send(303, "text/plain", "");
    return;
  }
  html += "<p class=ok>Closing Setup Mode and reconnecting to &quot;";
  htmlEscape(wifi.ssid(), html);
  html += "&quot;. You can close this page.</p>";
  sendPage(html);
}

void handleScan() {
  if (apOpen) { pendingScan = false; startScan(); }
  server.sendHeader("Location", "/", true);
  server.send(303, "text/plain", "");
}

void handleSave() {
  const String ssid = server.arg("ssid"), pass = server.arg("pass");
  String html = page();
  if (!wifi.submit(ssid.c_str(), pass.c_str(), millis())) {
    html += "<p class=bad>That name or password cannot be used. The name needs 1-32 characters; the password "
            "needs 8-63 characters, or leave it empty for an open network.</p><p><a href=\"/\">Back</a></p>";
    sendPage(html);
    return;
  }
  html += "<p id=msg>Joining &quot;";
  htmlEscape(wifi.pendingSsid(), html);
  html += R"(&quot;... this takes up to 20 seconds.</p><p id=sub></p><script>
function poll(){fetch('/status').then(r=>r.json()).then(s=>{const m=document.getElementById('msg'),sub=document.getElementById('sub');
if(s.join=='joined'){m.className='ok';m.textContent='Wi-Fi connected ('+s.ip+')! AquaNode keeps this Wi-Fi after a restart.';
sub.className=s.mqttState=='error'?'bad':'';
sub.textContent='MQTT: '+s.mqttState+(s.mqttError?(' — '+s.mqttError):'')+'. Check status or edit MQTT anytime on your Wi-Fi at http://'+s.hostname+(s.ip?(' (or http://'+s.ip+')'):'')+'.';
setTimeout(poll,1500);}
else if(s.join=='failed'||s.join=='idle'){location.href='/';}else setTimeout(poll,1500);}).catch(()=>setTimeout(poll,1500));}
setTimeout(poll,1500);</script>)";
  sendPage(html);
}

void handleStatus() {
  const MqttStatus ms = mqttStatus();
  mqttcfg::Config cfg;
  bool usingSaved = false;
  mqttConfigActive(cfg, usingSaved);

  JsonDocument doc;
  doc["mode"] = wifi.mode() == Mode::setup ? "setup" : "station";
  doc["join"] = joinText(wifi.join());
  doc["ssid"] = wifi.join() == Join::idle ? wifi.ssid() : wifi.pendingSsid();
  doc["wifiConnected"] = wifiConnected();
  doc["ip"] = wifiConnected() ? WiFi.localIP().toString() : "";
  doc["hostname"] = LAN_HOSTNAME ".local";
  doc["clockSynced"] = clockSynced();
  doc["mqttState"] = mqttcfg::connStateText(ms.state);
  doc["mqttError"] = mqttcfg::errorText(ms.lastError);
  doc["mqttErrno"] = ms.lastErrno;
  doc["mqttUri"] = ms.configured ? cfg.uri : "";
  doc["deviceId"] = cfg.deviceId;
  doc["mqttSource"] = ms.usingSaved ? "saved" : (ms.configured ? "built-in" : "none");
  doc["mqttTls"] = mqttcfg::tlsModeText(ms.tlsMode);
  String body;
  serializeJson(doc, body);
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", body);
}

// Phones probe a known address to detect a sign-in page; in Setup Mode redirect every unknown address
// to the setup page. On the LAN, return a normal 404.
void handleOther() {
  if (apOpen) {
    server.sendHeader("Location", String("http://") + WiFi.softAPIP().toString() + "/", true);
    server.send(302, "text/plain", "");
  } else {
    server.send(404, "text/plain", "Not found");
  }
}

void ensureRoutes() {
  if (routesReady) return;
  routesReady = true;
  server.on("/", HTTP_GET, handleRoot);
  server.on("/scan", HTTP_GET, handleScan);
  server.on("/save", HTTP_POST, handleSave);
  server.on("/mqtt", HTTP_POST, handleMqttSave);
  server.on("/mqtt/reset", HTTP_POST, handleMqttReset);
  server.on("/done", HTTP_POST, handleDone);
  server.on("/setup", HTTP_POST, handleOpenSetup);
  server.on("/status", HTTP_GET, handleStatus);
  server.onNotFound(handleOther);
}

void startHttpServer() {
  ensureRoutes();
  if (!serverUp) {
    server.begin();
    serverUp = true;
  }
}

void stopHttpServer() {
  if (serverUp) {
    server.stop();
    serverUp = false;
  }
}

void startMdns() {
  if (mdnsUp) return;
  if (MDNS.begin(LAN_HOSTNAME)) {
    MDNS.addService("http", "tcp", 80);
    mdnsUp = true;
  }
}

void stopMdns() {
  if (mdnsUp) {
    MDNS.end();
    mdnsUp = false;
  }
}

void syncLanServer() {
  const bool wantLan = ENABLE_LAN_CONFIG && !apOpen && wifiConnected();
  if (wantLan && !lanUp) {
    startMdns();
    startHttpServer();
    lanUp = true;
    Serial.printf("[web] LAN config page: http://%s.local (http://%s)\n",
                  LAN_HOSTNAME, WiFi.localIP().toString().c_str());
  } else if (!wantLan && lanUp) {
    stopMdns();
    if (!apOpen) stopHttpServer();
    lanUp = false;
  }
}

void EspRadio::openAccessPoint() {
  stopMdns();
  lanUp = false;
  WiFi.disconnect(false, false);
  WiFi.mode(WIFI_AP_STA);
  WiFi.setTxPower(WIFI_POWER_11dBm);
  const char* password = strlen(SETUP_AP_PASSWORD) ? SETUP_AP_PASSWORD : nullptr;
  WiFi.softAP(SETUP_AP_SSID, password);
  apOpen = true;
  dns.setErrorReplyCode(DNSReplyCode::NoError);
  dns.start(53, "*", WiFi.softAPIP());
  startHttpServer();
  networkCount = 0;
  pendingScan = true;
  pendingScanAt = millis();
  Serial.printf("[wifi] Setup Mode (%s): on a phone, join the Wi-Fi \"%s\"%s%s and open http://%s\n",
                reasonText(wifi.reason()), SETUP_AP_SSID, password ? " with password " : "",
                password ? password : "", WiFi.softAPIP().toString().c_str());
}

void EspRadio::closeAccessPoint() {
  pendingScan = false;
  dns.stop();
  WiFi.softAPdisconnect(true);
  apOpen = false;
  WiFi.mode(WIFI_STA);
  WiFi.setTxPower(WIFI_POWER_11dBm);
  if (!(ENABLE_LAN_CONFIG && wifiConnected())) stopHttpServer();
  Serial.println("[wifi] Setup Mode closed");
}

Credentials secretsWifi() {
  Credentials c;
#if defined(WIFI_SSID) && defined(WIFI_PASSWORD)
  makeCredentials(WIFI_SSID, WIFI_PASSWORD, c);
#endif
  return c;
}

}  // namespace

void wifiBegin() {
  pinMode(PIN_BOOT_BUTTON, INPUT_PULLUP);
#if PIN_STATUS_LED >= 0
  pinMode(PIN_STATUS_LED, OUTPUT);
  lastLedState = -1;
#endif
  WiFi.persistent(false);   // the network lives in our own "aq-wifi" storage, not the SDK's
  const Credentials fallback = secretsWifi();
  wifi.begin(&fallback, millis());
  updateStatusLed(millis());
}

void wifiLoop() {
  const uint32_t nowMs = millis();
  if (pendingSetupOpen && nowMs - pendingSetupAt >= 400) {
    pendingSetupOpen = false;
    wifi.requestSetup(nowMs);
  }
  wifi.loop(digitalRead(PIN_BOOT_BUTTON) == LOW, nowMs);
  updateStatusLed(nowMs);
  syncLanServer();
  if (apOpen) {
    dns.processNextRequest();
    if (pendingScan && nowMs - pendingScanAt >= AP_SCAN_DELAY_MS) {
      pendingScan = false;
      startScan();
    }
    collectScan();
  }
  if (serverUp) server.handleClient();
  const bool now = wifiConnected();
  if (now != loggedConnected) {
    loggedConnected = now;
    if (now) Serial.printf("[wifi] connected to \"%s\", IP %s\n", WiFi.SSID().c_str(), WiFi.localIP().toString().c_str());
    else if (!wifiInSetup()) Serial.println("[wifi] disconnected; retrying every 10 s (Setup Mode stays closed)");
  }
}

bool wifiConnected() { return WiFi.status() == WL_CONNECTED; }

bool wifiInSetup() { return wifi.mode() == Mode::setup; }

void wifiOpenSetup() { wifi.requestSetup(millis()); }

void wifiForget() { wifi.forget(millis()); }

void wifiPrint() {
  if (wifi.mode() == Mode::setup)
    Serial.printf("[wifi] Setup Mode open (%s): join \"%s\" on a phone, page http://%s (setup: %s)\n",
                  reasonText(wifi.reason()), SETUP_AP_SSID, WiFi.softAPIP().toString().c_str(), joinText(wifi.join()));
  else if (lanUp)
    Serial.printf("[wifi] network \"%s\": connected (%s, config page http://%s.local)\n",
                  wifi.ssid(), WiFi.localIP().toString().c_str(), LAN_HOSTNAME);
  else
    Serial.printf("[wifi] network \"%s\": %s\n", wifi.ssid(), wifiConnected() ? "connected" : "not connected, retrying");
}
