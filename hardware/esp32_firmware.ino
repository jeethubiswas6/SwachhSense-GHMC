/*
  Smart Waste Bin - ESP32 Firmware
  Sensors: JSN-SR04T Ultrasonic (Trig 5, Echo 18), DHT22 (4), HX711 (Load Cell DT 19, SCK 23), GPS NEO6M (RX 16, TX 17)
  Connectivity: WiFi + MQTT (fallback HTTP) + SIM800L (optional)
  Power: Deep Sleep 15 min, Solar charged

  Wiring:
  JSN-SR04T VCC->5V, GND->GND, Trig->GPIO5, Echo->GPIO18 (via voltage divider 1k/2k to 3.3V)
  DHT22 VCC->3.3V, Data->GPIO4, GND->GND
  HX711 VCC->5V, DT->GPIO19, SCK->GPIO23
  NEO-6M VCC->3.3V, TX->GPIO16, RX->GPIO17
  Battery voltage divider (100k/100k) -> GPIO34 (ADC)
  Buzzer -> GPIO13
*/

#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>
#include <DHT.h>
#include <TinyGPS++.h>
#include <HX711.h>
#include <HTTPClient.h>

// ===== CONFIG - CHANGE FOR YOUR DEPLOYMENT =====
const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASS = "YOUR_WIFI_PASS";
const char* MQTT_BROKER = "broker.hivemq.com"; // for demo, use your EC2 IP or test.mosquitto.org
const int   MQTT_PORT = 1883;
const char* DEVICE_ID = "BIN_HYD_001"; // unique per bin, also used as topic bins/BIN_HYD_001/data
const char* DEVICE_TOKEN = "bin_secret_001"; // auth token

// Bin calibration - MEASURE YOUR BIN!
const float BIN_HEIGHT_CM = 90.0;     // distance from sensor to bin bottom (empty bin)
const float BIN_OFFSET_CM = 12.0;     // distance from sensor to trash when bin empty (lid to bottom margin) - tune so empty = 0%
const float BIN_FULL_THRESHOLD = 85.0;
const float BIN_CRITICAL = 90.0;

// Pins
#define TRIG_PIN 5
#define ECHO_PIN 18
#define DHT_PIN 4
#define DHT_TYPE DHT22
#define BAT_PIN 34
#define BUZZER_PIN 13
#define HX_DT 19
#define HX_SCK 23
#define GPS_RX 16
#define GPS_TX 17

// Deep sleep
#define SLEEP_SECONDS 900 // 15 min, use 60 for demo fast update

DHT dht(DHT_PIN, DHT_TYPE);
HX711 scale;
TinyGPSPlus gps;
HardwareSerial gpsSerial(2);
WiFiClient espClient;
PubSubClient mqttClient(espClient);

float readDistanceCM() {
  // Median of 5 readings for stability
  float readings[5];
  for (int i=0;i<5;i++) {
    digitalWrite(TRIG_PIN, LOW); delayMicroseconds(3);
    digitalWrite(TRIG_PIN, HIGH); delayMicroseconds(10);
    digitalWrite(TRIG_PIN, LOW);
    long duration = pulseIn(ECHO_PIN, HIGH, 30000); // 30ms timeout ~5m
    if (duration==0) readings[i]= BIN_HEIGHT_CM;
    else readings[i] = duration * 0.0343 / 2.0;
    delay(60);
  }
  // sort
  for (int i=0;i<5;i++) for(int j=i+1;j<5;j++) if(readings[j]<readings[i]) { float t=readings[i]; readings[i]=readings[j]; readings[j]=t; }
  return readings[2]; // median
}

float calcFillPercent(float distanceCM) {
  // Clamp
  if (distanceCM > BIN_HEIGHT_CM) distanceCM = BIN_HEIGHT_CM;
  if (distanceCM < BIN_OFFSET_CM) distanceCM = BIN_OFFSET_CM;
  float usableHeight = BIN_HEIGHT_CM - BIN_OFFSET_CM;
  float filledHeight = BIN_HEIGHT_CM - distanceCM;
  float pct = (filledHeight / usableHeight) * 100.0;
  if (pct<0) pct=0; if(pct>100) pct=100;
  return pct;
}

float readBatteryVoltage() {
  int raw = analogRead(BAT_PIN);
  float vADC = raw * 3.3 / 4095.0;
  float vBatt = vADC * 2.0 * 1.08; // voltage divider 1:1 + calibration factor
  return vBatt;
}

bool connectWiFi(int timeoutSec=12) {
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  WiFi.setAutoReconnect(true);
  int t=0;
  while (WiFi.status()!=WL_CONNECTED && t<timeoutSec*2) { delay(500); t++; Serial.print("."); }
  return WiFi.status()==WL_CONNECTED;
}

bool connectMQTT() {
  mqttClient.setServer(MQTT_BROKER, MQTT_PORT);
  String clientId = String("bin-")+DEVICE_ID+"-"+String(random(0xffff),HEX);
  int attempts=0;
  while(!mqttClient.connected() && attempts<3) {
    Serial.print("MQTT connect...");
    if (mqttClient.connect(clientId.c_str())) {
      Serial.println("connected");
      return true;
    }
    Serial.print(" failed rc="); Serial.println(mqttClient.state());
    delay(1500); attempts++;
  }
  return false;
}

void publishData(float fillPct, float dist, float weightKg, float temp, float hum, float batt) {
  // Read GPS - cached, update once per day
  float lat=17.3850, lon=78.4867; // default Hyderabad, will update if GPS fix
  bool hasFix = false;
  unsigned long gpsStart = millis();
  while(millis()-gpsStart < 3000) {
    while(gpsSerial.available()) gps.encode(gpsSerial.read());
    if (gps.location.isValid() && gps.location.age()<5000) { lat=gps.location.lat(); lon=gps.location.lng(); hasFix=true; break; }
  }

  StaticJsonDocument<512> doc;
  doc["bin_id"]=DEVICE_ID;
  doc["fill_pct"]= round(fillPct*10)/10.0;
  doc["distance_cm"]= round(dist*10)/10.0;
  doc["weight_kg"]= round(weightKg*10)/10.0;
  doc["temp_c"]= temp;
  doc["humidity"]= hum;
  doc["battery_v"]= round(batt*100)/100.0;
  doc["lat"]= lat;
  doc["lon"]= lon;
  doc["has_gps_fix"]= hasFix;
  doc["rssi"]= WiFi.RSSI();
  doc["ts"]= millis(); // backend will use server time
  doc["token"]= DEVICE_TOKEN;

  char buffer[600];
  serializeJson(doc, buffer);
  String topic = String("bins/")+DEVICE_ID+"/data";

  if (mqttClient.connected()) {
    mqttClient.publish(topic.c_str(), buffer);
    Serial.println("MQTT published: "+String(buffer));
  } else {
    // Fallback HTTP POST to backend
    HTTPClient http;
    String url = "http://YOUR_BACKEND_IP:5000/api/ingest"; // change to your server
    http.begin(url);
    http.addHeader("Content-Type","application/json");
    int code = http.POST(buffer);
    Serial.print("HTTP POST "); Serial.print(url); Serial.print(" => "); Serial.println(code);
    http.end();
  }

  // Immediate alert if critical
  if (fillPct >= BIN_CRITICAL) {
    String alertTopic = String("bins/")+DEVICE_ID+"/alert";
    StaticJsonDocument<256> a;
    a["bin_id"]=DEVICE_ID; a["type"]="CRITICAL_FILL"; a["fill_pct"]=fillPct; a["msg"]="Bin critical >90% needs immediate collection";
    char abuf[300]; serializeJson(a, abuf);
    if(mqttClient.connected()) mqttClient.publish(alertTopic.c_str(), abuf);
    // Buzzer 3 beeps
    for(int i=0;i<3;i++){ digitalWrite(BUZZER_PIN,HIGH); delay(200); digitalWrite(BUZZER_PIN,LOW); delay(200); }
  }
}

void goToDeepSleep() {
  Serial.println("Entering deep sleep for "+String(SLEEP_SECONDS)+"s");
  Serial.flush();
  esp_sleep_enable_timer_wakeup(SLEEP_SECONDS * 1000000ULL);
  esp_deep_sleep_start();
}

void setup() {
  Serial.begin(115200);
  gpsSerial.begin(9600, SERIAL_8N1, GPS_RX, GPS_TX);
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(BAT_PIN, INPUT);
  dht.begin();
  scale.begin(HX_DT, HX_SCK);
  scale.set_scale(2280.f); // calibrate with known weight
  scale.tare();

  Serial.println("\n=== Smart Bin Booting: "+String(DEVICE_ID)+" ===");

  // Quick sensor warmup
  delay(800);

  float dist = readDistanceCM();
  float fill = calcFillPercent(dist);
  float weight = scale.get_units(5);
  if (weight <0) weight=0;
  if (weight >50) weight=50; // clamp faulty
  float temp = dht.readTemperature();
  float hum = dht.readHumidity();
  if (isnan(temp)) temp=0;
  if (isnan(hum)) hum=0;
  float batt = readBatteryVoltage();

  Serial.printf("Dist: %.1f cm | Fill: %.1f %% | Weight: %.1f kg | Batt: %.2f V | Temp: %.1f C\n", dist, fill, weight, batt, temp);

  bool wifiOK = connectWiFi();
  if (wifiOK) {
    Serial.print("WiFi connected IP "); Serial.println(WiFi.localIP());
    connectMQTT();
    publishData(fill, dist, weight, temp, hum, batt);
    delay(800);
  } else {
    Serial.println("WiFi failed - will retry after sleep");
  }

  // For hackathon demo, comment next line to keep powered and serial-monitor visible
  // goToDeepSleep();

  // DEMO MODE: loop with 15 sec updates instead of sleep (uncomment for stage demo)
  // keep USB powered
}

void loop() {
  // DEMO MODE LOOP - runs every 15 sec when not sleeping
  delay(15000);
  float dist = readDistanceCM();
  float fill = calcFillPercent(dist);
  float weight = scale.get_units(5); if(weight<0) weight=0;
  float temp = dht.readTemperature(); if(isnan(temp)) temp=32;
  float hum = dht.readHumidity(); if(isnan(hum)) hum=60;
  float batt = readBatteryVoltage();

  Serial.printf("[LOOP] Fill %.1f%% Dist %.1fcm\n", fill, dist);

  if (WiFi.status()!=WL_CONNECTED) connectWiFi(6);
  if (!mqttClient.connected()) connectMQTT();
  mqttClient.loop();
  publishData(fill, dist, weight, temp, hum, batt);
}
