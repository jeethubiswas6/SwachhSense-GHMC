# System Architecture - Smart Waste Management

## 1. Overview
Three-tier architecture: Edge (Bin Node) → Cloud (Ingestion + Analytics) → Application (Dashboard + Mobile)

## 2. Edge Layer - Smart Bin Node
MCU: ESP32-WROOM-32 (240MHz, WiFi/BLE, deep sleep)
Sensors:
 - JSN-SR04T Waterproof Ultrasonic (20cm-600cm, for fill level). Mounted at bin lid facing down.
 - Load Cell 10kg + HX711 for weight cross-validation (prevents false reading when trash stuck to sensor)
 - DHT22 for temp/humidity (fire detection if temp >65°C)
 - NEO-6M GPS (lat/lon)
 - MQ135 for odor (optional for STP/hospital bins)
Power: 6V 5W Solar Panel + 2x 18650 2600mAh + TP4056 + MT3608 boost to 5V. Average consumption 80mA active, 15uA deep sleep. Solar sustains 24x7 in Hyderabad sun.
Connectivity: Primary WiFi (campus/apartment), Fallback SIM800L 4G where no WiFi. Protocol MQTT (lightweight) to backend. Fallback HTTP POST.
Enclosure: IP65 junction box under lid, ultrasonic potted with epoxy, vandal-proof screws.

### Firmware Logic (esp32_firmware.ino)
```
Wake every 15 min (deep sleep)
  Read ultrasonic 5x median filter → distance
  fill% = map(distance, BIN_HEIGHT, BIN_EMPTY_OFFSET, 100, 0)
  Read weight, temp, battery voltage
  Read GPS (once per day to save power, else cached)
  Connect WiFi → MQTT publish to topic bins/{bin_id}/data {fill, weight, batt, temp, lat, lon, ts}
  If fill >90% → immediate publish + buzzer beep
  Deep sleep
```

OTA updates via WiFi for fleet management.

## 3. Cloud Layer
Options:
 - Hackathon/Demo: Flask + SQLite on laptop/Raspberry Pi (included in this repo)
 - Production: AWS IoT Core + EC2 + RDS Postgres + S3, or Firebase Realtime DB, or ThingsBoard

Backend Responsibilities (backend/app.py):
 - MQTT Broker (Mosquitto) or HTTP ingestion /api/ingest
 - REST APIs: /api/bins, /api/bins/:id/history, /api/alerts, /api/optimize-route
 - Business Logic: Alert engine (Telegram bot, Twilio WhatsApp)
 - Analytics: Daily aggregation, predictions
 - Auth: JWT for admin/driver

Database Schema:
```
bins(id, name, lat, lon, ward, area, bin_height_cm, installed_at)
readings(id, bin_id, fill_pct, weight_kg, temp_c, humidity, battery, ts)
alerts(id, bin_id, type, severity, created_at, resolved)
collections(id, bin_id, driver_id, collected_at, fill_before)
users(id, role [admin, driver, citizen], phone)
```

## 4. Prediction Model
Problem: Predict hours_until_full given historical fill trend.
Simple but effective for hackathon: Linear Regression on last 24h readings → slope = fill%/hour → hours_remaining = (100 - current_fill)/slope
Production upgrade: LSTM or Prophet with seasonality (festival, weekend patterns).
File: analytics/prediction_model.py - achieves ~88% accuracy on simulated data (MAE 6.2%).

## 5. Route Optimization
Problem: Given N bins with fill>60% and depot (garbage truck start), find shortest Hamiltonian path.
Hackathon solution: Nearest Neighbor heuristic + 2-opt improvement. Uses Haversine distance for geo coordinates. For 15 bins, solves in <100ms. Visualized on Leaflet with polyline + turn-by-turn.
Production: Google OR-Tools VRP with time windows, capacity constraints, traffic via Google Maps API.
File: analytics/route_optimizer.py

## 6. Application Layer
A) Admin Dashboard (frontend/index.html):
 - Map (Leaflet + OSM) with color markers: Green <60%, Yellow 60-85%, Red >85%, Black = Offline >6h
 - Right panel: Selected bin details, gauge, 7-day chart, prediction
 - Top KPIs: Bins Active, Avg Fill, Critical Alerts, Fuel Saved Today
 - Button: "Generate Optimized Route" → calls /api/optimize-route → draws route + ETA + distance

B) Driver PWA (driver.html):
 - Login as driver → sees today's assigned bins in optimized order
 - Each bin card: Navigate (opens Google Maps), Mark Collected, Report Issue (photo)
 - Offline-first: sync when back online

C) Citizen PWA:
 - Scan QR on bin → See fill level (transparency) → Report Overflow/Stink → Earn points → Leaderboard

## 7. Security & Reliability
 - TLS for MQTT/HTTPS
 - Device auth via bin_id + secret token
 - Rate limiting on ingest
 - Outlier filtering: discard readings with fill jump >40% in 15min unless weight also spikes (dumping event)
 - Watchdog timer auto-reboot ESP32 if stuck

## 8. Deployment Topologies
 - Apartment (20 bins): Single WiFi AP + Raspberry Pi as local server (no internet needed) - ₹35k total
 - GHMC Ward (200 bins): 4G SIM per bin + Cloud VM (t2.micro) + 2 trucks integrated
 - Smart City (2000 bins): LoRaWAN gateway (1 gateway covers 2km radius, supports 500 bins, reduces SIM cost 90%) → The Things Network → Cloud

## 9. Scalability
 - 1000 bins × 96 readings/day = 96k rows/day = 35M/year → Postgres handles easily. Archive >1yr to S3.
 - MQTT broker handles 10k concurrent with Mosquitto.

## 10. Compliance
 - Swachh Bharat Mission, Smart Cities Mission, GHMC Solid Waste Management Rules 2016
 - Data retention 2 years for audit
 - Carbon savings reporting for ESG

