# AquaNode setup and testing guide

AquaNode shows water readings and lets you control the pump and feeder from a browser. Docker runs the bridge that carries messages between EMQX and Firebase. If your team already runs the bridge, you can open the hosted Dashboard or test it with the simulator. An always-on server is useful when the bridge needs to keep working after you turn off your computer.

| What you want to do | Start here |
| --- | --- |
| Set up the bridge on your computer | [Run the bridge with Docker locally](#run-the-bridge-with-docker-locally) |
| Use the existing Dashboard with a configured ESP32 | [Use the hosted Dashboard](#use-the-hosted-dashboard) |
| Try the real hosted Dashboard without an ESP32 | [Run a simulated board](#run-a-simulated-board) |
| Set up a new or unconfigured ESP32 | [Set up a new ESP32](#set-up-a-new-esp32) |
| Practice without a team login or access to the cloud services | [Practice entirely on your computer](#practice-entirely-on-your-computer) |
| Set up your own Firebase project and EMQX broker | [Set up Firebase and EMQX](#set-up-firebase-and-emqx) |
| Keep the bridge running on a server | [Move the bridge to a server](#move-the-bridge-to-a-server) |

## Run the bridge with Docker locally

This setup runs the bridge on your Windows computer. Firebase still hosts the Dashboard and database, and EMQX still hosts the MQTT broker. You’ll need the broker URL, its bridge MQTT login, and the bridge’s Firebase email and password. Get these from your team administrator or follow [Set up Firebase and EMQX](#set-up-firebase-and-emqx) for a fresh project. If you just want to try AquaNode with practice data, use [local practice](#practice-entirely-on-your-computer).

### Build the image

1. Before installing Docker Desktop, search for **PowerShell** in the Windows Start menu and choose **Run as administrator**. Type `wsl --version` and press **Enter**. Docker Desktop uses Windows Subsystem for Linux (WSL) to run the bridge. If WSL is missing, run `wsl --install` and restart Windows. If WSL is installed but the command shows no version or a version below 2.1.5, run `wsl --update` and restart if prompted. Then download **Docker Desktop for Windows** for your processor, open the installer, and choose **WSL 2** if asked. Open **Docker Desktop** from Start and wait for the engine to start. [Docker Desktop for Windows](https://docs.docker.com/desktop/setup/install/windows-install/) · [Microsoft’s WSL setup](https://learn.microsoft.com/en-us/windows/wsl/install)
2. Open PowerShell in the project folder that contains both `Dockerfile.bridge` and `firebase.json`. If a file is missing, follow the [Docker download steps](#download-the-project-files). If you configured Firebase in another project copy, copy its updated `web/firebase-config.json` into the Docker project’s `web` folder before building.
3. Follow the commands below. `docker version` should list both **Client** and **Server**. The final dot in the build command points Docker to the current folder. The build creates an image named `aquanode-bridge:local`.

   ```powershell
   docker version
   docker build -f Dockerfile.bridge -t aquanode-bridge:local .
   ```

4. In Docker Desktop, choose **Images** in the sidebar. Search for `aquanode-bridge` and check that the `local` tag appears. Continue to the environment file below so Docker can pass all five connection settings into the container when you start it. [Docker Desktop Images](https://docs.docker.com/desktop/use-desktop/images/)

### Enter the bridge logins

1. Run the lines below in PowerShell. They open a configuration file in Notepad in your Windows user folder, outside the project. If you already have that file, the commands open it as-is.

   ```powershell
   $bridgeEnv = Join-Path $env:USERPROFILE 'aquanode-bridge.env'
   if (-not (Test-Path $bridgeEnv)) { New-Item -ItemType File -Path $bridgeEnv | Out-Null }
   notepad $bridgeEnv
   ```

2. Paste these five lines into Notepad. Replace everything after each `=` with the real value. Keep one setting per line and save with **Ctrl+S**. This file contains passwords. Keep it out of Git and shared folders.

   ```dotenv
   AQUANODE_MQTT_URL=mqtts://BROKER_ADDRESS:8883
   AQUANODE_MQTT_USERNAME=YOUR_BRIDGE_MQTT_USERNAME
   AQUANODE_MQTT_PASSWORD=YOUR_BRIDGE_MQTT_PASSWORD
   AQUANODE_EMAIL=YOUR_FIREBASE_BRIDGE_EMAIL
   AQUANODE_PASSWORD=YOUR_FIREBASE_BRIDGE_PASSWORD
   ```

### Start and verify the bridge

1. If another bridge already serves this same broker and `bench-01`, coordinate with its owner to stop it before starting yours. Both copies use the same MQTT client ID. If your team’s server already runs the bridge and you only need to test the Dashboard, go straight to [Run a simulated board](#run-a-simulated-board).
2. In PowerShell, run the commands below. The first returns a long container ID. The second follows the logs. Look for `[bridge] connected for aquanode/bench-01/`. Press **Ctrl+C** to exit the log view. The container keeps running in the background.

   ```powershell
   docker run --detach --name aquanode-bridge --restart unless-stopped --env-file "$env:USERPROFILE\aquanode-bridge.env" aquanode-bridge:local
   docker logs --follow aquanode-bridge
   ```

   The EMQX Serverless connection uses the container’s trusted certificates. If your broker needs a private CA, keep the certificate at `broker-ca.pem` in your Windows user folder and use this `docker run` command in place of the first one above. The file is mounted inside the container so the bridge can read it. [Docker run options](https://docs.docker.com/reference/cli/docker/container/run/)

   ```powershell
   docker run --detach --name aquanode-bridge --restart unless-stopped --env-file "$env:USERPROFILE\aquanode-bridge.env" --mount "type=bind,source=$env:USERPROFILE\broker-ca.pem,target=/app/broker-ca.pem,readonly" --env AQUANODE_MQTT_CA_FILE=/app/broker-ca.pem aquanode-bridge:local
   ```

3. Follow [Run a simulated board](#run-a-simulated-board) or power on your configured ESP32. Sign in to the Dashboard for this Firebase project and check for **Connected** and a new point under **Water over time**. The bridge log confirms the MQTT connection. The Dashboard shows **Connected** after the simulator or board checks in.
4. Leave Docker Desktop and the computer on while using the local bridge. Run `docker stop aquanode-bridge` to stop it and `docker start aquanode-bridge` to start it again. If you change the environment file or rebuild the image, stop the container and run `docker rm aquanode-bridge` before repeating the `docker run` command. Removing the container leaves readings and settings in Firebase.

### Check the container in Docker Desktop

In Docker Desktop, click **Containers**, search for `aquanode-bridge`, then select its row. Open **Logs** and look for `[bridge] connected for aquanode/bench-01/`. You can also start or stop that container from its row. The Ports field can stay empty because the bridge connects out to Firebase and EMQX. [Docker Desktop Containers](https://docs.docker.com/desktop/use-desktop/container/)

## Use the hosted Dashboard

1. Get the Dashboard email and password from your team’s AquaNode administrator. Open [the hosted Dashboard](https://aquanode-bench-2611.web.app/) on your phone or computer and select **Sign in**.
2. If the ESP32 already runs AquaNode MQTT firmware and uses the current Wi-Fi and broker settings, plug it into its power supply. Moving the bridge to the server requires no new firmware upload. If this is a new board or the Wi-Fi or broker settings changed, follow [Set up a new ESP32](#set-up-a-new-esp32).
3. Wait for **Connected** near the top of the Dashboard. Scroll to **Water over time** and watch for a new point at the right edge. On a healthy tank the message above the readings also shows **Checked just now** after an update. The default reading interval is 10 seconds, but the team can change it under **Checking the water** in Settings. Old readings can still be visible when the board is offline.
4. To confirm access away from the tank, open the Dashboard on a phone using mobile data and watch for a new reading. Your phone can use mobile data while the ESP32 stays on its configured Wi-Fi. If your team runs the bridge on a server, the bridge keeps working when your laptop is off.

## Run a simulated board

The simulator sends sample readings to the hosted Dashboard for the broker you configure. It runs only while its PowerShell window stays open. The simulator and real board both use the device name `bench-01`. **Unplug the real board if it uses this same broker before you start the simulator.** Coordinate with anyone using that hosted Dashboard because they will see its sample readings and history.

### Prepare a Windows computer

1. Install Node.js **24 LTS** using the Windows installer. Leave the installer’s option to add Node.js to PATH enabled, if shown. Close and reopen PowerShell after installing. [Node.js downloads](https://nodejs.org/en/download)
2. If you set up your own Firebase and EMQX, use the same project folder you configured. If you are testing the team’s setup and need a copy, follow [Download the project files](#download-the-project-files).
3. In File Explorer, click the address bar in that folder, type `powershell`, and press **Enter**. Copy each line below into that window and press **Enter**. The first line should print a version beginning with `v24.`. The second line should finish and return you to the PowerShell prompt.

   ```powershell
   node --version
   npm.cmd --prefix tools ci
   ```

### Start the simulator and test the Dashboard

1. Get the **device-side MQTT connection details** from the administrator. You need the broker URL in the form `mqtts://broker-address:8883`, the device MQTT username, and its password. The Dashboard email and password are a separate sign-in. If the administrator supplies a required broker CA certificate, save the certificate file and follow the optional step below.
2. Paste the following block into the same PowerShell window. Enter the real broker URL, username, and password when prompted. The password is hidden as you type. Press **Enter** after each answer. The settings apply to this PowerShell window.

   ```powershell
   $env:AQUANODE_MQTT_URL = Read-Host 'Broker URL including mqtts:// and port'
   $env:AQUANODE_MQTT_USERNAME = Read-Host 'Device MQTT username'
   $mqttPassword = Read-Host 'Device MQTT password' -AsSecureString
   $env:AQUANODE_MQTT_PASSWORD = [System.Net.NetworkCredential]::new('', $mqttPassword).Password
   Remove-Variable mqttPassword
   ```

   If your administrator says the simulator needs a CA certificate file, run this line and enter its full Windows file path without quotation marks.

   ```powershell
   $env:AQUANODE_MQTT_CA_FILE = Read-Host 'Full path to the broker CA certificate'
   ```

3. Run the simulator. Leave PowerShell open. Look for `Fake bench-01 running` and, after it receives the Dashboard settings from the broker, `settings applied`.

   ```powershell
   npm.cmd --prefix tools run fake
   ```

4. Open the [team Dashboard](https://aquanode-bench-2611.web.app/) if you are testing the team broker. If you set up your own Firebase and EMQX, open the **Hosting URL** printed by your Firebase deployment and sign in with the Dashboard account you created. Wait for **Connected** and a new point under **Water over time**. Find the two controls below the readings. Select **Start the pump** or **Stop the pump**, whichever is visible. The label should switch to the opposite action. Select **Feed the fish** once. **Feeding…** should clear and **Last fed just now** should appear below **Feed the fish**. The simulator window also logs `event: fed manual`. If a control stays pending, check that the simulator still prints new readings and follow [Troubleshooting](#troubleshooting) before sending another command.
5. Press **Ctrl+C** in the simulator window to stop it, then close that PowerShell window. You can now power the real ESP32 back on. Leave the bridge running where you started it.

## Set up a new ESP32

Use the bench firmware for your first upload. It sends fixed readings and disables actuator outputs. Start with the ESP32 by itself and leave the pump and feeder disconnected. Get the Wi-Fi name and password, broker URL, device MQTT username and password, and broker CA certificate from the person who set up AquaNode. If you need the code, [download the project files](#download-the-project-files).

1. Install Visual Studio Code. In VS Code, click **Extensions** in the left sidebar, search for **PlatformIO IDE**, and select **Install**. Select **File → Open Folder** and open the project’s `firmware` folder. Wait for PlatformIO to finish installing its tools. Press **Ctrl+Shift+P**, type **PlatformIO: New Terminal**, and press **Enter**. If the command is unavailable, wait for PlatformIO to finish initializing and try again. Run the `pio` commands below in that terminal. [Visual Studio Code downloads](https://code.visualstudio.com/download) · [PlatformIO installation](https://docs.platformio.org/en/stable/integration/ide/vscode.html)
2. In the firmware folder’s `include` directory, create `secrets.h` from `secrets.example.h` if it is missing. In the PlatformIO terminal, run `if (-not (Test-Path include/secrets.h)) { Copy-Item include/secrets.example.h include/secrets.h }`. Then open `include/secrets.h` from VS Code’s **Explorer**. Fill in `WIFI_SSID` (the exact 2.4 GHz Wi-Fi name), `WIFI_PASSWORD`, `AQUANODE_MQTT_URI` (the broker URL), `AQUANODE_MQTT_USERNAME`, and `AQUANODE_MQTT_PASSWORD`. Leave each value inside its quotation marks and save with **Ctrl+S**. Keep `secrets.h` on your computer.
3. For EMQX Serverless, the administrator can download the broker CA certificate from **Deployment Overview**. Open the certificate file in a text editor. It starts with `-----BEGIN CERTIFICATE-----`, has several lines of certificate text, and ends with `-----END CERTIFICATE-----`. Replace line breaks with the two typed characters `\n` so the whole certificate fits inside one pair of quotes in `secrets.h`. The example below shows two shortened lines. Use all lines from your certificate file, then save. [EMQX connection guide](https://docs.emqx.com/en/cloud/latest/deployments/port_guide_serverless.html)

   ```cpp
   #define AQUANODE_MQTT_CA "-----BEGIN CERTIFICATE-----\nFIRST_LINE_FROM_FILE\nSECOND_LINE_FROM_FILE\n-----END CERTIFICATE-----\n"
   ```

4. Stop the simulator if it is running against the same broker. With the ESP32 unplugged, run `pio device list`, plug it in with a USB data cable, then run `pio device list` again. Find the new port. Windows names it something like `COM5`. Run these commands one at a time. Replace `COM5` in both lines with the port you found. Wait for **SUCCESS** before starting the monitor.

   ```powershell
   pio run -e esp32dev-mqtt-bench -t upload --upload-port COM5
   pio device monitor --port COM5
   ```

5. Wait for upload success before starting the monitor. If prompted, select the same COM port. Look for `[mqtt] connected`. If you missed the startup lines, press the ESP32’s **EN** or **RESET** button once with the monitor open. Sign in to the hosted Dashboard and verify a new reading. With only the board connected, use the same Dashboard controls as the simulator test to check that it responds. Close the monitor with **Ctrl+C** before another upload.
6. After the board-only network check, use [checkpoints T0–T8 in the hardware bench plan](PLAN.md#thursday-nov-26-hardware-day-at-home) with the person responsible for wiring. Verify the pin assignments and voltages first. At T1, upload the full `esp32dev` build with the ESP32 still by itself. Then connect and test one part at a time. Use your board’s COM port in the command.

   ```powershell
   pio run -e esp32dev -t upload --upload-port COM5
   ```

## Download the project files

**For Docker or your own Firebase and EMQX setup**, open the [AquaNode deployment branch](https://github.com/PandesalPanpan/Aquanode/tree/codex/aquanode-dokploy). **For the team’s hosted setup or local practice**, open the [main AquaNode repository](https://github.com/PandesalPanpan/Aquanode).

Choose **Code → Download ZIP**. In File Explorer, right-click the ZIP and select **Extract All**. Open the extracted folder that contains `firebase.json` and the `firmware`, `tools`, and `web` folders. The deployment branch copy also contains `Dockerfile.bridge`. To open PowerShell here, type `powershell` in the File Explorer address bar and press **Enter**.

## Practice entirely on your computer

This option runs a local copy of the Dashboard and simulator with practice data. It uses a small substitute for Firebase called an emulator. You need internet for the initial downloads. You can leave the hosted Dashboard and its real device running while you practice here.

1. Complete [Prepare a Windows computer](#prepare-a-windows-computer). On the Java download page, choose **JDK 21 → Windows → x64 → MSI** for most Windows PCs. Choose **aarch64** if you use Windows on ARM. Run the installer. Reopen PowerShell in the project folder and run `java -version`. Look for version `21`. Then install the Firebase command-line tool and Dashboard dependencies.

   ```powershell
   npm.cmd install --global firebase-tools
   firebase.cmd --version
   npm.cmd --prefix web ci
   ```

   [Java 21 installer](https://adoptium.net/temurin/releases/?version=21) · [Firebase Emulator Suite setup](https://firebase.google.com/docs/emulator-suite/install_and_configure)

   If `java -version` prints an older version, find the new Java folder in File Explorer. With the default installer settings it is under `C:\Program Files\Eclipse Adoptium` and starts with `jdk-21`. Open that folder, copy its path from the address bar, then paste this block into your first PowerShell window. Enter the path you copied when prompted. This changes which Java that PowerShell window uses.

   ```powershell
   $javaFolder = Read-Host 'Full path of the jdk-21 folder'
   $env:PATH = "$javaFolder\bin;$env:PATH"
   java -version
   ```

2. In the first PowerShell window, run this command. Leave it open once it prints `[sim] running`. Use the project name `demo-aquanode` exactly as shown.

   ```powershell
   firebase.cmd emulators:exec --project demo-aquanode --only auth,database 'node tools/local-sim.mjs'
   ```

3. Open a second PowerShell window from the same folder in File Explorer. Run both lines below. Open the **Local** address printed by Vite in a browser on this computer. Leave this window open too.

   ```powershell
   $env:VITE_AQUANODE_EMULATORS = '1'
   npm.cmd --prefix web run dev
   ```

4. Sign in to the local Dashboard with `team@example.test` and `emu-team-password`. These are the built-in practice credentials. Check for **Connected** and a new point under **Water over time**. Select **Start the pump** or **Stop the pump** and wait for the label to switch. Select **Feed the fish** once and wait for **Last fed just now** below it. Press **Ctrl+C** in both PowerShell windows when you’re done.

## Set up Firebase and EMQX

First, follow the [Docker download steps](#download-the-project-files). Use that same extracted folder for the Firebase configuration, the Docker build, and the simulator. You’ll need a Google account that can administer Firebase and an EMQX Cloud account. Once both services are ready, run the bridge locally with Docker and test it with the simulator or board.

### Firebase for sign-in, readings, and the Dashboard

#### Create the project

1. Open the Firebase console and choose **Add project** or **Create a project**. Enter a name such as `AquaNode Demo` and select **Continue**.
2. Follow the remaining project prompts. Google Analytics is optional for this setup. When Firebase finishes, open the project and note its **Project ID** under the gear icon beside **Project Overview → Project settings**. Use this ID for the deployment command later. [Firebase console](https://console.firebase.google.com/) · [Firebase project walkthrough](https://firebase.google.com/codelabs/firebase-get-to-know-web)

#### Enable email sign-in and add two users

1. Open **Authentication** from the project sidebar. Select **Get started** if it appears. Under **Sign-in method**, select **Email/Password**, turn on **Enable** for email and password sign-in, and select **Save**.
2. Open the **Users** tab and select **Add user**. Enter the email and password the team will use on the Dashboard. Select **Add user** to save it. Repeat with a different email and password for the bridge. The bridge email and password go in `AQUANODE_EMAIL` and `AQUANODE_PASSWORD` in the Docker environment file. [Firebase email and password sign-in](https://firebase.google.com/docs/auth/web/password-auth)

#### Create the database and register the web app

1. In the project sidebar, open **Realtime Database** and select **Create Database**. Choose the region your project should use, select **Next**, choose **Start in locked mode**, and select **Enable**. On the **Data** tab, copy the database URL. It will look like `https://YOUR_DATABASE.REGION.firebasedatabase.app` or `https://YOUR_DATABASE.firebaseio.com`. [Firebase Realtime Database setup](https://firebase.google.com/docs/database/web/start)
2. Open **Project Overview** and click the **Web** icon `</>`. Enter a nickname such as `AquaNode Dashboard` and click **Register app**. The existing repository already configures Hosting, so you can leave the Hosting checkbox clear here. Copy the values in the `firebaseConfig` box. You can find them again under **Project settings → General → Your apps** by selecting that web app. [Firebase web app registration](https://firebase.google.com/codelabs/firebase-get-to-know-web#4)
3. Open `web/firebase-config.json` in the AquaNode project folder. Replace the matching values with the values from `firebaseConfig`, keeping the JSON property names and double quotes. Set `databaseURL` to the database URL you copied in step 1. For example, a line in the file should look like `"databaseURL": "https://YOUR_DATABASE.REGION.firebasedatabase.app"`. Keep the comma if other fields follow. Save the file before building either the Dashboard or bridge image. The Firebase account passwords belong in the login fields and environment file. [Firebase web configuration](https://firebase.google.com/docs/projects/learn-more#config-files-objects)

#### Publish the Dashboard

Open PowerShell in the project folder. Install Node.js 24 LTS if needed, then run the commands below. Replace `YOUR_PROJECT_ID` with the **Project ID** from Firebase project settings. `firebase.cmd login` opens a browser for your administrator Google sign-in.

```powershell
npm.cmd install --global firebase-tools
firebase.cmd login
npm.cmd --prefix web ci
npm.cmd --prefix web run build
firebase.cmd deploy --project YOUR_PROJECT_ID --only 'database,hosting'
```

Save the **Hosting URL** printed at the end. Open it and sign in with the team account you added. Use that URL for every Dashboard check on this new setup. The included database rules grant signed-in Firebase users access to AquaNode data. Use a dedicated team or demo project with suitable access controls for the people who will use it. [Node.js downloads](https://nodejs.org/en/download) · [Firebase Hosting setup](https://firebase.google.com/docs/hosting/quickstart)

### EMQX for MQTT messages

#### Open or create a Serverless broker

1. Sign in to the EMQX Cloud console. If you already have a broker, open its deployment and go to the next section. For a fresh setup, open **Projects** and use **New Project** if you need a project. Enter a name such as `AquaNode Demo`.
2. In that project select **New Deployment**, then **EMQX Broker** if prompted and **Serverless** for the plan. Enter a deployment name such as `aquanode-demo` and check that the right project is selected. Leave **Spend Limit** at `0` if you want the free quota only. Review the summary and the usage terms before selecting **Deploy**. Wait for **Running**. [EMQX Cloud console](https://cloud-intl.emqx.com/console/) · [EMQX Serverless setup](https://docs.emqx.com/en/cloud/latest/create/serverless.html)

#### Copy the broker connection details

In your broker’s **Deployment Overview**, find **MQTT Connection Information**. Copy the **Address** and use the TLS port `8883`. If the address were `example-broker.emqxsl.com`, the URL to enter in AquaNode would be `mqtts://example-broker.emqxsl.com:8883`. Use your actual address. Download **CA Certificate** from the same area for the ESP32 setup. [EMQX Serverless connection details](https://docs.emqx.com/en/cloud/latest/create/serverless.html#connection-information)

#### Add the board and bridge logins

In the deployment sidebar open **Access Control → Authentication**. Under **Default Authentication**, click **Add**. Fill in **Username** with `esp32-bench` and **Password** with a password you choose, then click **Confirm**. Repeat with `bridge` and a different password. Use `esp32-bench` for the ESP32 or simulator. Enter the `bridge` login in `AQUANODE_MQTT_USERNAME` and `AQUANODE_MQTT_PASSWORD` in the Docker environment file. [EMQX authentication setup](https://docs.emqx.com/en/cloud/latest/create/serverless.html#connect-to-serverless-deployment-using-mqttx)

#### Set what each login can send or receive

Open **Access Control → Authorization**, select **Username**, then click **Add**. To add the first device rule, enter `esp32-bench` in **Username**, `aquanode/bench-01/readings` in **Topic**, choose **Publish** for **Action** and **Allow** for **Permission**, then save. Repeat for the full topics in the table. Each comma-separated suffix is a separate entry. Use the username you created for each role. [EMQX username authorization](https://docs.emqx.com/en/cloud/latest/deployments/default_authz.html#add-username-authorization)

| MQTT login | Action | Topic suffixes after `aquanode/bench-01/` |
| --- | --- | --- |
| Device | Publish | `readings`, `status`, `alerts`, `events`, `command-results` |
| Device | Subscribe | `settings`, `commands` |
| Bridge | Subscribe | `readings`, `status`, `alerts`, `events`, `command-results` |
| Bridge | Publish | `settings`, `commands` |

Add one final rule for each username. Enter `#` in **Topic**, choose **Publish and Subscribe** for **Action**, and choose **Deny** for **Permission**. Add these after the specific rules above so they serve as the fallback. Give the device login and broker URL to the team. Keep the bridge login for the Docker environment file.

After [starting the local Docker bridge](#run-the-bridge-with-docker-locally), follow the [simulator](#run-a-simulated-board) or [board-only](#set-up-a-new-esp32) check. Use the new Firebase **Hosting URL** and **Dashboard account** in the browser. In the simulator or firmware, use the new EMQX broker URL and device MQTT login. Stop only test devices or bridges that use this broker and `bench-01`.

## Move the bridge to a server

Any always-on server with Docker can run the bridge. Use the same [Docker setup](#run-the-bridge-with-docker-locally), with the server’s path to the environment file. You can build the image on the server or pull one you built and published to a container registry. A published image contains the Firebase configuration from when it was built. Build an image with your own `web/firebase-config.json` if you use a different Firebase project. The bridge makes outbound connections to EMQX and Firebase. It needs no public port or domain.

For example, on a Linux server with Docker and the environment file in your home directory, run the command below after building `aquanode-bridge:local` on that server. If you pulled an image, replace `aquanode-bridge:local` with its image reference.

```sh
docker run --detach --name aquanode-bridge --restart unless-stopped --env-file "$HOME/aquanode-bridge.env" aquanode-bridge:local
docker logs --follow aquanode-bridge
```

To use your own published image, create a repository in a container registry your server can access. For Docker Hub, sign in with `docker login` and replace `YOUR_DOCKER_HUB_NAME` below with your account name. Use the resulting image reference on the server. Enter runtime credentials on the server as you did locally. [Docker Hub image publishing](https://docs.docker.com/docker-hub/repos/manage/hub-images/push/)

```powershell
docker tag aquanode-bridge:local YOUR_DOCKER_HUB_NAME/aquanode-bridge:v1
docker push YOUR_DOCKER_HUB_NAME/aquanode-bridge:v1
```

### Example using Dokploy

Dokploy is one way to manage the container on a server. This example assumes Dokploy is already installed and you have an image in a registry the server can read.

1. In your Dokploy project, create an **Application** named `aquanode-bridge`. In the application’s source settings choose **Docker**, then enter the image reference. For the existing team Firebase project, the sample image reference is `pandesalpanpan/aquanode-bridge:3369434`. If you chose a different Firebase project, use your own published image. [AquaNode bridge images](https://hub.docker.com/r/pandesalpanpan/aquanode-bridge/tags) · [Dokploy Docker source](https://docs.dokploy.com/docs/core/providers#docker-applications)
2. Under **Environment**, enter the five `KEY=value` lines from [Enter the bridge logins](#enter-the-bridge-logins), using the actual runtime values. Use one replica and leave domains and published ports empty. If you need a private broker CA, add it under **Advanced → Mounts** as a **File Mount** at `/app/broker-ca.pem`, and set `AQUANODE_MQTT_CA_FILE=/app/broker-ca.pem`. [Dokploy file mounts](https://docs.dokploy.com/docs/core/applications/advanced#volumesmounts)
3. Stop the local bridge if it serves the same broker and `bench-01`, then select **Deploy**. Open the application’s logs and look for `[bridge] connected for aquanode/bench-01/`. Test with a simulator or board check-in from the Dashboard for this Firebase project.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| `docker version` shows Client only or can’t connect to the Docker daemon | Open Docker Desktop and wait for its engine to start. Check that it is running Linux containers, then run `docker version` again. |
| Docker says the name `aquanode-bridge` is already in use | Run `docker ps -a --filter name=aquanode-bridge`. Use `docker start aquanode-bridge` if it’s the container you already set up. Recreate it only if its image or environment file changed. |
| The bridge container keeps restarting | Run `docker logs --tail 30 aquanode-bridge`. Check the broker URL and the two bridge logins in the environment file. Recreate the container after changing the file. |
| The Dashboard rejects the sign-in | Use the Firebase Dashboard account. Check whether you opened the hosted page or the local practice page and use the corresponding login. |
| PowerShell says `npm`, `firebase`, or `java` is unrecognized | Confirm the installation, close and reopen PowerShell, and repeat the version check. Use `npm.cmd` and `firebase.cmd` for the commands in this guide. |
| PowerShell says the `tools` or `web` directory is missing | Reopen PowerShell in the folder containing `firebase.json`, `tools`, and `web`. The `--prefix` commands start from that folder. |
| The simulator reports a broker error or never prints `settings applied` | Check the `mqtts://` URL and port, the device MQTT credentials, and the certificate file if your administrator provided one. If `Fake bench-01 running` appears but settings never arrive, check the bridge logs and the device account’s permission to subscribe to `aquanode/bench-01/settings`. |
| The Dashboard says **Not connected yet** or **Offline since…** | Check ESP32 power and 2.4 GHz Wi-Fi, or check whether the simulator is still running. Check the bridge log on the computer or server that runs it. Only one device should be active on the same broker as `bench-01`. |
| The readings appear but a control remains pending | Check the device’s connection and its command permissions. In the simulator, look for the command in PowerShell. Avoid repeating a live pump or feeder request while the first one may still be pending. |
| PlatformIO can’t find the board | Try a USB data cable and another USB port. Use `pio device list` before and after you plug it in. Close any open serial monitor before uploading. |
| Upload stalls at `Connecting...` | If your ESP32 has a **BOOT** button, hold it as the uploader prints `Connecting...`. Release it when upload progress appears. If the board still won’t connect, ask the hardware lead to check the board model and its USB driver. |
| Upload succeeds but no MQTT connection appears | In the monitor, press **EN** or **RESET** and read the first lines. Check the Wi-Fi name and password, 2.4 GHz network, broker URL, device MQTT login, and the CA line in `secrets.h`. Close the monitor before uploading a correction. |
| Local practice says a port is already in use | Stop other AquaNode practice windows with **Ctrl+C**. If Firebase still reports a conflict, run `Get-NetTCPConnection -LocalPort 9099,9000 -State Listen` in PowerShell. The `OwningProcess` column gives the PID you can match in Task Manager’s **Details** tab. Close the matching app if you recognize it and can safely close it. Then restart the first local practice command. |
