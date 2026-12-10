# AquaNode Software Design

## System Overview
AquaNode is an automated aquaponics balancer. The system maintains a stable environment for fish and plants by monitoring water quality (pH, temperature, turbidity) and managing automated feeding and water circulation (pump).

### High-Level Architecture
The architecture follows a tiered communication model:
1.  **Edge Layer (ESP32):** Monitors sensors, controls actuators (pump, feeder), and executes the local logic (feeding schedule, pump cycles, Skip-Feed Rule). It operates autonomously even when offline.
2.  **Transport Layer (MQTT/Firebase):** 
    *   The ESP32 communicates via **MQTT** to a bridge.
    *   The bridge relays messages to the **Firebase Realtime Database**.
    *   The **Web Dashboard** subscribes to Firebase for real-time updates.
3.  **User Interface (Web App):** A responsive dashboard for viewing live readings, history, alerts, and managing system settings or manual commands.

---

## Hardware Architecture

### Components
| Component | Description | Role |
| :--- | :--- | :--- |
| **ESP32** | Microcontroller (WROOM-32) | Central processor, Wi-Fi/MQTT client. |
| **pH Sensor** | Analog pH probe | Monitors acidity/alkalinity. |
| **Turbidity Sensor** | Analog turbidity probe | Monitors water clarity (NTU). |
| **Temperature Sensor** | DS18B20 (or similar) | Monitors water temperature. |
| **Pump** | 12V DC Pump via Relay | Controls water circulation. |
| **Feeder** | Continuous Servo | Operates Archimedes screw to drop food. |

### Connections
*   **Sensors:** Connected to ESP32 Analog/Digital pins.
*   **Actuators:** Pump connected via a relay module; Feeder connected to a PWM-capable pin.
*   **Power:** System powered via a dedicated supply for motors/pumps and a regulated supply for the ESP32.

---

## Software Architecture

### Firmware (ESP32)
Designed for modularity and robustness, the firmware is built using the PlatformIO framework.

*   **Main Loop:** Manages sensor reading intervals, pump cycling, feeding schedules, and command processing.
*   **State Management:** Tracks `Status` (online/offline, pump state, calibration) and `Settings` (user-defined ranges and intervals).
*   **Modular Design:**
    *   `sensors.cpp`: Abstraction for reading and calibrating probes.
    *   `actuators.cpp`: Logic for pump and feeder control.
    *   `settings_store.cpp`: Persistence of settings in NVS (Non-Volatile Storage).
    *   `transport_mqtt.cpp`: MQTT communication and command handling.
    *   `wifi_setup.cpp`: Handles Wi-Fi configuration via a local AP mode.

### Web App (React)
A modern, reactive dashboard built with React and Vite.

*   **Component Tree:**
    *   `App.jsx`: Root component, handles authentication and top-level layout.
    *   `TankScene.jsx`: Visual representation of the aquarium.
    *   `Panels.jsx`: Contains `Readings`, `Actions`, `History`, and `Timeline`.
    *   `SettingsSentences` (in `Panels.jsx`) & `Calibration.jsx`: User configuration interfaces.
*   **Data Flow:**
    *   Uses Firebase Realtime Database subscriptions for real-time reactivity.
    *   The `transport.js` module abstracts all Firebase interactions into a clean API.

---

## Communication Protocol

### Data Models
*   **Readings:** `{ ph, tempC, turbidityNTU, turbidityV, ts }`
*   **Settings:** `{ pumpOnMin, pumpOffMin, feedingTimes[], safe: { ... }, skipIfTurbid, ... }`
*   **Commands:** `{ type, ts, arg }` (e.g., `pump_on`, `feed_now`, `cal_ph`)

### Flow
1.  **Readings:** ESP32 $\rightarrow$ MQTT $\rightarrow$ Bridge $\rightarrow$ Firebase $\rightarrow$ Dashboard.
2.  **Commands:** Dashboard $\rightarrow$ Firebase $\rightarrow$ Bridge $\rightarrow$ MQTT $\rightarrow$ ESP32.
3.  **Settings:** Dashboard $\rightarrow$ Firebase $\rightarrow$ Bridge $\rightarrow$ MQTT $\rightarrow$ ESP32 $\rightarrow$ NVS.

---

## Safety & Reliability

### Skip-Feed Rule
To prevent overfeeding and water cloudiness, the ESP32 checks the current `turbidityNTU` against the `safe.turbidityNTU.max` setting before every scheduled feeding. If the water is too turbid, the feeding is skipped and an event is logged.

### Offline Operation
The ESP32 maintains a local copy of the `Settings` in NVS. All scheduling (pump and feeder) and sensor monitoring continue to function even if Wi-Fi/MQTT connection is lost.

### Calibration Logic
The system supports on-device calibration for pH and turbidity. Calibration offsets are stored in NVS and reported to the dashboard, ensuring accurate readings despite sensor drift.

---

## Visuals

![AquaNode Dashboard States](web/shots/out/contact-sheet.png)
*The dashboard on an Android phone in each state: sign-in, healthy, pump running, feeding, feeding skipped, needs attention, offline, history, activity, settings, calibration, sign-in error. Regenerate with `web/shots/` (see `capture-android.mjs`).*
