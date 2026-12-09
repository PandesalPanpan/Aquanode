// Wi-Fi Setup Mode rules (wifi_setup_logic.h) on a computer, with a fake radio. Run: pio test -e native
// Mirrors PLAN.md T15: Setup Mode opens with no saved Wi-Fi or when BOOT is held 3 s, the chosen network is
// kept after a restart, and a router outage (T13) never opens Setup Mode.
#include <unity.h>
#include <string>
#include "wifi_setup_logic.h"
#include "mqtt_config_logic.h"

using namespace wifisetup;

struct FakeRadio : Radio {
  bool hasFlash = false;
  Credentials flash;
  std::string joinedSsid;          // last join() target
  std::string goodSsid, goodPass;  // the network that accepts us ("router")
  bool routerUp = true;
  bool stationOn = false;
  bool apOpen = false;
  int apOpens = 0, retries = 0, saves = 0;
  bool phone = false;
  Credentials joining;

  bool loadSaved(Credentials& out) override { if (hasFlash) out = flash; return hasFlash; }
  void save(const Credentials& c) override { flash = c; hasFlash = true; saves++; }
  void forget() override { hasFlash = false; flash = Credentials(); }
  void join(const Credentials& c) override { joining = c; joinedSsid = c.ssid; stationOn = true; }
  void retry() override { retries++; }
  void stopJoin() override { stationOn = false; }
  bool connected() override {
    return stationOn && routerUp && goodSsid == joining.ssid && goodPass == joining.pass;
  }
  void openAccessPoint() override { apOpen = true; apOpens++; stationOn = false; }
  void closeAccessPoint() override { apOpen = false; }
  bool phoneConnected() override { return apOpen && phone; }
};

static Credentials creds(const char* ssid, const char* pass) {
  Credentials c;
  TEST_ASSERT_TRUE(makeCredentials(ssid, pass, c));
  return c;
}

// Runs the loop every 20 ms (like main.cpp) from `from` until `to`.
static uint32_t run(Controller& c, uint32_t from, uint32_t to, bool boot = false) {
  for (uint32_t t = from; t <= to; t += 20) c.loop(boot, t);
  return to;
}

void setUp() {}
void tearDown() {}

void test_no_saved_wifi_opens_setup_mode() {
  FakeRadio r;
  Controller c(r);
  c.begin(nullptr, 0);
  TEST_ASSERT_TRUE(c.mode() == Mode::setup);
  TEST_ASSERT_TRUE(c.reason() == Reason::noSavedWifi);
  TEST_ASSERT_TRUE(r.apOpen);
}

void test_placeholder_secrets_count_as_no_wifi() {
  FakeRadio r;
  Controller c(r);
  Credentials placeholder = creds("your-2.4GHz-wifi", "wifi-password");
  c.begin(&placeholder, 0);
  TEST_ASSERT_TRUE(c.mode() == Mode::setup);
}

void test_secrets_wifi_used_when_nothing_saved() {
  FakeRadio r;
  r.goodSsid = "Home"; r.goodPass = "password1";
  Controller c(r);
  Credentials fromSecrets = creds("Home", "password1");
  c.begin(&fromSecrets, 0);
  TEST_ASSERT_TRUE(c.mode() == Mode::station);
  TEST_ASSERT_FALSE(r.apOpen);
  TEST_ASSERT_TRUE(r.connected());
}

void test_saved_wifi_wins_over_secrets() {
  FakeRadio r;
  r.hasFlash = true; r.flash = creds("FromPhone", "phonepass");
  Controller c(r);
  Credentials fromSecrets = creds("Home", "password1");
  c.begin(&fromSecrets, 0);
  TEST_ASSERT_EQUAL_STRING("FromPhone", r.joinedSsid.c_str());
}

void test_router_outage_never_opens_setup_mode() {
  FakeRadio r;
  r.hasFlash = true; r.flash = creds("Home", "password1");
  r.goodSsid = "Home"; r.goodPass = "password1";
  Controller c(r);
  c.begin(nullptr, 0);
  uint32_t t = run(c, 0, 5000);
  TEST_ASSERT_TRUE(r.connected());
  r.routerUp = false;                       // T13: router unplugged for 30 minutes
  t = run(c, t, t + 30UL * 60UL * 1000UL);
  TEST_ASSERT_TRUE(c.mode() == Mode::station);
  TEST_ASSERT_EQUAL_INT(0, r.apOpens);
  TEST_ASSERT_TRUE(r.retries >= 100);       // kept retrying every 10 s
  r.routerUp = true;
  run(c, t, t + 1000);
  TEST_ASSERT_TRUE(r.connected());
  TEST_ASSERT_EQUAL_INT(0, r.apOpens);
}

void test_boot_held_3s_opens_setup_mode() {
  FakeRadio r;
  r.hasFlash = true; r.flash = creds("Home", "password1");
  r.goodSsid = "Home"; r.goodPass = "password1";
  Controller c(r);
  c.begin(nullptr, 0);
  uint32_t t = run(c, 0, 1000);
  t = run(c, t, t + 2900, true);            // a short press does nothing
  t = run(c, t, t + 100, false);
  TEST_ASSERT_TRUE(c.mode() == Mode::station);
  t = run(c, t, t + 3100, true);            // held 3 s
  TEST_ASSERT_TRUE(c.mode() == Mode::setup);
  TEST_ASSERT_TRUE(c.reason() == Reason::bootButton);
  TEST_ASSERT_EQUAL_INT(1, r.apOpens);
  run(c, t, t + 10000, true);               // still held: opens once only
  TEST_ASSERT_EQUAL_INT(1, r.apOpens);
}

void test_phone_picks_wifi_joins_and_keeps_it_after_restart() {
  FakeRadio r;
  r.goodSsid = "Bahay 2.4G"; r.goodPass = "correct-horse";
  Controller c(r);
  c.begin(nullptr, 0);
  r.phone = true;
  TEST_ASSERT_TRUE(c.submit("Bahay 2.4G", "correct-horse", 100));
  TEST_ASSERT_TRUE(c.join() == Join::trying);
  uint32_t t = run(c, 100, 500);
  TEST_ASSERT_TRUE(c.join() == Join::joined);
  TEST_ASSERT_TRUE(r.apOpen);               // page stays a moment to say "Connected"
  run(c, t, t + CLOSE_AFTER_JOIN_MS + 100);
  TEST_ASSERT_FALSE(r.apOpen);
  TEST_ASSERT_TRUE(c.mode() == Mode::station);
  TEST_ASSERT_EQUAL_STRING("Bahay 2.4G", r.flash.ssid);

  // Restart: the same flash, a new controller.
  FakeRadio after;
  after.hasFlash = r.hasFlash; after.flash = r.flash;
  after.goodSsid = r.goodSsid; after.goodPass = r.goodPass;
  Controller c2(after);
  c2.begin(nullptr, 0);
  TEST_ASSERT_TRUE(c2.mode() == Mode::station);
  TEST_ASSERT_EQUAL_INT(0, after.apOpens);
  TEST_ASSERT_TRUE(after.connected());
}

void test_wrong_password_is_not_saved_and_setup_stays_open() {
  FakeRadio r;
  r.goodSsid = "Home"; r.goodPass = "password1";
  Controller c(r);
  c.begin(nullptr, 0);
  r.phone = true;
  TEST_ASSERT_TRUE(c.submit("Home", "wrongpass", 0));
  run(c, 0, JOIN_TIMEOUT_MS + 100);
  TEST_ASSERT_TRUE(c.join() == Join::failed);
  TEST_ASSERT_TRUE(c.mode() == Mode::setup);
  TEST_ASSERT_TRUE(r.apOpen);
  TEST_ASSERT_FALSE(r.stationOn);           // stopped so the access point stays steady
  TEST_ASSERT_EQUAL_INT(0, r.saves);
  c.clearFailure();
  TEST_ASSERT_TRUE(c.submit("Home", "password1", 30000));
  run(c, 30000, 31000);
  TEST_ASSERT_TRUE(c.join() == Join::joined);
  TEST_ASSERT_EQUAL_INT(1, r.saves);
}

void test_invalid_input_refused() {
  FakeRadio r;
  Controller c(r);
  c.begin(nullptr, 0);
  TEST_ASSERT_FALSE(c.submit("", "password1", 0));
  TEST_ASSERT_FALSE(c.submit("Home", "short", 0));
  TEST_ASSERT_FALSE(c.submit("123456789012345678901234567890123", "password1", 0));   // 33 chars
  TEST_ASSERT_TRUE(c.join() == Join::idle);
  TEST_ASSERT_TRUE(c.submit("Cafe", "", 0));   // open network
}

void test_submit_ignored_outside_setup_mode() {
  FakeRadio r;
  r.hasFlash = true; r.flash = creds("Home", "password1");
  Controller c(r);
  c.begin(nullptr, 0);
  TEST_ASSERT_FALSE(c.submit("Other", "password1", 0));
}

void test_setup_closes_when_left_alone_with_wifi_saved() {
  FakeRadio r;
  r.hasFlash = true; r.flash = creds("Home", "password1");
  r.goodSsid = "Home"; r.goodPass = "password1";
  Controller c(r);
  c.begin(nullptr, 0);
  c.requestSetup(1000);
  TEST_ASSERT_TRUE(c.mode() == Mode::setup);
  run(c, 1000, 1000 + IDLE_CLOSE_MS + 100);
  TEST_ASSERT_TRUE(c.mode() == Mode::station);
  TEST_ASSERT_FALSE(r.apOpen);
  TEST_ASSERT_TRUE(r.connected());          // back on the saved Wi-Fi
}

void test_setup_stays_open_while_phone_connected_or_nothing_saved() {
  FakeRadio r;
  r.hasFlash = true; r.flash = creds("Home", "password1");
  Controller c(r);
  c.begin(nullptr, 0);
  c.requestSetup(0);
  r.phone = true;
  run(c, 0, IDLE_CLOSE_MS + 60000);
  TEST_ASSERT_TRUE(c.mode() == Mode::setup);

  FakeRadio empty;
  Controller c2(empty);
  c2.begin(nullptr, 0);
  run(c2, 0, IDLE_CLOSE_MS * 2);
  TEST_ASSERT_TRUE(c2.mode() == Mode::setup);   // nothing to go back to
}

void test_forget_opens_setup_mode() {
  FakeRadio r;
  r.hasFlash = true; r.flash = creds("Home", "password1");
  Controller c(r);
  c.begin(nullptr, 0);
  c.forget(10);
  TEST_ASSERT_FALSE(r.hasFlash);
  TEST_ASSERT_TRUE(c.mode() == Mode::setup);
  TEST_ASSERT_TRUE(c.reason() == Reason::noSavedWifi);
}

void test_html_escape_network_names() {
  std::string out;
  htmlEscape("<script>\"a\" & 'b'</script>", out);
  TEST_ASSERT_EQUAL_STRING("&lt;script&gt;&quot;a&quot; &amp; &#39;b&#39;&lt;/script&gt;", out.c_str());
}

void test_password_rules() {
  TEST_ASSERT_TRUE(validPassword(""));
  TEST_ASSERT_FALSE(validPassword("1234567"));
  TEST_ASSERT_TRUE(validPassword("12345678"));
  TEST_ASSERT_TRUE(validPassword(std::string(63, 'a').c_str()));
  TEST_ASSERT_FALSE(validPassword(std::string(64, 'a').c_str()));
  TEST_ASSERT_FALSE(validPassword("tab\there!"));
}

void test_request_close_rejoins_saved_wifi() {
  FakeRadio r;
  r.hasFlash = true; r.flash = creds("Home", "password1");
  r.goodSsid = "Home"; r.goodPass = "password1";
  Controller c(r);
  c.begin(nullptr, 0);
  c.requestSetup(100);
  TEST_ASSERT_TRUE(c.mode() == Mode::setup);
  TEST_ASSERT_TRUE(c.requestClose(200));
  run(c, 200, 200 + CLOSE_AFTER_DONE_MS - 100);
  TEST_ASSERT_TRUE(r.apOpen);               // still open briefly for HTTP response
  run(c, 200 + CLOSE_AFTER_DONE_MS - 100, 200 + CLOSE_AFTER_DONE_MS + 100);
  TEST_ASSERT_FALSE(r.apOpen);
  TEST_ASSERT_TRUE(c.mode() == Mode::station);
  TEST_ASSERT_TRUE(r.connected());

  // Refused when no Wi-Fi is saved.
  FakeRadio empty;
  Controller c2(empty);
  c2.begin(nullptr, 0);
  TEST_ASSERT_FALSE(c2.requestClose(100));
}

void test_mqtt_uri_and_device_id_validation() {
  TEST_ASSERT_TRUE(mqttcfg::validUri("mqtts://broker.example.com:8883"));
  TEST_ASSERT_TRUE(mqttcfg::validUri("mqtt://192.168.1.50:1883"));
  TEST_ASSERT_FALSE(mqttcfg::validUri(""));
  TEST_ASSERT_FALSE(mqttcfg::validUri("https://broker.example.com:8883"));
  TEST_ASSERT_FALSE(mqttcfg::validUri("mqtts://"));
  TEST_ASSERT_FALSE(mqttcfg::validUri("mqtts://broker example.com:8883"));
  TEST_ASSERT_TRUE(mqttcfg::placeholderUri("mqtts://your-broker-hostname:8883"));
  TEST_ASSERT_FALSE(mqttcfg::placeholderUri("mqtts://real.example.com:8883"));

  TEST_ASSERT_TRUE(mqttcfg::validDeviceId("bench-01"));
  TEST_ASSERT_TRUE(mqttcfg::validDeviceId("tank_A1"));
  TEST_ASSERT_FALSE(mqttcfg::validDeviceId(""));
  TEST_ASSERT_FALSE(mqttcfg::validDeviceId("bad/id"));
  TEST_ASSERT_FALSE(mqttcfg::validDeviceId("bad id"));
  TEST_ASSERT_FALSE(mqttcfg::validDeviceId("1234567890123456789012345"));  // 25 chars
}

void test_mqtt_tls_mode_selection() {
  const char* realCa = "-----BEGIN CERTIFICATE-----\nMIIBIjANBgkqhkiG9w0BAQEF\n-----END CERTIFICATE-----\n";
  const char* placeholderCa = "-----BEGIN CERTIFICATE-----\n...\n-----END CERTIFICATE-----\n";
  const char* builtIn = "mqtts://hosted.example.com:8883";

  // mqtts:// with empty or placeholder CA -> built-in ESP CA bundle.
  TEST_ASSERT_TRUE(mqttcfg::chooseTlsMode(builtIn, builtIn, "") == mqttcfg::TlsMode::caBundle);
  TEST_ASSERT_TRUE(mqttcfg::chooseTlsMode(builtIn, builtIn, placeholderCa) == mqttcfg::TlsMode::caBundle);
  // mqtts:// matching compiled-in URI with a real PEM CA -> keep custom CA.
  TEST_ASSERT_TRUE(mqttcfg::chooseTlsMode(builtIn, builtIn, realCa) == mqttcfg::TlsMode::customCa);
  // Overriding to a different mqtts:// broker -> built-in ESP CA bundle (never reuse old broker's CA).
  TEST_ASSERT_TRUE(mqttcfg::chooseTlsMode("mqtts://other.example.com:8883", builtIn, realCa) == mqttcfg::TlsMode::caBundle);
  // Local LAN mqtt:// -> plain TCP.
  TEST_ASSERT_TRUE(mqttcfg::chooseTlsMode("mqtt://192.168.1.20:1883", builtIn, realCa) == mqttcfg::TlsMode::none);
}

void test_mqtt_resolve_and_form_password_rules() {
  mqttcfg::Config builtIn;
  TEST_ASSERT_TRUE(mqttcfg::makeConfig("mqtts://hosted.example.com:8883", "esp", "hosted-secret", "bench-01", "bench-01", builtIn));

  mqttcfg::Config active;
  bool usingSaved = true;
  TEST_ASSERT_TRUE(mqttcfg::resolveConfig(false, mqttcfg::Config(), builtIn, active, usingSaved));
  TEST_ASSERT_FALSE(usingSaved);
  TEST_ASSERT_EQUAL_STRING("mqtts://hosted.example.com:8883", active.uri);

  // Editing same URI with blank password keeps existing password.
  mqttcfg::Config updated;
  TEST_ASSERT_TRUE(mqttcfg::applyFormUpdate(active, "mqtts://hosted.example.com:8883", "esp2", "", false, "tank-02", "bench-01", updated));
  TEST_ASSERT_EQUAL_STRING("hosted-secret", updated.pass);
  TEST_ASSERT_EQUAL_STRING("tank-02", updated.deviceId);

  // Changing URI with blank password clears password so old secret is never sent to a new host.
  mqttcfg::Config switched;
  TEST_ASSERT_TRUE(mqttcfg::applyFormUpdate(updated, "mqtt://192.168.1.50:1883", "", "", false, "", "bench-01", switched));
  TEST_ASSERT_EQUAL_STRING("", switched.pass);
  TEST_ASSERT_EQUAL_STRING("bench-01", switched.deviceId);  // blank falls back to default

  // Checking clearPass clears password even on same URI.
  mqttcfg::Config cleared;
  TEST_ASSERT_TRUE(mqttcfg::applyFormUpdate(updated, "mqtts://hosted.example.com:8883", "esp2", "", true, "tank-02", "bench-01", cleared));
  TEST_ASSERT_EQUAL_STRING("", cleared.pass);

  // Saved NVS config wins over built-in.
  mqttcfg::Config resolved;
  TEST_ASSERT_TRUE(mqttcfg::resolveConfig(true, switched, builtIn, resolved, usingSaved));
  TEST_ASSERT_TRUE(usingSaved);
  TEST_ASSERT_EQUAL_STRING("mqtt://192.168.1.50:1883", resolved.uri);
}

void test_mqtt_conn_state_and_errors() {
  using namespace mqttcfg;
  TEST_ASSERT_TRUE(computeConnState(false, true, true, false, ErrorKind::none) == ConnState::unconfigured);
  TEST_ASSERT_TRUE(computeConnState(true, false, true, false, ErrorKind::none) == ConnState::waitingWifi);
  TEST_ASSERT_TRUE(computeConnState(true, true, false, false, ErrorKind::none) == ConnState::waitingClock);
  TEST_ASSERT_TRUE(computeConnState(true, true, true, false, ErrorKind::none) == ConnState::connecting);
  TEST_ASSERT_TRUE(computeConnState(true, true, true, false, ErrorKind::badCredentials) == ConnState::error);
  // Once connected, state is connected even if an old error was somehow present.
  TEST_ASSERT_TRUE(computeConnState(true, true, true, true, ErrorKind::badCredentials) == ConnState::connected);

  TEST_ASSERT_EQUAL_STRING("connected", connStateText(ConnState::connected));
  TEST_ASSERT_EQUAL_STRING("error", connStateText(ConnState::error));
  TEST_ASSERT_EQUAL_STRING("", errorText(ErrorKind::none));
  TEST_ASSERT_TRUE(strlen(errorText(ErrorKind::badCredentials)) > 0);
  TEST_ASSERT_TRUE(strlen(errorText(ErrorKind::tlsCertFailed)) > 0);
  TEST_ASSERT_TRUE(strlen(errorText(ErrorKind::connRefused)) > 0);
}

void test_status_led_patterns() {
  // Station connected -> solid ON at every timestamp.
  TEST_ASSERT_TRUE(statusLedOn(Mode::station, true, 0));
  TEST_ASSERT_TRUE(statusLedOn(Mode::station, true, LED_FAST_HALF_MS));
  TEST_ASSERT_TRUE(statusLedOn(Mode::station, true, LED_SLOW_HALF_MS));
  TEST_ASSERT_TRUE(statusLedOn(Mode::station, true, LED_SLOW_HALF_MS + 500));

  // Station connecting/offline -> slow blink (1000 ms half-period).
  TEST_ASSERT_TRUE(statusLedOn(Mode::station, false, 0));
  TEST_ASSERT_TRUE(statusLedOn(Mode::station, false, LED_SLOW_HALF_MS - 1));
  TEST_ASSERT_FALSE(statusLedOn(Mode::station, false, LED_SLOW_HALF_MS));
  TEST_ASSERT_FALSE(statusLedOn(Mode::station, false, LED_SLOW_HALF_MS * 2 - 1));
  TEST_ASSERT_TRUE(statusLedOn(Mode::station, false, LED_SLOW_HALF_MS * 2));

  // Setup Mode -> fast blink (150 ms half-period), even if station is connected during AP_STA join.
  TEST_ASSERT_TRUE(statusLedOn(Mode::setup, false, 0));
  TEST_ASSERT_FALSE(statusLedOn(Mode::setup, false, LED_FAST_HALF_MS));
  TEST_ASSERT_TRUE(statusLedOn(Mode::setup, false, LED_FAST_HALF_MS * 2));
  TEST_ASSERT_FALSE(statusLedOn(Mode::setup, true, LED_FAST_HALF_MS));
}

void test_boot_wifi_failure_opens_setup_after_30s_then_returns_to_retry() {
  FakeRadio r;
  r.hasFlash = true; r.flash = creds("OldHome", "password1");
  r.goodSsid = "DifferentWifi"; r.goodPass = "otherpass";
  Controller c(r);
  c.begin(nullptr, 0);
  TEST_ASSERT_TRUE(c.mode() == Mode::station);
  TEST_ASSERT_FALSE(r.apOpen);

  // Before 30 s, still trying station mode.
  uint32_t t = run(c, 0, BOOT_WIFI_TIMEOUT_MS - 100);
  TEST_ASSERT_TRUE(c.mode() == Mode::station);
  TEST_ASSERT_EQUAL_INT(0, r.apOpens);

  // At 30 s without connecting, Setup Mode opens automatically once.
  t = run(c, t, BOOT_WIFI_TIMEOUT_MS + 100);
  TEST_ASSERT_TRUE(c.mode() == Mode::setup);
  TEST_ASSERT_TRUE(c.reason() == Reason::bootConnectFailed);
  TEST_ASSERT_TRUE(r.apOpen);
  TEST_ASSERT_EQUAL_INT(1, r.apOpens);

  // If nobody connects for IDLE_CLOSE_MS (10 min), closes AP and stays in offline retry (never re-opens AP).
  t = run(c, t, t + IDLE_CLOSE_MS + 100);
  TEST_ASSERT_TRUE(c.mode() == Mode::station);
  TEST_ASSERT_FALSE(r.apOpen);
  t = run(c, t, t + BOOT_WIFI_TIMEOUT_MS * 3);
  TEST_ASSERT_TRUE(c.mode() == Mode::station);
  TEST_ASSERT_EQUAL_INT(1, r.apOpens);
}

int main() {
  UNITY_BEGIN();
  RUN_TEST(test_no_saved_wifi_opens_setup_mode);
  RUN_TEST(test_placeholder_secrets_count_as_no_wifi);
  RUN_TEST(test_secrets_wifi_used_when_nothing_saved);
  RUN_TEST(test_saved_wifi_wins_over_secrets);
  RUN_TEST(test_router_outage_never_opens_setup_mode);
  RUN_TEST(test_boot_held_3s_opens_setup_mode);
  RUN_TEST(test_phone_picks_wifi_joins_and_keeps_it_after_restart);
  RUN_TEST(test_wrong_password_is_not_saved_and_setup_stays_open);
  RUN_TEST(test_invalid_input_refused);
  RUN_TEST(test_submit_ignored_outside_setup_mode);
  RUN_TEST(test_setup_closes_when_left_alone_with_wifi_saved);
  RUN_TEST(test_setup_stays_open_while_phone_connected_or_nothing_saved);
  RUN_TEST(test_forget_opens_setup_mode);
  RUN_TEST(test_html_escape_network_names);
  RUN_TEST(test_password_rules);
  RUN_TEST(test_request_close_rejoins_saved_wifi);
  RUN_TEST(test_mqtt_uri_and_device_id_validation);
  RUN_TEST(test_mqtt_tls_mode_selection);
  RUN_TEST(test_mqtt_resolve_and_form_password_rules);
  RUN_TEST(test_mqtt_conn_state_and_errors);
  RUN_TEST(test_status_led_patterns);
  RUN_TEST(test_boot_wifi_failure_opens_setup_after_30s_then_returns_to_retry);
  return UNITY_END();
}
