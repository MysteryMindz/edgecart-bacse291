# EdgeCart

Before adding product recognition to a cart, can an ESP32-CAM reliably deliver usable images to a laptop over Wi-Fi?

[Capture milestone](#milestone-1-esp32-cam-to-laptop-capture) · [Firmware](firmware/README.md) · [Troubleshooting](#troubleshooting)

> **Project status:** Milestone 1 capture tooling; product recognition, IR direction sensors, transaction integration and physical cart are planned, not completed here.

**Run the 20-image check**  
Record how many JPEGs arrive, how long each transfer takes and whether the files open. Keep capture failures separate from transfer delays so you can tell which part needs attention.

![Illustrative EdgeCart workflow: Capture: ESP32-CAM JPEG → Transfer: Local Wi-Fi → Measure: Success & latency → Validate: 20-image test](docs/portfolio-flow.svg)

<sub>Animated workflow illustration; not a recording or performance result.</sub>

The planned cart uses the ESP32-CAM for capture and a laptop for recognition, billing and the customer web app. Only image capture and transfer are in scope for this milestone.

The ESP32-CAM is the camera and Wi-Fi node. A laptop performs product recognition, transaction logic, database work, billing, and serves the customer web app. The first milestone only proves that the camera can deliver reliable JPEG still images to the laptop.

## Frozen project scope

- Manually pushed cart
- ESP32-CAM with OV2640 camera (AI-Thinker style assumed)
- Two IR sensors for direction: A then B = ADD; B then A = REMOVE
- Event-triggered still-image bursts
- Laptop for all AI and application processing
- Smartphone web interface
- Buzzer feedback
- No autonomous movement, load cell, recommendation AI, Raspberry Pi, Jetson, or onboard AI computer

## Milestone 1: ESP32-CAM to laptop capture

Complete these steps in order.

### 1. Prepare the ESP32-CAM

Follow [firmware/README.md](firmware/README.md). Stop only when the CameraWebServer page and its **Get Still** button work from the laptop.

### 2. Prepare Python on Windows

Use Python 3.11 or 3.12. From this `edgecart` directory:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, use the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 3. Capture one image

Replace the example address with the address shown in Arduino Serial Monitor:

```powershell
python laptop\capture_once.py --url http://192.168.1.105 --show
```

The JPEG is saved under `data/captures/`. Close the preview window by pressing any key.

### 4. Run the reliability test

```powershell
python laptop\reliability_test.py --url http://192.168.1.105
```

The default test requests 20 images, one second apart. It saves:

- every valid JPEG;
- `captures.csv`, containing the result and latency of every attempt;
- `summary.json`, containing the success rate and latency summary.

Milestone 1 passes when all 20 captures succeed and the images are useful: the package is reasonably sharp, readable, and large enough in the frame.

## Useful options

```powershell
python laptop\capture_once.py --help
python laptop\reliability_test.py --help
```

For a quick three-image check:

```powershell
python laptop\reliability_test.py --url http://192.168.1.105 --count 3 --interval 0.5
```

## Troubleshooting

- **Connection timed out:** confirm that the laptop and ESP32-CAM are on the same network and that the address still matches Serial Monitor.
- **Browser works but Python does not:** use the base address such as `http://192.168.1.105`, without `/capture`; the script adds the endpoint.
- **Brownout/reset messages:** use a short, good-quality USB cable and a stable 5 V supply. The camera can draw more current during capture and Wi-Fi transmission.
- **Blurry images:** add steady lighting, fix the camera and product path, and keep the product near the center. Some OV2640 modules allow careful manual focus by rotating the lens barrel after loosening its adhesive.
- **Partial or unstable images:** begin with SVGA (800 x 600) rather than maximum resolution and avoid running the continuous stream during the reliability test.

## Planned modules after Milestone 1

```text
ESP32-CAM + IR sensors
        |
        v
event API and JPEG burst receiver
        |
        v
multi-frame product classifier and confidence voting
        |
        v
transaction service + product database
        |
        v
customer web app and buzzer acknowledgement
```

Do not begin model training until the 20-capture test passes. The next milestone will collect a small, structured dataset for 3-5 visually distinct products.

