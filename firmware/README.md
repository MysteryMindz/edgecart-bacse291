# ESP32-CAM CameraWebServer setup

These instructions assume the common AI-Thinker ESP32-CAM with an OV2640 camera.

## Hardware needed

- ESP32-CAM
- ESP32-CAM-MB programmer, or a suitable USB-to-TTL adapter
- Stable 5 V power
- 2.4 GHz Wi-Fi network shared with the laptop

If using a USB-to-TTL adapter, verify its pin labels and voltage requirements. A common flashing connection is:

```text
USB-to-TTL     ESP32-CAM
5V          -> 5V
GND         -> GND
TX          -> U0R
RX          -> U0T
GPIO0       -> GND only while flashing
```

Do not power the camera from an adapter unless it can supply enough current. Connect all grounds together.

## Arduino IDE setup

1. Install Arduino IDE.
2. Open **File > Preferences**.
3. Add this stable Boards Manager URL:

   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`

4. Open **Tools > Board > Boards Manager**, search for `esp32` by Espressif Systems, and install it.
5. Restart Arduino IDE.

## Load and configure the camera example

1. Open **File > Examples > ESP32 > Camera > CameraWebServer**.
2. In `board_config.h`, comment out the default camera model and enable only:

   ```cpp
   #define CAMERA_MODEL_AI_THINKER
   ```

3. In `CameraWebServer.ino`, replace the placeholder Wi-Fi name and password with your 2.4 GHz network credentials.
4. Select **Tools > Board > ESP32 Arduino > AI Thinker ESP32-CAM** when available.
5. Select the correct COM port, an upload speed of 115200, and a partition scheme with at least 3 MB application space.

## Upload and boot

With a USB-to-TTL adapter:

1. Connect GPIO0 to GND.
2. Reset the ESP32-CAM.
3. Upload the sketch.
4. Disconnect GPIO0 from GND after upload succeeds.
5. Reset the board again.

Open Serial Monitor at 115200 baud. After Wi-Fi connects, copy the displayed camera address, for example `http://192.168.1.105`.

## Browser test

1. Open the displayed address on the laptop.
2. Start with **SVGA (800 x 600)** and moderate JPEG quality.
3. Click **Get Still**.
4. Confirm that a package label is reasonably sharp and readable.
5. Stop continuous streaming before running the laptop reliability test.

The official example exposes its still image at `/capture`; the laptop scripts use that endpoint automatically.

## Safety note

Power the board using its 5 V input and a suitable supply. Do not feed 5 V into a 3.3 V pin. Recheck the exact labels on your programmer and ESP32-CAM before applying power.

