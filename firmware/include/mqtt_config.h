#pragma once
// Runtime MQTT broker config: NVS override ("aq-mqtt") with compiled-in secrets.h fallback.
// Rules live in mqtt_config_logic.h; implemented in transport_mqtt.cpp.
#include "mqtt_config_logic.h"

struct MqttStatus {
  mqttcfg::ConnState state = mqttcfg::ConnState::unconfigured;
  mqttcfg::ErrorKind lastError = mqttcfg::ErrorKind::none;
  int lastErrno = 0;
  bool configured = false;
  bool usingSaved = false;
  mqttcfg::TlsMode tlsMode = mqttcfg::TlsMode::none;
};

bool mqttConfigActive(mqttcfg::Config& out, bool& usingSaved);
bool mqttConfigHasSaved();
bool mqttConfigSave(const char* uri, const char* user, const char* pass, bool clearPass, const char* deviceId);
void mqttConfigReset();
void mqttReload();
MqttStatus mqttStatus();
void mqttPrint();
