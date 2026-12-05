// Wi-Fi and Setup Mode on the ESP32. The decisions live in wifi_setup_logic.h (tested in firmware/test/);
// this file only drives the radio, flash, the BOOT button and the setup page.
#include "wifi_setup.h"
#include "wifi_setup_logic.h"
#include "config.h"

#include <Arduino.h>
#include <ArduinoJson.h>
#include <DNSServer.h>
#include <Preferences.h>
#include <WebServer.h>
#include <WiFi.h>
#include <utility>

using namespace wifisetup;

namespace {

constexpr uint8_t MAX_NETWORKS = 20;
struct ScanEntry { char ssid[SSID_MAX + 1]; int8_t rssi; bool open; };

WebServer server(80);
DNSServer dns;
ScanEntry networks[MAX_NETWORKS];
uint8_t networkCount = 0;
bool scanning = false;
bool apOpen = false;
bool routesReady = false;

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
<meta name="viewport" content="width=device-width,initial-scale=1"><title>AquaNode Wi-Fi</title><style>
body{font-family:system-ui,sans-serif;max-width:26rem;margin:1.5rem auto;padding:0 1rem;color:#0b2530}
h1{font-size:1.4rem}button,input{font:inherit;width:100%;box-sizing:border-box;padding:.7rem;margin:.25rem 0}
.net{text-align:left;background:#eef6f8;border:1px solid #c6dde3;border-radius:.5rem}
.go{background:#0b7a8a;color:#fff;border:0;border-radius:.5rem}.bad{color:#b00020}.ok{color:#0b7a50}
small{color:#5a7580}</style></head><body><h1>AquaNode Wi-Fi</h1>)";

String page() { return String(PAGE_HEAD); }

void sendPage(String& html) {
  html += "</body></html>";
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "text/html; charset=utf-8", html);
}

void handleRoot() {
  collectScan();
  String html = page();
  if (wifi.join() == Join::failed) {
    html += "<p class=bad>Could not join &quot;";
    htmlEscape(wifi.pendingSsid(), html);
    html += "&quot;. Check the password and try again.</p>";
    wifi.clearFailure();
  }
  if (wifi.hasWifi()) {
    html += "<p><small>Saved now: ";
    htmlEscape(wifi.ssid(), html);
    html += "</small></p>";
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
  sendPage(html);
}

void handleScan() {
  startScan();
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
  html += R"(&quot;... this takes up to 20 seconds.</p><script>
function poll(){fetch('/status').then(r=>r.json()).then(s=>{const m=document.getElementById('msg');
if(s.join=='joined'){m.className='ok';m.textContent='Connected! AquaNode now uses this Wi-Fi and keeps it after a restart. You can close this page.';}
else if(s.join=='failed'||s.join=='idle'){location.href='/';}else setTimeout(poll,1500);}).catch(()=>setTimeout(poll,1500));}
setTimeout(poll,1500);</script>)";
  sendPage(html);
}

void handleStatus() {
  JsonDocument doc;
  doc["mode"] = wifi.mode() == Mode::setup ? "setup" : "station";
  doc["join"] = joinText(wifi.join());
  doc["ssid"] = wifi.join() == Join::idle ? wifi.ssid() : wifi.pendingSsid();
  String body;
  serializeJson(doc, body);
  server.sendHeader("Cache-Control", "no-store");
  server.send(200, "application/json", body);
}

// Phones probe a known address to detect a sign-in page; sending every unknown address to the
// setup page makes the phone open it by itself.
void handleOther() {
  server.sendHeader("Location", String("http://") + WiFi.softAPIP().toString() + "/", true);
  server.send(302, "text/plain", "");
}

void EspRadio::openAccessPoint() {
  WiFi.disconnect(false, false);
  WiFi.mode(WIFI_AP_STA);
  const char* password = strlen(SETUP_AP_PASSWORD) ? SETUP_AP_PASSWORD : nullptr;
  WiFi.softAP(SETUP_AP_SSID, password);
  apOpen = true;
  dns.setErrorReplyCode(DNSReplyCode::NoError);
  dns.start(53, "*", WiFi.softAPIP());
  if (!routesReady) {
    routesReady = true;
    server.on("/", HTTP_GET, handleRoot);
    server.on("/scan", HTTP_GET, handleScan);
    server.on("/save", HTTP_POST, handleSave);
    server.on("/status", HTTP_GET, handleStatus);
    server.onNotFound(handleOther);
  }
  server.begin();
  networkCount = 0;
  startScan();
  Serial.printf("[wifi] Setup Mode (%s): on a phone, join the Wi-Fi \"%s\"%s%s and open http://%s\n",
                reasonText(wifi.reason()), SETUP_AP_SSID, password ? " with password " : "",
                password ? password : "", WiFi.softAPIP().toString().c_str());
}

void EspRadio::closeAccessPoint() {
  server.stop();
  dns.stop();
  WiFi.softAPdisconnect(true);
  apOpen = false;
  WiFi.mode(WIFI_STA);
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
  WiFi.persistent(false);   // the network lives in our own "aq-wifi" storage, not the SDK's
  const Credentials fallback = secretsWifi();
  wifi.begin(&fallback, millis());
}

void wifiLoop() {
  wifi.loop(digitalRead(PIN_BOOT_BUTTON) == LOW, millis());
  if (apOpen) {
    dns.processNextRequest();
    server.handleClient();
    collectScan();
  }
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
  else
    Serial.printf("[wifi] network \"%s\": %s\n", wifi.ssid(), wifiConnected() ? "connected" : "not connected, retrying");
}
