#pragma once
// Wi-Fi Setup Mode decisions (CONTEXT.md "Setup Mode", PLAN.md T15), kept free of Arduino code so
// firmware/test/ can run them on a computer. wifi_setup.cpp connects them to the real radio.
//
// Setup Mode opens only on purpose: when no Wi-Fi is saved, when BOOT is held for 3 s, or from the
// Serial console ("wifi setup"). Losing Wi-Fi never opens it: the station keeps retrying, and the
// local schedule keeps running offline.
#include <stddef.h>
#include <stdint.h>
#include <string.h>

namespace wifisetup {

constexpr size_t SSID_MAX = 32;                         // 802.11 limit
constexpr size_t PASS_MAX = 63;                         // WPA2 passphrase limit
constexpr uint32_t BOOT_HOLD_MS = 3000;                 // hold BOOT this long to open Setup Mode
constexpr uint32_t RETRY_MS = 10000;                    // station reconnect attempt interval
constexpr uint32_t JOIN_TIMEOUT_MS = 20000;             // a network chosen on the phone must connect within this
constexpr uint32_t CLOSE_AFTER_JOIN_MS = 5000;          // keep the page up briefly so the phone sees "Connected"
constexpr uint32_t IDLE_CLOSE_MS = 10UL * 60UL * 1000UL; // with a Wi-Fi already saved, close if no phone for 10 min

struct Credentials {
  char ssid[SSID_MAX + 1] = "";
  char pass[PASS_MAX + 1] = "";
};

inline bool validSsid(const char* s) {
  const size_t n = s ? strlen(s) : 0;
  return n >= 1 && n <= SSID_MAX;
}

// Empty = open network. Otherwise WPA2: 8..63 printable ASCII characters.
inline bool validPassword(const char* p) {
  if (!p) return false;
  const size_t n = strlen(p);
  if (n == 0) return true;
  if (n < 8 || n > PASS_MAX) return false;
  for (size_t i = 0; i < n; i++) if (p[i] < 0x20 || p[i] > 0x7e) return false;
  return true;
}

// secrets.example.h ships this placeholder; a copied but unedited secrets.h means "no Wi-Fi saved".
inline bool placeholderSsid(const char* s) { return s && strcmp(s, "your-2.4GHz-wifi") == 0; }

inline bool makeCredentials(const char* ssid, const char* pass, Credentials& out) {
  if (!validSsid(ssid) || !validPassword(pass)) return false;
  Credentials c;
  strncpy(c.ssid, ssid, SSID_MAX);
  strncpy(c.pass, pass, PASS_MAX);
  out = c;
  return true;
}

// Escapes text (network names come from anyone nearby) for an HTML page. Out: Arduino String or std::string.
template <class Out>
void htmlEscape(const char* s, Out& out) {
  for (; s && *s; s++) {
    switch (*s) {
      case '&': out += "&amp;"; break;
      case '<': out += "&lt;"; break;
      case '>': out += "&gt;"; break;
      case '"': out += "&quot;"; break;
      case '\'': out += "&#39;"; break;
      default: out += *s;
    }
  }
}

// True once per press, when the button has been held for BOOT_HOLD_MS.
class HoldDetector {
 public:
  bool update(bool pressed, uint32_t now) {
    if (!pressed) { down_ = fired_ = false; return false; }
    if (!down_) { down_ = true; since_ = now; return false; }
    if (!fired_ && now - since_ >= BOOT_HOLD_MS) { fired_ = true; return true; }
    return false;
  }
 private:
  bool down_ = false, fired_ = false;
  uint32_t since_ = 0;
};

// What the Controller needs from the board. ESP32: wifi_setup.cpp. Tests: a fake.
class Radio {
 public:
  virtual ~Radio() = default;
  virtual bool loadSaved(Credentials& out) = 0;      // from flash
  virtual void save(const Credentials& c) = 0;
  virtual void forget() = 0;
  virtual void join(const Credentials& c) = 0;       // start connecting as a station
  virtual void retry() = 0;                          // one more reconnect attempt
  virtual void stopJoin() = 0;                       // stop the station (keeps the access point)
  virtual bool connected() = 0;                      // station has an IP
  virtual void openAccessPoint() = 0;                // AquaNode-Setup Wi-Fi + setup page
  virtual void closeAccessPoint() = 0;
  virtual bool phoneConnected() = 0;                 // a phone is on AquaNode-Setup
};

enum class Mode : uint8_t { station, setup };
enum class Reason : uint8_t { none, noSavedWifi, bootButton, console };
enum class Join : uint8_t { idle, trying, joined, failed };

inline const char* reasonText(Reason r) {
  switch (r) {
    case Reason::noSavedWifi: return "no Wi-Fi saved";
    case Reason::bootButton: return "BOOT held";
    case Reason::console: return "console";
    default: return "";
  }
}

inline const char* joinText(Join j) {
  switch (j) {
    case Join::trying: return "trying";
    case Join::joined: return "joined";
    case Join::failed: return "failed";
    default: return "idle";
  }
}

class Controller {
 public:
  explicit Controller(Radio& radio) : radio_(radio) {}

  // fallback: the Wi-Fi from secrets.h, used when nothing was saved from the phone (may be null).
  void begin(const Credentials* fallback, uint32_t now) {
    hasWifi_ = radio_.loadSaved(wifi_) && validSsid(wifi_.ssid);
    if (!hasWifi_ && fallback && validSsid(fallback->ssid) && !placeholderSsid(fallback->ssid) &&
        validPassword(fallback->pass)) {
      wifi_ = *fallback;
      hasWifi_ = true;
    }
    if (hasWifi_) startStation(now);
    else openSetup(Reason::noSavedWifi, now);
  }

  void loop(bool bootPressed, uint32_t now) {
    if (hold_.update(bootPressed, now)) openSetup(Reason::bootButton, now);
    if (mode_ == Mode::station) {
      // Losing Wi-Fi only retries here; it never opens Setup Mode.
      if (!radio_.connected() && now - lastTry_ >= RETRY_MS) { lastTry_ = now; radio_.retry(); }
      return;
    }
    if (radio_.phoneConnected()) lastActivity_ = now;
    if (join_ == Join::trying) {
      if (radio_.connected()) {
        wifi_ = pending_;
        hasWifi_ = true;
        radio_.save(wifi_);
        join_ = Join::joined;
        joinedAt_ = now;
      } else if (now - joinStart_ >= JOIN_TIMEOUT_MS) {
        radio_.stopJoin();
        join_ = Join::failed;
        lastActivity_ = now;
      }
      return;
    }
    if (join_ == Join::joined && now - joinedAt_ >= CLOSE_AFTER_JOIN_MS) { closeSetup(now, false); return; }
    // Opened on purpose with a Wi-Fi already saved, then left alone: go back to that Wi-Fi.
    if (hasWifi_ && join_ != Join::joined && now - lastActivity_ >= IDLE_CLOSE_MS) closeSetup(now, true);
  }

  void requestSetup(uint32_t now) { openSetup(Reason::console, now); }

  void forget(uint32_t now) {
    radio_.forget();
    hasWifi_ = false;
    wifi_ = Credentials();
    if (mode_ == Mode::station) openSetup(Reason::noSavedWifi, now);
  }

  // From the setup page. False = invalid name/password; nothing changes.
  bool submit(const char* ssid, const char* pass, uint32_t now) {
    if (mode_ != Mode::setup || join_ == Join::trying || join_ == Join::joined) return false;
    Credentials c;
    if (!makeCredentials(ssid, pass, c)) return false;
    pending_ = c;
    join_ = Join::trying;
    joinStart_ = lastActivity_ = now;
    radio_.join(pending_);
    return true;
  }

  // Setup page leaves the "failed" message once the person starts over.
  void clearFailure() { if (join_ == Join::failed) join_ = Join::idle; }

  Mode mode() const { return mode_; }
  Reason reason() const { return reason_; }
  Join join() const { return join_; }
  bool hasWifi() const { return hasWifi_; }
  const char* ssid() const { return wifi_.ssid; }
  const char* pendingSsid() const { return pending_.ssid; }

 private:
  void startStation(uint32_t now) {
    mode_ = Mode::station;
    reason_ = Reason::none;
    lastTry_ = now;
    radio_.join(wifi_);
  }

  void openSetup(Reason why, uint32_t now) {
    if (mode_ == Mode::setup) return;
    mode_ = Mode::setup;
    reason_ = why;
    join_ = Join::idle;
    lastActivity_ = now;
    radio_.openAccessPoint();
  }

  void closeSetup(uint32_t now, bool rejoin) {
    radio_.closeAccessPoint();
    join_ = Join::idle;
    if (rejoin) startStation(now);
    else { mode_ = Mode::station; reason_ = Reason::none; lastTry_ = now; }
  }

  Radio& radio_;
  HoldDetector hold_;
  Credentials wifi_, pending_;
  bool hasWifi_ = false;
  Mode mode_ = Mode::station;
  Reason reason_ = Reason::none;
  Join join_ = Join::idle;
  uint32_t lastTry_ = 0, joinStart_ = 0, joinedAt_ = 0, lastActivity_ = 0;
};

}  // namespace wifisetup
