<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/logo/aquanode-logo-on-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="assets/logo/aquanode-logo-on-light.svg">
    <img alt="AquaNode" src="assets/logo/aquanode-logo-on-light.svg" width="360">
  </picture>
</p>

<p align="center">
  <strong>Automated aquaponics water-quality monitor and balancer</strong><br>
  ESP32 sensors &amp; actuators · MQTT-over-TLS · Dockerized MQTT–Firebase bridge · React PWA Dashboard · KiCad PCB &amp; 3D-printed CAD
</p>

---

AquaNode monitors **pH**, **turbidity**, and **water temperature** on an ESP32 and drives a **water pump** and **Archimedes-screw fish feeder** on configurable schedules. When turbidity leaves its safe range, the **Skip-Feed Rule** automatically skips scheduled feedings to prevent clouding the tank further. Settings and sensor calibrations persist in ESP32 flash, so schedules continue working offline.

> [!TIP]
> Looking for a beginner, click-by-click Windows setup guide (no Git required)? See [docs/user-guide.md](docs/user-guide.md) (or open [docs/user-guide.html](docs/user-guide.html) in a browser).

## Architecture

```mermaid
flowchart LR
    ESP["ESP32 (or Fake Simulator)<br/>device: bench-01"] <-->|"MQTT / TLS (8883)<br/>aquanode/bench-01/*"| Broker["EMQX Serverless<br/>MQTT Broker"]
    Broker <-->|"MQTT / TLS (8883)"| Bridge["MQTT–Firebase Bridge<br/>(Docker / Node 24)"]
    Bridge <-->|"Firebase Auth + RTDB"| Firebase["Firebase Realtime DB<br/>&amp; Hosting"]
    Firebase <-->|"Web / PWA"| Dash["AquaNode Dashboard<br/>(React + Vite)"]
```

- **Device ↔ Broker:** MQTT 3.1.1 over TLS (`mqtts://`), scoped to `aquanode/bench-01/*`.
- **Bridge:** Outbound-only container (no public ports or domain needed) that relays readings, status, alerts, events, settings, and commands between EMQX and Firebase Realtime Database.
- **Dashboard:** Responsive React/Vite PWA hosted on Firebase Hosting; authenticates via Firebase Auth and reads/writes Realtime Database directly.

## Quick Start — Pick Your Path

| Goal | Jump to |
| --- | --- |
| Try everything locally with zero cloud accounts | [Local Sandbox (Firebase Emulators)](#local-sandbox-firebase-emulators) |
| Connect to the existing team Dashboard | [Use the Hosted Dashboard](#use-the-hosted-dashboard) |
| Run the MQTT–Firebase bridge with Docker | [Run the Bridge with Docker](#run-the-bridge-with-docker) |
| Test a live broker/Dashboard without an ESP32 | [Run the Simulated Board](#run-the-simulated-board) |
| Flash & configure a physical ESP32 | [Flash & Set Up an ESP32](#flash--set-up-an-esp32) |
| Deploy your own Firebase + EMQX + server stack | [Self-Host Firebase, EMQX & Bridge](#self-host-firebase-emqx--bridge) |
| Run automated tests or Wokwi hardware simulation | [Verification & Tests](#verification--tests) |

## Repository Layout

| Path | Description |
| --- | --- |
| `firmware/` | PlatformIO ESP32 firmware (`esp32dev`, `esp32dev-mqtt-bench`, `wokwi`, `native` unit tests). See [firmware/wokwi/README.md](firmware/wokwi/README.md). |
| `web/` | React 19 + Vite PWA Dashboard (`firebase-config.json`, Recharts history, calibration UI). |
| `tools/` | Node.js 24 MQTT–Firebase bridge (`mqtt-bridge.mjs`), simulated ESP32 (`fake-device.mjs`), local emulator runner (`local-sim.mjs`), and smoke/unit tests. |
| `Dockerfile.bridge` | Production Node 24 container for `tools/mqtt-bridge.mjs`. |
| `pcb/` | One-sided home-etchable KiCad 10 PCB generator, 1:1 toner-transfer PDFs, and renders. See [pcb/README.md](pcb/README.md). |
| `cad/` | 3D-printed [Component Box](cad/component-box/README.md) (Fusion) and [Archimedes-screw Feeder](cad/feeder/README.md) (FreeCAD/STL/3MF). |
| `docs/` | [User Guide](docs/user-guide.md), [MQTT Spec](docs/mqtt.md), [Bench Plan](docs/PLAN.md), [Parts List](docs/parts-list.md), and [Glossary](CONTEXT.md). |
| `assets/` | SVG/PNG brand logos and icons. See [assets/logo/README.md](assets/logo/README.md). |

## Prerequisites

Clone the repository and install only the toolchains needed for your workflow:

```bash
git clone https://github.com/PandesalPanpan/Aquanode.git
cd Aquanode
```

- **Node.js 24 LTS** — required for `tools/` (bridge, simulator, tests) and `web/` (Dashboard).
- **Docker** (Docker Desktop w/ WSL 2 on Windows, or Docker Engine on Linux/macOS) — required to build/run `Dockerfile.bridge`.
- **Java 21 (JDK 21)** + **`firebase-tools`** (`npm i -g firebase-tools`) — required for the local Firebase Emulator sandbox and deploying to Firebase Hosting/RTDB.
- **PlatformIO CLI (`pio`)** or VS Code + PlatformIO IDE — required to build/flash `firmware/` or run native C++ tests.

> [!NOTE]
> **Windows PowerShell users:** Commands below use POSIX shell syntax. In PowerShell, set env vars with `$env:KEY = 'value'` instead of `export KEY=...`, and use `npm.cmd` / `firebase.cmd` if your execution policy blocks `.ps1` shims.

---

## Local Sandbox (Firebase Emulators)

Run the full stack (Dashboard + local MQTT broker + bridge + simulated ESP32) entirely on your machine with no Firebase or EMQX accounts. Safe to run alongside a live deployment.

```bash
# 1. Install dependencies (JDK 21 and firebase-tools must be on PATH)
npm --prefix tools ci
npm --prefix web ci

# 2. Terminal 1 — start Auth + RTDB emulators, loopback MQTT broker, bridge, and simulator
firebase emulators:exec --project demo-aquanode --only auth,database "node tools/local-sim.mjs"

# 3. Terminal 2 — start the Vite Dashboard pointed at the local emulators
VITE_AQUANODE_EMULATORS=1 npm --prefix web run dev
```

*PowerShell equivalent for Terminal 2:*

```powershell
$env:VITE_AQUANODE_EMULATORS = '1'
npm.cmd --prefix web run dev
```

Open the local URL printed by Vite and sign in with the built-in emulator account:
- **Email:** `team@example.test`
- **Password:** `emu-team-password`

Verify **Connected**, a new data point in **Water over time**, pump toggling (**Start/Stop the pump**), and **Feed the fish** (should settle to **Last fed just now**).

---

## Use the Hosted Dashboard

If your team already has the bridge and broker running:

1. Open the hosted Dashboard at **https://aquanode-bench-2611.web.app/** (or your own Firebase Hosting URL) and sign in with your Dashboard account.
2. Power on a configured ESP32 (or start the [simulated board](#run-the-simulated-board)).
3. Confirm the header reads **Connected** and **Checked just now**, and watch a new point appear under **Water over time** (default sampling interval: `10 s`, configurable from `2–3600 s` in **Settings → Checking the water**).
4. Test remote access from a phone on cellular data; the Dashboard can also be installed to a phone's Home Screen as a PWA.

---

## Run the Bridge with Docker

`Dockerfile.bridge` packages `tools/mqtt-bridge.mjs` and bakes in `web/firebase-config.json` at build time. If you are pointing at your own Firebase project, update `web/firebase-config.json` **before** building the image.

> [!WARNING]
> Run only **one** bridge instance per broker and device ID (`bench-01`). Two bridges share the same MQTT client ID (`aquanode-bridge-bench-01`) and will disconnect each other.

### 1. Build the image

```bash
docker build -f Dockerfile.bridge -t aquanode-bridge:local .
```

### 2. Create a runtime env file (outside the repo)

Keep credentials out of Git (e.g. `~/aquanode-bridge.env` or `%USERPROFILE%\aquanode-bridge.env`):

```dotenv
AQUANODE_MQTT_URL=mqtts://YOUR_BROKER_ADDRESS:8883
AQUANODE_MQTT_USERNAME=bridge
AQUANODE_MQTT_PASSWORD=YOUR_BRIDGE_MQTT_PASSWORD
AQUANODE_EMAIL=YOUR_FIREBASE_BRIDGE_EMAIL
AQUANODE_PASSWORD=YOUR_FIREBASE_BRIDGE_PASSWORD
```

### 3. Run and verify

```bash
docker run -d \
  --name aquanode-bridge \
  --restart unless-stopped \
  --env-file "$HOME/aquanode-bridge.env" \
  aquanode-bridge:local

docker logs -f aquanode-bridge
```

Look for:

```text
[bridge] connected for aquanode/bench-01/
```

<details>
<summary>Using a private broker CA certificate or running without Docker</summary>

**Private CA mount (Docker):**

```bash
docker run -d \
  --name aquanode-bridge \
  --restart unless-stopped \
  --env-file "$HOME/aquanode-bridge.env" \
  --mount "type=bind,source=$HOME/broker-ca.pem,target=/app/broker-ca.pem,readonly" \
  --env AQUANODE_MQTT_CA_FILE=/app/broker-ca.pem \
  aquanode-bridge:local
```

**Run directly with Node (dev):**

```bash
npm --prefix tools ci
set -a && source "$HOME/aquanode-bridge.env" && set +a
npm --prefix tools run bridge
```

**Updating config or image:**

```bash
docker stop aquanode-bridge && docker rm aquanode-bridge
# Re-run `docker run ...` (readings and settings remain safely in Firebase)
```

</details>

---

## Run the Simulated Board

Test a live EMQX broker, bridge, and hosted Dashboard without connecting an ESP32.

> [!IMPORTANT]
> Both the simulator and physical ESP32 connect as `bench-01`. **Unplug or stop the real ESP32** before running the simulator against the same broker.

```bash
npm --prefix tools ci

export AQUANODE_MQTT_URL="mqtts://YOUR_BROKER_ADDRESS:8883"
export AQUANODE_MQTT_USERNAME="esp32-bench"
export AQUANODE_MQTT_PASSWORD="YOUR_DEVICE_MQTT_PASSWORD"
# Optional for private CA brokers:
# export AQUANODE_MQTT_CA_FILE="/path/to/broker-ca.pem"

npm --prefix tools run fake
```

Look for `Fake bench-01 running` followed by `settings applied`. While running, test Dashboard controls (pump toggle, **Feed the fish** → logs `event: fed manual`) or use interactive keys in the simulator terminal:

- `c` — toggle cloudy water (triggers alerts & demos the **Skip-Feed Rule**)
- `f` — trigger a scheduled feed immediately
- `q` — quit
- Optional env flags: `SIM_FAST=1` (pump minutes run as seconds) and `SIM_CLOUDY=1` (boot in cloudy water)

---

## Flash & Set Up an ESP32

### 1. Configure credentials

Copy [firmware/include/secrets.example.h](firmware/include/secrets.example.h) to `firmware/include/secrets.h` (gitignored):

```bash
cp firmware/include/secrets.example.h firmware/include/secrets.h
```

Edit `firmware/include/secrets.h`:

```cpp
#define WIFI_SSID              "your-2.4GHz-wifi"
#define WIFI_PASSWORD          "wifi-password"
#define AQUANODE_MQTT_URI      "mqtts://your-broker-hostname:8883"
#define AQUANODE_MQTT_USERNAME "esp32-bench"
#define AQUANODE_MQTT_PASSWORD "broker-password"
// Paste the broker's trusted root CA (from EMQX Deployment Overview) on one line with \n escapes:
#define AQUANODE_MQTT_CA       "-----BEGIN CERTIFICATE-----\n...\n-----END CERTIFICATE-----\n"
```

> [!TIP]
> **Wi-Fi Setup Mode:** You can also configure or switch Wi-Fi without reflashing. When no Wi-Fi is saved (or `secrets.h` still holds the placeholder), or when you hold `BOOT` for `3 s` after startup (or run `wifi setup` over Serial), the ESP32 opens the **`AquaNode-Setup`** access point with a phone setup page. A network saved in Setup Mode overrides `secrets.h` and persists across reboots.

### 2. Stage 1 — Board-only network check (actuators disabled)

Stop the simulator first, plug in the bare ESP32 via a **USB data cable**, find its serial port (`pio device list`), and flash the safe bench build (sends fixed demo readings, leaves pump/feeder outputs disabled):

```bash
pio run -d firmware -e esp32dev-mqtt-bench -t upload --upload-port <PORT>
pio device monitor -d firmware --port <PORT>
```

Press **EN/RESET** if you missed boot logs and confirm `[mqtt] connected`. Verify readings and pump/feed command acknowledgments on the Dashboard. Close the monitor (`Ctrl+C`) before flashing again.

### 3. Stage 2 — Full hardware build

Verify pin assignments, voltage dividers (10 kΩ / 20 kΩ on pH & turbidity), 3.3 V power for DS18B20 & relay module, and external 5 V rail against [docs/PLAN.md (T0–T8)](docs/PLAN.md#thursday-nov-26-hardware-day-at-home), [docs/parts-list.md](docs/parts-list.md), and [pcb/README.md](pcb/README.md). Flash the full firmware with the ESP32 unplugged from external loads, then connect and verify components one at a time:

```bash
pio run -d firmware -e esp32dev -t upload --upload-port <PORT>
```

---

## Self-Host Firebase, EMQX & Bridge

To spin up your own completely independent AquaNode deployment:

### 1. Firebase (Auth, Realtime Database, Hosting)

1. In the [Firebase Console](https://console.firebase.google.com/), create a new project and note its **Project ID**.
2. **Authentication → Sign-in method:** enable **Email/Password**, then create **two users** under **Users**:
   - One for the Dashboard login.
   - One dedicated to the bridge (`AQUANODE_EMAIL` / `AQUANODE_PASSWORD`).
3. **Realtime Database → Create Database:** choose a region, start in **locked mode**, and copy the `databaseURL` (`https://<db>.<region>.firebasedatabase.app`).
4. **Project Overview → Add Web App (`</>`):** register an app and copy its `firebaseConfig` values (including `databaseURL`) into [web/firebase-config.json](web/firebase-config.json).
5. Build and deploy database rules and Hosting:

```bash
firebase login
npm --prefix web ci
npm --prefix web run build
firebase deploy --project <YOUR_PROJECT_ID> --only database,hosting
```

Save the printed **Hosting URL** and rebuild `Dockerfile.bridge` so the bridge image includes your updated `web/firebase-config.json`.

### 2. EMQX Serverless (MQTT Broker)

1. In the [EMQX Cloud Console](https://cloud-intl.emqx.com/console/), create a **Serverless** deployment (`Spend Limit: 0` for the free tier) and wait for **Running**.
2. From **Deployment Overview**, copy the broker **Address** (`mqtts://<address>:8883`) and download the **CA Certificate** for the ESP32 firmware.
3. Under **Access Control → Authentication**, add two users:
   - `esp32-bench` (for ESP32 / simulator)
   - `bridge` (for the Docker bridge)
4. Under **Access Control → Authorization → Username**, add least-privilege topic rules under `aquanode/bench-01/` (one rule per topic, **Allow**), followed by a trailing **Deny** fallback:

| Username | Action | Permission | Topics (`aquanode/bench-01/...`) |
| --- | --- | --- | --- |
| `esp32-bench` | Publish | Allow | `readings`, `status`, `alerts`, `events`, `command-results` |
| `esp32-bench` | Subscribe | Allow | `settings`, `commands` |
| `bridge` | Subscribe | Allow | `readings`, `status`, `alerts`, `events`, `command-results` |
| `bridge` | Publish | Allow | `settings`, `commands` |
| `esp32-bench` & `bridge` | Publish and Subscribe | **Deny** | `#` *(add last as fallback)* |

Full topic payload and command-expiry details live in [docs/mqtt.md](docs/mqtt.md).

### 3. Deploy the Bridge to an Always-On Server (Docker / Dokploy)

Run the same Docker image on any Linux VPS or homelab with `--restart unless-stopped` so remote Dashboard access continues when your laptop is off.

To publish your image to a container registry (e.g., Docker Hub):

```bash
docker login
docker tag aquanode-bridge:local <YOUR_DOCKER_HUB_USER>/aquanode-bridge:v1
docker push <YOUR_DOCKER_HUB_USER>/aquanode-bridge:v1
```

**Dokploy deployment:**
1. Create an **Application** named `aquanode-bridge` using either:
   - **Git / Dockerfile** source (`Dockerfile.bridge`, context `.`), or
   - **Docker** image source (your pushed image, or `pandesalpanpan/aquanode-bridge:3369434` if using the existing team Firebase project).
2. Under **Environment**, add the five runtime variables (`AQUANODE_MQTT_URL`, `AQUANODE_MQTT_USERNAME`, `AQUANODE_MQTT_PASSWORD`, `AQUANODE_EMAIL`, `AQUANODE_PASSWORD`).
3. Keep **1 replica**, leave **Domains** and **Ports** empty, and (if using a private CA) add a **File Mount** at `/app/broker-ca.pem` with `AQUANODE_MQTT_CA_FILE=/app/broker-ca.pem`.
4. Stop any local bridge for `bench-01`, deploy, and verify `[bridge] connected for aquanode/bench-01/` in the logs.

---

## Verification & Tests

```bash
# End-to-end MQTT + Firebase Auth/RTDB emulator smoke test
# (readings, history, interval changes, pump/feed/calibration commands, dedupe, expiry)
firebase emulators:exec --project demo-aquanode --only auth,database "node tools/mqtt-smoke.mjs"

# Fast unit tests (no emulators required)
npm --prefix tools run test:interval
npm --prefix tools run test:calibration

# Firmware native C++ unit tests (no ESP32 required)
pio test -d firmware -e native

# Wokwi simulated hardware build (see firmware/wokwi/README.md for CLI scenarios)
pio run -d firmware -e wokwi
```

To run the live Firebase API smoke test against a running simulator or `esp32dev-mqtt-bench` board (sends a `feed_now` and toggles the pump—do not run against live hardware with fish food loaded):

```bash
AQUANODE_TEAM_EMAIL=... AQUANODE_TEAM_PASSWORD=... npm --prefix tools run smoke
```

---

## Hardware, PCB & Enclosures

- **Wiring & BOM:** [docs/parts-list.md](docs/parts-list.md) and [docs/PLAN.md](docs/PLAN.md#default-wiring-follows-aquanode_schematic_v1-except-the-relay)
- **KiCad PCB:** [pcb/README.md](pcb/README.md) (one-sided 100 × 84 mm board, toner-transfer PDFs, pin headers: `GPIO35` pH, `GPIO34` turbidity, `GPIO25` DS18B20, `GPIO26` pump relay, `GPIO13` feeder servo)
- **3D-Printed Feeder:** [cad/feeder/README.md](cad/feeder/README.md) (Aquassist-derived black & white Archimedes screw feeder for SGD90-360 continuous servo, 4.6 mm glass hook; includes all 6 original Aquassist files + Carl's `Main_Body-FINAL` edits)
- **3D-Printed Component Box:** [cad/component-box/README.md](cad/component-box/README.md) (hang-on-glass enclosure with hinged door and 4010 exhaust fan)

| 3D-Printed Feeder (Assembled) | 3D-Printed Feeder (Exploded) | 3D-Printed Component Box |
|---|---|---|
| ![Feeder assembled](cad/feeder/preview_assembled.png) | ![Feeder exploded](cad/feeder/preview_exploded.png) | ![Component Box](cad/component-box/preview_front.png) |

---

## Troubleshooting

| Symptom | Fix |
| --- | --- |
| `docker version` fails or shows Client only | Start Docker Desktop / Docker daemon and verify Linux containers are active. |
| Container name `aquanode-bridge` already in use | Inspect with `docker ps -a --filter name=aquanode-bridge`; `docker start` it, or `docker rm -f aquanode-bridge` after changing the env file or rebuilding the image. |
| Bridge container keeps restarting | Check `docker logs --tail 30 aquanode-bridge`. Verify `AQUANODE_MQTT_URL`, both MQTT & Firebase bridge credentials, and that no second bridge is running for `bench-01`. |
| Simulator never prints `settings applied` | Verify bridge logs, `mqtts://` URL/port, device credentials, optional `AQUANODE_MQTT_CA_FILE`, and EMQX ACL subscribe permission on `aquanode/bench-01/settings`. |
| Dashboard shows **Not connected yet** or **Offline since…** | Check ESP32 power & 2.4 GHz Wi-Fi (or simulator terminal), bridge logs, and ensure only one `bench-01` device is connected. |
| Readings arrive but pump/feed commands stay pending | Verify device ACL permissions (`commands` subscribe, `command-results` publish) and avoid queueing duplicate commands while one is still pending. |
| PlatformIO upload stalls at `Connecting...` or misses port | Use a data-capable USB cable, close any open `pio device monitor`, and hold the ESP32 **BOOT** button while `Connecting...` prints. |
| ESP32 flashes OK but never connects to MQTT | Open `pio device monitor`, press **EN/RESET**, and inspect boot logs for Wi-Fi (must be 2.4 GHz), `AQUANODE_MQTT_URI`, credentials, or CA mismatch. |
| Firebase emulators fail with port conflict (`9000` / `9099`) | Stop other `local-sim.mjs` / emulator sessions or free ports `9000` and `9099` before restarting. |
