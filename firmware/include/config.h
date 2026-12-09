#pragma once
// ===== Everything hardware-specific lives here. Update at Thursday T0 after identifying modules. =====
#ifndef AQUANODE_NO_SECRETS
#include "secrets.h"
#endif

// ---- Wokwi simulator build (pio run -e wokwi). See firmware/wokwi/README.md ----
#ifndef AQUANODE_WOKWI
#define AQUANODE_WOKWI 0
#endif
#ifndef AQUANODE_WOKWI_CLOUD
#define AQUANODE_WOKWI_CLOUD 0     // 1 = the simulated board also talks to the real broker
#endif
#if AQUANODE_WOKWI
#undef  WIFI_SSID
#undef  WIFI_PASSWORD
#define WIFI_SSID     "Wokwi-GUEST" // the simulator's own open Wi-Fi
#define WIFI_PASSWORD ""
#endif

#ifndef DEVICE_ID
#define DEVICE_ID   "bench-01"
#endif

// ---- Wi-Fi Setup Mode (CONTEXT.md, PLAN.md T15). Opens when no Wi-Fi is saved, or hold BOOT for 3 s. ----
#define SETUP_AP_SSID      "AquaNode-Setup"
#define SETUP_AP_PASSWORD  ""          // "" = open network; or 8-63 characters
#define PIN_BOOT_BUTTON    0           // the DevKit's BOOT button (IO0). Press it after startup, never during reset
#define PIN_STATUS_LED     2           // ESP32 DevKit built-in blue LED (active-HIGH). Set -1 to disable.
#define STATUS_LED_ON      HIGH
#define STATUS_LED_OFF     LOW
#define LAN_HOSTNAME       "aquanode"  // LAN status & config page: http://aquanode.local (when on Wi-Fi)
#define ENABLE_LAN_CONFIG  1           // 1 = keep lightweight status/MQTT config page reachable on your LAN
#define FW_VERSION  "0.4.0-mqtt"
#define TZ_INFO "PHT-8"            // POSIX TZ string for UTC+8 (Philippines)

#ifndef AQUANODE_DEMO_READINGS
#define AQUANODE_DEMO_READINGS 0
#endif

// ---- Feature flags: turn components on one at a time (T2..T9). Disabled sensors report null. ----
#define ENABLE_TEMP       (!AQUANODE_DEMO_READINGS)
#define ENABLE_TURBIDITY  (!AQUANODE_DEMO_READINGS)
#define ENABLE_PH         (!AQUANODE_DEMO_READINGS)
#define ENABLE_PUMP       (!AQUANODE_DEMO_READINGS)
#define ENABLE_FEEDER     (!AQUANODE_DEMO_READINGS)
#if AQUANODE_WOKWI
#define ENABLE_CLOUD      AQUANODE_WOKWI_CLOUD
#else
#define ENABLE_CLOUD      1        // 0 = offline, Serial only (T8 Integration I)
#endif

// ---- Pins: follow AquaNode_Schematic_v1 (KiCad) except the relay, see below ----
// Analog sensors stay on ADC1 (GPIO32-39), because ADC2 stops working when WiFi is on.
#define PIN_PH          35         // schematic: U4 Po -> R3 10k / R2 20k -> IO35
#define PIN_TURBIDITY   34         // schematic: U3 A  -> R4 10k / R5 20k -> IO34
#define PIN_TEMP        25         // schematic: U2 DQ -> IO25, R1 4.7k pull-up to 3.3V
#define PIN_SERVO       13         // schematic: M1 PWM -> IO13
// Relay: the schematic drives an NPN from IO0, but IO0 is a boot pin (held LOW at reset = the board
// boots into download mode instead of running). We use the relay MODULE on IO26 instead.
#define PIN_PUMP_RELAY  26
// Pump relay levels on PIN_PUMP_RELAY: Start pump = LOW, Stop pump = HIGH (active-LOW relay module).
// Bare NPN + relay (schematic K1/Q1) needs the opposite: swap the two values.
#define PUMP_ON_LEVEL   LOW
#define PUMP_OFF_LEVEL  HIGH
// 1 = open-drain: Start pulls GPIO 26 to GND, Stop releases it (the relay module pulls IN up to its own
// VCC). Wire the module's VCC to the ESP32 3.3V pin: on 5V the released pin still left the relay LED dimly on.
// Set 0 for a bare NPN driver (needs a real HIGH to switch on).
#define PUMP_OPEN_DRAIN 1

// ---- Feeder servo (SGD90-360 is very likely a continuous-rotation servo) ----
// Bench check: press "Feed now". Keeps spinning then stops -> continuous (1). Twitches to an angle and back -> positional (0).
#define FEEDER_CONTINUOUS 1
// Continuous: pulse width that means "stop". If it creeps while idle, nudge between 1450..1550.
#define SERVO_STOP_US   1500
#define SERVO_SPIN_US   1300       // forward speed; further from STOP = faster. Use 1700 to reverse direction.
// Feed Portion 1/2/3 (small/medium/large) -> spin time in ms (continuous) or sweep angle in degrees (positional).
// Defaults only: the Dashboard's Settings (feed.spinSec, feed.stopUs) replace PORTION_SPIN_MS and SERVO_STOP_US.
#define PORTION_SPIN_MS  { 3000, 3000, 3000 }   // bench test: every portion spins 3 s; tune per portion on the tank
#define SPIN_MS_MIN      300                    // limits for feed.spinSec (same as web/src/data/defaults.js)
#define SPIN_MS_MAX      20000
#define STOP_US_MIN      1400                   // limits for feed.stopUs
#define STOP_US_MAX      1600
#define PORTION_DEG      { 45, 90, 135 }
// The pump and the feeder never run together: a feed pauses a running pump, then resumes it. Gap between the two
// (pump relay off -> servo starts, servo stops -> pump relay on) so their current draws never overlap.
#define PUMP_FEED_GAP_MS 500

// ---- Voltage divider on 5V analog sensors: module out -> R_TOP -> pin -> R_BOTTOM -> GND ----
#define R_TOP     10000.0f
#define R_BOTTOM  20000.0f
#define DIVIDER_RATIO ((R_TOP + R_BOTTOM) / R_BOTTOM)   // pin voltage * ratio = module voltage

// ---- Calibration (T14). pH = PH_SLOPE * V + PH_OFFSET, V = module output voltage ----
// Typical PH-4502C: ~2.5 V at pH 7, ~-5.7 pH per volt. Defaults only: a buffer calibration from the
// Dashboard (or "cal ph <buffer>" in the Serial Monitor) replaces them and is kept in flash.
#define PH_SLOPE   -5.70f
#define PH_OFFSET  21.34f
// Turbidity: SEN0189 datasheet curve (valid ~2.5-4.2 V). TURB_V_OFFSET shifts so clear water reads ~0 NTU.
#define TURB_V_OFFSET 0.0f        // default only: the Dashboard's clear-water calibration (or "cal turbidity") saves the real one
// Calibration sanity limits: a measurement outside them is refused instead of saved.
#define PH_BUFFER_MIN     1.0f     // accepted buffer pH values
#define PH_BUFFER_MAX    13.0f
#define PH_SAME_BUFFER    1.0f     // a new buffer within 1 pH of a saved one replaces it
#define PH_SLOPE_MIN      2.0f     // accepted |pH per volt| for a two-buffer fit
#define PH_SLOPE_MAX     15.0f
#define PH_MIN_DELTA_V    0.05f    // two buffers must differ by at least this many volts
#define PROBE_MIN_V       0.2f     // module volts below/above these = probe or wiring problem
#define PROBE_MAX_V       4.9f

#define SAMPLES 20                 // analog samples per reading (median-ish average)
#define COMMAND_EXPIRE_MS (5UL * 60UL * 1000UL)
// Calibration Commands expire much sooner: measured late, the probe may already be back in the tank.
// Same as CAL_MAX_AGE_MS in web/src/data/calibration.js; the Dashboard gives up waiting after 30 s.
#define CAL_COMMAND_EXPIRE_MS 25000UL
