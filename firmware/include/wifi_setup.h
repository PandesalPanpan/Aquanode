#pragma once
// Wi-Fi for the ESP32: joins the saved network, or opens Setup Mode (the AquaNode-Setup Wi-Fi with a
// page where a phone picks the network). Rules in wifi_setup_logic.h; CONTEXT.md "Setup Mode".
void wifiBegin();          // saved Wi-Fi (else the one in secrets.h), or Setup Mode when there is none
void wifiLoop();           // BOOT button, reconnects, and the setup page while Setup Mode is open
bool wifiConnected();      // joined a network (also true for a moment while Setup Mode closes)
bool wifiInSetup();
void wifiOpenSetup();      // console: wifi setup
void wifiForget();         // console: wifi forget (clears the network saved from the phone)
void wifiPrint();          // console: wifi
