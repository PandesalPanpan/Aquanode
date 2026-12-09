#pragma once
// MQTT broker configuration rules, kept free of Arduino/ESP-IDF code so firmware/test/ can run them
// on a computer. Used by transport_mqtt.cpp (NVS + secrets.h fallback) and wifi_setup.cpp (Setup Mode).
#include <stddef.h>
#include <stdint.h>
#include <string.h>

namespace mqttcfg {

constexpr size_t URI_MAX = 127;
constexpr size_t USER_MAX = 64;
constexpr size_t PASS_MAX = 64;
constexpr size_t DEVICE_ID_MAX = 24;

struct Config {
  char uri[URI_MAX + 1] = "";
  char user[USER_MAX + 1] = "";
  char pass[PASS_MAX + 1] = "";
  char deviceId[DEVICE_ID_MAX + 1] = "";
};

enum class TlsMode : uint8_t { none, caBundle, customCa };

enum class ConnState : uint8_t {
  unconfigured,
  waitingWifi,
  waitingClock,
  connecting,
  connected,
  error
};

enum class ErrorKind : uint8_t {
  none,
  badCredentials,
  notAuthorized,
  idRejected,
  serverUnavailable,
  protocolMismatch,
  tlsCertFailed,
  tlsHandshakeFailed,
  connRefused,
  hostUnreachable,
  timedOut,
  networkError
};

inline const char* connStateText(ConnState s) {
  switch (s) {
    case ConnState::unconfigured: return "not configured";
    case ConnState::waitingWifi:  return "waiting for Wi-Fi";
    case ConnState::waitingClock: return "syncing clock";
    case ConnState::connecting:   return "connecting";
    case ConnState::connected:    return "connected";
    case ConnState::error:        return "error";
    default:                      return "unknown";
  }
}

inline const char* errorText(ErrorKind e) {
  switch (e) {
    case ErrorKind::badCredentials:     return "Bad username or password";
    case ErrorKind::notAuthorized:      return "Not authorized (check username, password, or broker ACL)";
    case ErrorKind::idRejected:         return "Device ID rejected by broker";
    case ErrorKind::serverUnavailable:  return "Broker unavailable";
    case ErrorKind::protocolMismatch:   return "Broker rejected MQTT 3.1.1";
    case ErrorKind::tlsCertFailed:      return "TLS certificate verification failed";
    case ErrorKind::tlsHandshakeFailed: return "TLS handshake failed (check mqtts:// port and TLS)";
    case ErrorKind::connRefused:        return "Connection refused (check broker host and port)";
    case ErrorKind::hostUnreachable:    return "Broker host unreachable";
    case ErrorKind::timedOut:           return "Connection timed out (check host, port, and firewall)";
    case ErrorKind::networkError:       return "Network error connecting to broker";
    default:                            return "";
  }
}

inline ConnState computeConnState(bool configured, bool wifiUp, bool clockUp, bool mqttConnected, ErrorKind lastErr) {
  if (!configured) return ConnState::unconfigured;
  if (!wifiUp) return ConnState::waitingWifi;
  if (!clockUp) return ConnState::waitingClock;
  if (mqttConnected) return ConnState::connected;
  if (lastErr != ErrorKind::none) return ConnState::error;
  return ConnState::connecting;
}

inline bool isPrintableAscii(const char* s, size_t maxLen, bool allowSpace) {
  if (!s) return false;
  const size_t n = strlen(s);
  if (n > maxLen) return false;
  const unsigned char lo = allowSpace ? 0x20 : 0x21;
  for (size_t i = 0; i < n; i++) {
    const unsigned char c = static_cast<unsigned char>(s[i]);
    if (c < lo || c > 0x7e) return false;
  }
  return true;
}

inline bool isTlsUri(const char* uri) {
  return uri && strncmp(uri, "mqtts://", 8) == 0;
}

inline bool isPlainUri(const char* uri) {
  return uri && strncmp(uri, "mqtt://", 7) == 0;
}

// secrets.example.h ships this placeholder; treat it as unconfigured.
inline bool placeholderUri(const char* uri) {
  return !uri || uri[0] == '\0' || strcmp(uri, "mqtts://your-broker-hostname:8883") == 0;
}

// Accepts mqtts://host[:port] or mqtt://host[:port] (no whitespace or control chars).
inline bool validUri(const char* uri) {
  if (!uri || !isPrintableAscii(uri, URI_MAX, false)) return false;
  size_t hostStart = 0;
  if (isTlsUri(uri)) hostStart = 8;
  else if (isPlainUri(uri)) hostStart = 7;
  else return false;
  const char first = uri[hostStart];
  return first != '\0' && first != '/' && first != ':';
}

inline bool validUsername(const char* s) { return isPrintableAscii(s, USER_MAX, true); }
inline bool validPassword(const char* s) { return isPrintableAscii(s, PASS_MAX, true); }

// Matches validId in tools/mqtt-device.mjs and transport_mqtt.cpp: 1..24 chars [A-Za-z0-9_-].
inline bool validDeviceId(const char* s) {
  if (!s) return false;
  const size_t n = strlen(s);
  if (n < 1 || n > DEVICE_ID_MAX) return false;
  for (size_t i = 0; i < n; i++) {
    const char c = s[i];
    const bool ok = (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') ||
                    (c >= '0' && c <= '9') || c == '_' || c == '-';
    if (!ok) return false;
  }
  return true;
}

// True when secrets.h supplies a real PEM certificate rather than empty or the "..." placeholder.
inline bool hasRealPemCa(const char* ca) {
  if (!ca || !ca[0]) return false;
  return strstr(ca, "-----BEGIN CERTIFICATE-----") != nullptr &&
         strstr(ca, "-----END CERTIFICATE-----") != nullptr &&
         strstr(ca, "...") == nullptr;
}

inline bool makeConfig(const char* uri, const char* user, const char* pass, const char* deviceId,
                       const char* fallbackDeviceId, Config& out) {
  const char* id = (deviceId && deviceId[0]) ? deviceId : fallbackDeviceId;
  if (!validUri(uri) || !validUsername(user) || !validPassword(pass) || !validDeviceId(id)) return false;
  Config c;
  strncpy(c.uri, uri, URI_MAX);
  strncpy(c.user, user, USER_MAX);
  strncpy(c.pass, pass, PASS_MAX);
  strncpy(c.deviceId, id, DEVICE_ID_MAX);
  out = c;
  return true;
}

// Resolves the effective broker config: saved NVS override wins over compiled-in defaults.
// Returns true if a usable broker URI is configured.
inline bool resolveConfig(bool hasSaved, const Config& saved, const Config& builtIn, Config& out, bool& usingSaved) {
  if (hasSaved && validUri(saved.uri) && validUsername(saved.user) && validPassword(saved.pass)) {
    out = saved;
    if (!validDeviceId(out.deviceId)) strncpy(out.deviceId, builtIn.deviceId, DEVICE_ID_MAX);
    usingSaved = true;
    return true;
  }
  usingSaved = false;
  if (!placeholderUri(builtIn.uri) && validUri(builtIn.uri) &&
      validUsername(builtIn.user) && validPassword(builtIn.pass) && validDeviceId(builtIn.deviceId)) {
    out = builtIn;
    return true;
  }
  out = Config();
  if (validDeviceId(builtIn.deviceId)) strncpy(out.deviceId, builtIn.deviceId, DEVICE_ID_MAX);
  return false;
}

// Chooses how TLS verifies the broker:
// - mqtt:// -> none (plain TCP, e.g. local LAN Mosquitto)
// - mqtts:// -> built-in ESP x509 CA bundle by default; if the compiled-in AQUANODE_MQTT_CA has a real PEM
//   cert AND the active URI matches the compiled-in URI, keep using that custom CA so private CAs still work.
inline TlsMode chooseTlsMode(const char* activeUri, const char* builtInUri, const char* builtInCa) {
  if (!isTlsUri(activeUri)) return TlsMode::none;
  if (builtInUri && strcmp(activeUri, builtInUri) == 0 && hasRealPemCa(builtInCa)) return TlsMode::customCa;
  return TlsMode::caBundle;
}

inline const char* tlsModeText(TlsMode m) {
  switch (m) {
    case TlsMode::caBundle: return "TLS (ESP CA bundle)";
    case TlsMode::customCa: return "TLS (custom CA)";
    default: return "plain TCP";
  }
}

// Prepares an updated NVS config from a Setup Mode form submission.
// Security: if the password field is left blank, keep the existing password ONLY when the broker URI
// did not change (and clearPass is false), so a saved password is never sent to a different host.
inline bool applyFormUpdate(const Config& current, const char* newUri, const char* newUser,
                            const char* newPass, bool clearPass, const char* newDeviceId,
                            const char* fallbackDeviceId, Config& out) {
  const char* effectivePass = newPass ? newPass : "";
  if (effectivePass[0] == '\0' && !clearPass && newUri && strcmp(newUri, current.uri) == 0) {
    effectivePass = current.pass;
  }
  return makeConfig(newUri, newUser ? newUser : "", effectivePass, newDeviceId, fallbackDeviceId, out);
}

}  // namespace mqttcfg
