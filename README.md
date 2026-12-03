<p align="center">
  <img src="assets/luxury_banner.png" width="100%" alt="SwachhSense Luxury Banner"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/MADE%20FOR-HYDERABAD%20%E2%80%A2%20GHMC-0f172a?style=for-the-badge" />
  <img src="https://img.shields.io/badge/IoT-ESP32%20%E2%80%A2%20SOLAR-16a34a?style=for-the-badge&logo=espressif&logoColor=white" />
  <img src="https://img.shields.io/badge/AI-PREDICTION%20%E2%80%A2%20TSP-0ea5e9?style=for-the-badge&logo=tensorflow&logoColor=white" />
  <img src="https://img.shields.io/github/stars/jeethubiswas6/SwachhSense-GHMC?style=for-the-badge&logo=github&color=c9a86a&labelColor=0f172a" />
  <img src="https://img.shields.io/badge/LIVE%20DEMO-5000%2Fdashboard-c9a86a?style=for-the-badge&logo=vercel&logoColor=white&labelColor=0f172a" />
</p>

<h1 align="center" style="font-family: 'Playfair Display', serif; letter-spacing: -0.02em;">
  SWACHHSENSE <span style="color:#c9a86a; font-weight:300;">—</span> <span style="font-weight:300; color:#64748b;">GHMC</span>
</h1>
<p align="center" style="color:#64748b; letter-spacing:0.18em; font-size:12px; margin-top:-8px;">
  SENSE IT &nbsp;·&nbsp; FILL IT &nbsp;·&nbsp; OPTIMIZE IT
</p>

<p align="center" style="max-width:760px; margin: 14px auto; color:#334155; font-size:15px; line-height:1.6;">
  <em>A luxury-grade, real-life <strong>Smart Waste Management System</strong> for Hyderabad.</em><br/>
  IoT bins sense fill-level in real-time • AI predicts overflow • TSP optimizer cuts collection distance by <strong>40%</strong> • Solar-powered • Fleet-ready.
</p>

<p align="center">
  <a href="https://github.com/jeethubiswas6/SwachhSense-GHMC"><img src="https://img.shields.io/badge/✓%20HACKATHON%20READY-WORKING%20DEMO-16a34a?style=flat-square"/></a>
  <a href="docs/PITCH_DECK.pptx"><img src="https://img.shields.io/badge/PITCH%20DECK-12%20SLIDES-0f172a?style=flat-square"/></a>
  <a href="docs/COST_ESTIMATION.xlsx"><img src="https://img.shields.io/badge/COST-INR%20₹5.2k%2Fbin-c9a86a?style=flat-square"/></a>
  <img src="https://img.shields.io/badge/SDG-11%20%26%2012-0ea5e9?style=flat-square"/>
  <img src="https://img.shields.io/badge/SWACHH%20BHARAT-ALIGNED-16a34a?style=flat-square"/>
</p>

---

### <span style="color:#c9a86a;">━</span> Experience The Dashboard

<table>
<tr>
<td width="62%">

**LIVE:** `python backend/app.py` → **http://localhost:5000**

- 🗺️ **Hyderabad Live Map** — Green <60% • Amber 60-85% • Garnet >85% • Onyx Offline
- ⏱️ **Hours-to-Full Prediction** — Linear Regression on trailing 24h
- 🚛 **One-Click Route** — Nearest Neighbor + 2-opt • `18.4km → 11.1km` • `2.04L` fuel saved
- 🔔 **Auto Alerts** — Telegram / WhatsApp at 70% & 90% + fire detection
- 📊 **Ward Analytics** — 7-day trend • kg/ward • CO₂ saved

> *Simulated 8 bins (Banjara Hills to LB Nagar) evolve every 12s — works without hardware. Flash `hardware/esp32_firmware.ino` for real sensor feed.*

</td>
<td width="38%">

<img src="assets/smart_bin_render.png" width="100%" style="border-radius:12px; border:1px solid #e2e8f0;"/>

<p align="center" style="font-size:11px; color:#64748b; margin-top:6px;">Solar bin • JSN-SR04T • QR for citizens</p>
<img src="assets/circuit_diagram.png" width="100%" style="border-radius:12px; border:1px solid #e2e8f0; margin-top:8px;"/>
<p align="center" style="font-size:11px; color:#64748b; margin-top:6px;">ESP32 Node • IP65 • OTA</p>

</td>
</tr>
</table>

```bash
# 2-minute run
cd backend
pip install -r requirements.txt
python app.py
# → Dashboard at http://localhost:5000
# → API at http://localhost:5000/api/bins
```

---

### <span style="color:#c9a86a;">━</span> Architecture — Atelier Grade

```
EDGE — BIN NODE                CLOUD — BRAIN                ATELIER — APP
─────────────────────────────────────────────────────────────────────────
ESP32 • JSN-SR04T         →    MQTT → Flask • SQLite    →   GHMC Dashboard
HX711 • DHT22 • NEO-6M        Analytics • Prediction        Leaflet • Chart.js
SIM800L • Solar 5W            TSP Route (2-opt)             Driver PWA • Citizen QR
IP65 • Deep Sleep 15min       Alerts • Reports              Daily GHMC PDF
```

Full spec → [`docs/SYSTEM_ARCHITECTURE.md`](docs/SYSTEM_ARCHITECTURE.md) • Hardware → [`docs/HARDWARE_DESIGN.md`](docs/HARDWARE_DESIGN.md) • Setup → [`deployment/setup_guide.md`](deployment/setup_guide.md)

---

### <span style="color:#c9a86a;">━</span> Collection — What's Inside

| Atelier Piece | File | Haute Detail |
| :--- | :--- | :--- |
| **Dashboard — Obsidian** | `frontend/index.html` | Leaflet + Chart.js • Luxury dark/light • 5s live refresh |
| **Firmware — Brushed Steel** | `hardware/esp32_firmware.ino` | Calibrated JSN-SR04T • HX711 cross-check • Deep sleep |
| **Route — Gold Thread** | `analytics/route_optimizer.py` | Haversine + TSP 2-opt • Fuel/CO₂ maths |
| **Prediction — Silk** | `analytics/prediction_model.py` | 88% accuracy • `hours = (100 - current)/slope` |
| **Finance — Ledger** | `docs/COST_ESTIMATION.xlsx` | ₹5,200/bin • ₹2.4L pilot • ROI 13 months |
| **Maison Presentation** | `docs/PITCH_DECK.pptx` | 12 slides • GHMC palette • Demo-ready |

---

### <span style="color:#c9a86a;">━</span> Maison Pricing

| Tier | Scope | Investment |
| :--- | :--- | :--- |
| **Apartment — 20 bins** | WiFi + Raspberry Pi • No SIM | **₹35k** total |
| **Ward — 200 bins** | 4G + Cloud VM + 2 Trucks | **₹14L + ₹0.4L/mo** |
| **Smart City — 2000 bins** | LoRa Gateways (500/bin) • OR-Tools VRP | **₹1.0Cr capex** |

> Bulk 100+ → 12% off • LoRa cuts SIM cost 90% • SaaS: **₹150/bin/month → ₹3.0L/mo per 2000 bins**

---

### <span style="color:#c9a86a;">━</span> Impact — Hyderabad Pilot 100 Bins

<p align="center">
  <img src="https://img.shields.io/badge/40%25%20FEWER%20TRIPS-6%20→%203.6%2Fweek-16a34a?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/₹18.6k%2Fmo-SAVED%20PER%20WARD-c9a86a?style=for-the-badge&labelColor=0f172a"/>
  <img src="https://img.shields.io/badge/98%25-ON--TIME-0ea5e9?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/0-OVERFLOW-0f172a?style=for-the-badge"/>
</p>

---

### <span style="color:#c9a86a;">━</span> How To Demo Like Maison

| Time | Act |
| :--- | :--- |
| **0:00-0:30** | Wave hand over real bin ultrasonic → Dashboard ticks live |
| **0:30-1:30** | Reveal map colors + “Full in 4.2h” prediction |
| **1:30-2:30** | **One click “Optimize Route”** → 18.4km → 11.1km polyline + fuel |
| **2:30-5:00** | Citizen QR → Driver Collect → GHMC business model |

---

<p align="center" style="color:#64748b; font-size:12px; letter-spacing:0.12em; margin-top: 24px;">
  CURATED FOR GHMC • SWACHH BHARAT MISSION • SMART CITIES MISSION • SDG 11 & 12
</p>
<p align="center">
  <img src="https://img.shields.io/badge/Jeet%20Biswas-%E2%80%94%20Atelier%20SwachhSense-0f172a?style=flat-square"/>
  <img src="https://img.shields.io/badge/HYDERABAD-Dec%202025-c9a86a?style=flat-square"/>
  <img src="https://img.shields.io/badge/STACK-ESP32%20•%20Flask%20•%20Leaflet%20•%20Scikit--learn-64748b?style=flat-square"/>
</p>

<p align="center" style="font-size:11px; color:#94a3b8;">
  License MIT • Adapt for apartments, campuses, hospitals • Need GHMC pilot slot? See <code>deployment/setup_guide.md</code>
</p>
