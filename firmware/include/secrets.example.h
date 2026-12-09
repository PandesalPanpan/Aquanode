#pragma once
// Copy to secrets.h (gitignored) and fill in. Never commit secrets.h.
// Wi-Fi is optional: leave the placeholder and choose the network from a phone in Setup Mode (docs/PLAN.md T15).
// A network chosen from the phone wins over this one.
#define WIFI_SSID       "your-2.4GHz-wifi"
#define WIFI_PASSWORD   "wifi-password"
// MQTT broker defaults baked into the firmware (optional if configured from Setup Mode -> Advanced MQTT).
// A broker saved from Setup Mode wins over these defaults.
#define AQUANODE_MQTT_URI      "mqtts://your-broker-hostname:8883"
#define AQUANODE_MQTT_USERNAME "esp32-client"
#define AQUANODE_MQTT_PASSWORD "broker-password"
// Optional: leave empty to use the ESP32 built-in root CA bundle (works with Let's Encrypt, HiveMQ, EMQX, etc.).
// Only paste a PEM root CA here if your compiled-in broker uses a private/self-signed CA.
#define AQUANODE_MQTT_CA       ""
