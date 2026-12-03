# Hardware Design — Smart Bin Node

## Block Diagram
```
Solar 6V 5W -> TP4056 Charger -> 2x18650 3.7V -> MT3608 Boost 5V -> ESP32 3.3V
                                                    |
                                +-------------------+-------------------+
                                |                   |                   |
                           JSN-SR04T          HX711+LoadCell        NEO-6M GPS
                          (Fill %)            (Weight kg)           (Lat/Lon)
                                |                   |                   |
                             DHT22              MQ135(opt)           SIM800L
                            (Temp/Hum)          (Odor)              (4G)
```

## Enclosure Design
- IP65 ABS box 150x110x70mm screwed under bin lid
- Ultrasonic probe extends via 16mm hole sealed with silicone
- Solar panel 180x180mm on top of lid, anti-theft screws
- Weight platform: Load cell under inner false-bottom for retrofitting

## Power Budget (Per Day)
- ESP32 active 45 sec per wake (measure + Tx): 80mA * 0.75min *96 = 96mAh
- Deep sleep remainder: 0.015mA *23h = 0.35mAh
- Sensors avg 10mA *96 wake = 12mAh
- Total ~110mAh/day
- Battery 5200mAh (2x2600) gives 47 days no sun; Solar generates ~800mAh/day in Hyderabad => infinite

## Sensor Accuracy
- JSN-SR04T ±1cm up to 2.5m → fill ±1.2%
- Load cell ±50g → cross-validate: if fill jumps 20% but weight +0.1kg => false reading (plastic bag flapping)
- GPS ±2.5m (used once/day then cached to save power)

## Cost Optimization for Mass Deployment
- Replace GPS with pre-configured lat/lon for fixed bins (save ₹900)
- LoRa version: ESP32 -> SX1278 LoRa @ 433MHz -> 1 Gateway per 2km radius -> no SIM cost (save ₹800/bin/month)

See assets/circuit_diagram.png for wiring.
