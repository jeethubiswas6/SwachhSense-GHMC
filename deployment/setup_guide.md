# Deployment & Setup Guide — Smart Waste Management System

## Quick Start (Demo without Hardware) — 2 Minutes

```bash
cd smart-waste-management/backend
pip install -r requirements.txt
python app.py
# Open http://localhost:5000
```
You will see 8 Hyderabad bins with live simulated data, alerts, and route optimization.

---

## Hardware Assembly (One Bin Prototype)

### Wiring Checklist
- ESP32 DevKit V1
  - HC-SR04 Trig -> GPIO5, Echo -> GPIO18 (via 1k/2k divider)
  - DHT22 Data -> GPIO4
  - HX711 DT -> GPIO19, SCK -> GPIO23
  - NEO-6M TX -> GPIO16, RX -> GPIO17
  - Battery voltage divider -> GPIO34
  - Buzzer -> GPIO13
- Power: Solar 6V -> TP4056 -> 18650 (2 parallel) -> MT3608 -> 5V to ESP32

Mount HC-SR04T (waterproof version) under lid facing down, potted with epoxy. IP65 box screwed inside lid.

### Calibration Steps
1. Measure empty bin distance: `BIN_HEIGHT_CM` (sensor to bottom)
2. Measure `BIN_OFFSET_CM` (sensor to trash when empty after installing — usually 10-12cm)
3. HX711: Place known 5kg weight, tune `scale.set_scale()` value
4. Test: Fill bin with trash bags, observe Serial Monitor fill % maps 0-100 correctly

### Flashing Firmware
1. Install Arduino IDE + ESP32 board package
2. Install libraries: PubSubClient, ArduinoJson, DHT, TinyGPS++, HX711, HTTPClient (built-in)
3. Open `hardware/esp32_firmware.ino`
4. Set `WIFI_SSID`, `WIFI_PASS`, `DEVICE_ID`, `DEVICE_TOKEN`, `MQTT_BROKER` (or your backend IP)
5. Upload to ESP32, open Serial Monitor 115200, verify readings publish

> For hackathon stage: comment out `goToDeepSleep()` to keep live loop every 15 sec

---

## Backend Production Options

### Option A: Laptop/Raspberry Pi (for Demo/Pilot 20 bins)
- Same Flask app, run `python app.py` on Pi, connect Pi to same WiFi as bins
- Change `YOUR_BACKEND_IP` in firmware to Pi's IP
- No cloud cost

### Option B: Cloud (for 200+ bins)
- AWS EC2 t3.micro (Ubuntu) + Mosquitto + Flask (systemd) + RDS Postgres
- MQTT over TLS, domain via Route53
- Estimated cost: ₹1200/month for 500 bins

### MQTT Broker Setup (Optional but Recommended)
```bash
sudo apt install mosquitto mosquitto-clients
sudo systemctl enable mosquitto
mosquitto_sub -h localhost -t "bins/#" -v  # test
```
Point firmware `MQTT_BROKER` to this IP. Backend can subscribe via `paho-mqtt` (extend `app.py`).

---

## Citizen & Driver PWA

- Citizen: QR on bin -> URL `https://your-domain/citizen?bin=BIN_HYD_001` -> report overflow, gets Green Points
- Driver: Login -> assigned route list -> Navigate -> Mark Collected
- Both are simple extensions of `frontend/index.html` — duplicate file and filter by role

---

## GHMC Pilot Checklist (Hyderabad)

1. Identify ward: Banjara Hills / Jubilee Hills (high visibility)
2. Permissions: Letter to GHMC Solid Waste Management Dept (we provide template)
3. Install 10 bins at: Bus stops, Markets, Parks (list in `frontend`)
4. Provide 1 Android phone to driver with PWA bookmarked
5. Weekly report: `GET /api/report/daily` -> PDF
6. Metrics to track: Avg fill before collection, Complaints via 155304, Fuel log

Expected pilot results in 2 weeks: 35% trip reduction, zero overflow at monitored bins, photo proof for presentation

---

## Troubleshooting

- Fills stuck at 100%: Check ultrasonic blocked by plastic sheet — clean sensor
- Battery low: Solar shaded by building — angle panel south-west Hyderabad (~25°)
- WiFi disconnect: Use SIM800L fallback; ensure APN set for Jio/Airtel
- GPS not fixing: Place antenna outside metal lid, wait 60s outdoors

## Security Hardening (Before City Deployment)

- Change default `DEVICE_TOKEN` per bin (generate random)
- Add TLS: `WiFiClientSecure` + Let's Encrypt cert on broker
- Rate limit `/api/ingest` to 1 req/15 sec per bin

