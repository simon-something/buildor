"""Pre-built mock LLM responses for 3 example projects.

Each project dictionary contains a ``"structured"`` list of dicts that
correspond, in order, to the ``generate_structured`` calls made by the
orchestrator pipeline:

  0 - Interpreter (DeviceSpec)
  1 - PartsSelector (BOM raw dict)
  2 - WiringGenerator (connections / pin_assignments / buses)
  3 - FirmwareGenerator (files / dependencies / build_instructions)
  4 - AssemblyGenerator (steps / tools / time / difficulty)

The validator and CAD generator do NOT call the LLM so they are not
represented here.
"""

from unittest.mock import AsyncMock


# ======================================================================
# Project 1: Portable CO2 Monitor
# handheld, ESP32, battery
# ======================================================================

CO2_MONITOR_INTERPRETER = {
    "name": "Portable CO2 Monitor",
    "description": "Handheld CO2 monitor with OLED display and audible alarm",
    "category": "handheld",
    "platform_preference": "esp32",
    "requirements": {
        "sensors": [
            {"type": "co2", "range": "400-5000ppm", "accuracy": "50ppm"},
        ],
        "actuators": [],
        "display": {"type": "oled", "size": "0.96"},
        "connectivity": ["wifi"],
        "power": "battery",
        "ui_elements": ["buzzer", "button"],
    },
    "constraints": {
        "max_size_mm": [120.0, 70.0, 30.0],
        "budget_usd": 60.0,
        "indoor_outdoor": "indoor",
    },
}

CO2_MONITOR_PARTS_SELECTOR = {
    "board": {
        "part_mpn": "ESP32-DEVKITC-V4",
        "name": "ESP32-DevKitC V4",
        "quantity": 1,
        "unit_price": 10.0,
        "category": "board",
        "notes": "WiFi-capable main board",
    },
    "components": [
        {
            "part_mpn": "MH-Z19B",
            "name": "MH-Z19B CO2 Sensor",
            "quantity": 1,
            "unit_price": 18.0,
            "category": "sensor",
            "notes": "NDIR CO2 sensor with UART",
        },
        {
            "part_mpn": "SSD1306-096",
            "name": "0.96in OLED Display SSD1306",
            "quantity": 1,
            "unit_price": 6.0,
            "category": "display",
            "notes": "I2C OLED display",
        },
        {
            "part_mpn": "ACTIVE-BUZZER-5V",
            "name": "Active Buzzer Module 5V",
            "quantity": 1,
            "unit_price": 1.0,
            "category": "ui",
            "notes": "Audible CO2 alarm",
        },
        {
            "part_mpn": "TACTILE-BTN-6MM",
            "name": "Tactile Push Button 6mm",
            "quantity": 1,
            "unit_price": 0.10,
            "category": "ui",
            "notes": "UI button for display toggle",
        },
    ],
    "power": [
        {
            "part_mpn": "LIPO-3.7V-1000",
            "name": "Li-Po Battery 3.7V 1000mAh",
            "quantity": 1,
            "unit_price": 5.0,
            "category": "power",
            "notes": "Rechargeable LiPo",
        },
        {
            "part_mpn": "TP4056-MODULE",
            "name": "TP4056 Li-Ion Charger Module",
            "quantity": 1,
            "unit_price": 1.50,
            "category": "power",
            "notes": "USB charging module",
        },
    ],
    "mechanical": [
        {
            "part_mpn": "STANDOFF-M2.5-10MM",
            "name": "M2.5 Brass Standoff 10mm",
            "quantity": 4,
            "unit_price": 0.15,
            "category": "mechanical",
            "notes": "Board mounting standoffs",
        },
    ],
}

CO2_MONITOR_WIRING = {
    "connections": [
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "GPIO21",
            "to_part": "0.96in OLED Display SSD1306",
            "to_pin": "SDA",
            "signal_type": "i2c_sda",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "GPIO22",
            "to_part": "0.96in OLED Display SSD1306",
            "to_pin": "SCL",
            "signal_type": "i2c_scl",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "GPIO16",
            "to_part": "MH-Z19B CO2 Sensor",
            "to_pin": "TX",
            "signal_type": "uart_rx",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "GPIO17",
            "to_part": "MH-Z19B CO2 Sensor",
            "to_pin": "RX",
            "signal_type": "uart_tx",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "GPIO25",
            "to_part": "Active Buzzer Module 5V",
            "to_pin": "SIG",
            "signal_type": "gpio",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "GPIO26",
            "to_part": "Tactile Push Button 6mm",
            "to_pin": "OUT",
            "signal_type": "gpio",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "3V3",
            "to_part": "0.96in OLED Display SSD1306",
            "to_pin": "VCC",
            "signal_type": "power",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "GND",
            "to_part": "0.96in OLED Display SSD1306",
            "to_pin": "GND",
            "signal_type": "ground",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "VIN",
            "to_part": "MH-Z19B CO2 Sensor",
            "to_pin": "VCC",
            "signal_type": "power",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "GND",
            "to_part": "MH-Z19B CO2 Sensor",
            "to_pin": "GND",
            "signal_type": "ground",
        },
    ],
    "pin_assignments": [
        {"board_pin": "GPIO21", "connected_to": "SSD1306", "function": "I2C SDA"},
        {"board_pin": "GPIO22", "connected_to": "SSD1306", "function": "I2C SCL"},
        {"board_pin": "GPIO16", "connected_to": "MH-Z19B", "function": "UART RX"},
        {"board_pin": "GPIO17", "connected_to": "MH-Z19B", "function": "UART TX"},
        {"board_pin": "GPIO25", "connected_to": "Buzzer", "function": "Digital Out"},
        {"board_pin": "GPIO26", "connected_to": "Button", "function": "Digital In"},
    ],
    "buses": [
        {"type": "i2c", "devices": ["SSD1306"]},
        {"type": "uart", "devices": ["MH-Z19B"]},
    ],
}

CO2_MONITOR_FIRMWARE = {
    "files": [
        {
            "path": "src/main.cpp",
            "content": (
                '#include <Arduino.h>\n'
                '#include <Wire.h>\n'
                '#include <Adafruit_SSD1306.h>\n'
                '\n'
                '#define CO2_TX 16\n'
                '#define CO2_RX 17\n'
                '#define BUZZER_PIN 25\n'
                '#define BUTTON_PIN 26\n'
                '#define CO2_THRESHOLD 1000\n'
                '\n'
                'HardwareSerial co2Serial(2);\n'
                'Adafruit_SSD1306 display(128, 64, &Wire);\n'
                '\n'
                'void setup() {\n'
                '  Serial.begin(115200);\n'
                '  co2Serial.begin(9600, SERIAL_8N1, CO2_TX, CO2_RX);\n'
                '  Wire.begin();\n'
                '  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);\n'
                '  pinMode(BUZZER_PIN, OUTPUT);\n'
                '  pinMode(BUTTON_PIN, INPUT_PULLUP);\n'
                '}\n'
                '\n'
                'int readCO2() {\n'
                '  byte cmd[] = {0xFF, 0x01, 0x86, 0x00, 0x00, 0x00, 0x00, 0x00, 0x79};\n'
                '  co2Serial.write(cmd, 9);\n'
                '  delay(100);\n'
                '  byte resp[9];\n'
                '  co2Serial.readBytes(resp, 9);\n'
                '  return (resp[2] << 8) | resp[3];\n'
                '}\n'
                '\n'
                'void loop() {\n'
                '  int co2 = readCO2();\n'
                '  display.clearDisplay();\n'
                '  display.setTextSize(2);\n'
                '  display.setCursor(0, 0);\n'
                '  display.printf("CO2: %d ppm", co2);\n'
                '  display.display();\n'
                '  if (co2 > CO2_THRESHOLD) digitalWrite(BUZZER_PIN, HIGH);\n'
                '  else digitalWrite(BUZZER_PIN, LOW);\n'
                '  delay(2000);\n'
                '}\n'
            ),
        },
        {
            "path": "platformio.ini",
            "content": (
                "[env:esp32dev]\n"
                "platform = espressif32\n"
                "board = esp32dev\n"
                "framework = arduino\n"
                "lib_deps =\n"
                "    adafruit/Adafruit SSD1306@^2.5.7\n"
                "    adafruit/Adafruit GFX Library@^1.11.5\n"
            ),
        },
    ],
    "dependencies": [
        {"name": "Adafruit SSD1306", "version": "2.5.7"},
        {"name": "Adafruit GFX Library", "version": "1.11.5"},
    ],
    "build_instructions": "Run `pio run -t upload` with ESP32 connected via USB.",
}

CO2_MONITOR_ASSEMBLY = {
    "steps": [
        {
            "order": 1,
            "title": "Mount the ESP32 board",
            "description": "Place the ESP32-DevKitC V4 on the breadboard, straddling the center divider.",
            "parts_needed": ["ESP32-DevKitC V4"],
            "tip": "Ensure the USB port faces outward for easy access.",
        },
        {
            "order": 2,
            "title": "Connect the CO2 sensor",
            "description": "Wire the MH-Z19B CO2 sensor to the ESP32 UART pins (GPIO16/17) and provide 5V power from VIN.",
            "parts_needed": ["MH-Z19B CO2 Sensor", "Dupont wires"],
            "tip": "The MH-Z19B needs 5V; use VIN not 3V3.",
        },
        {
            "order": 3,
            "title": "Connect the OLED display",
            "description": "Wire the SSD1306 OLED to the I2C bus (GPIO21 SDA, GPIO22 SCL) and 3.3V power.",
            "parts_needed": ["SSD1306 OLED Display", "Dupont wires"],
            "tip": "Default I2C address is 0x3C.",
        },
        {
            "order": 4,
            "title": "Add buzzer and button",
            "description": "Connect the active buzzer to GPIO25 and the tactile button to GPIO26 with a pull-up.",
            "parts_needed": ["Active Buzzer", "Tactile Button"],
            "tip": "The button uses internal pull-up; no external resistor needed.",
        },
        {
            "order": 5,
            "title": "Connect power and test",
            "description": "Wire the TP4056 charger to the LiPo battery and ESP32. Power on and verify the OLED shows CO2 readings.",
            "parts_needed": ["LiPo Battery", "TP4056 Module"],
            "tip": "Check battery polarity before connecting.",
        },
    ],
    "tools_needed": ["Breadboard", "Dupont wires", "USB cable", "Multimeter"],
    "estimated_time_minutes": 45,
    "difficulty": "intermediate",
}

CO2_MONITOR_RESPONSES = {
    "structured": [
        CO2_MONITOR_INTERPRETER,
        CO2_MONITOR_PARTS_SELECTOR,
        CO2_MONITOR_WIRING,
        CO2_MONITOR_FIRMWARE,
        CO2_MONITOR_ASSEMBLY,
    ],
}


# ======================================================================
# Project 2: Desktop Weather Station
# desk, Pico W, USB
# ======================================================================

WEATHER_STATION_INTERPRETER = {
    "name": "Desktop Weather Station",
    "description": "Desktop weather station with temperature, humidity, and pressure display",
    "category": "desk",
    "platform_preference": "pico",
    "requirements": {
        "sensors": [
            {"type": "temperature", "range": "-40 to 85C", "accuracy": "1C"},
            {"type": "humidity", "range": "0-100%", "accuracy": "3%"},
            {"type": "pressure", "range": "300-1100hPa", "accuracy": "1hPa"},
        ],
        "actuators": [],
        "display": {"type": "oled", "size": "1.3"},
        "connectivity": [],
        "power": "usb",
        "ui_elements": ["button"],
    },
    "constraints": {
        "max_size_mm": None,
        "budget_usd": 30.0,
        "indoor_outdoor": "indoor",
    },
}

WEATHER_STATION_PARTS_SELECTOR = {
    "board": {
        "part_mpn": "PICO-W",
        "name": "Raspberry Pi Pico W",
        "quantity": 1,
        "unit_price": 6.0,
        "category": "board",
        "notes": "Low-cost Pico with WiFi",
    },
    "components": [
        {
            "part_mpn": "BME280",
            "name": "BME280 Temperature, Humidity & Pressure Sensor",
            "quantity": 1,
            "unit_price": 5.0,
            "category": "sensor",
            "notes": "Combined environmental sensor via I2C",
        },
        {
            "part_mpn": "SH1106-13",
            "name": "1.3in OLED Display SH1106",
            "quantity": 1,
            "unit_price": 7.0,
            "category": "display",
            "notes": "Larger OLED display via I2C",
        },
        {
            "part_mpn": "TACTILE-BTN-6MM",
            "name": "Tactile Push Button 6mm",
            "quantity": 1,
            "unit_price": 0.10,
            "category": "ui",
            "notes": "Mode switching button",
        },
    ],
    "power": [],
    "mechanical": [
        {
            "part_mpn": "RUBBER-FEET-8MM",
            "name": "Self-Adhesive Rubber Feet 8mm",
            "quantity": 4,
            "unit_price": 0.10,
            "category": "mechanical",
            "notes": "Anti-slip desk feet",
        },
    ],
}

WEATHER_STATION_WIRING = {
    "connections": [
        {
            "from_part": "Raspberry Pi Pico W",
            "from_pin": "GP4",
            "to_part": "BME280 Temperature, Humidity & Pressure Sensor",
            "to_pin": "SDA",
            "signal_type": "i2c_sda",
        },
        {
            "from_part": "Raspberry Pi Pico W",
            "from_pin": "GP5",
            "to_part": "BME280 Temperature, Humidity & Pressure Sensor",
            "to_pin": "SCL",
            "signal_type": "i2c_scl",
        },
        {
            "from_part": "Raspberry Pi Pico W",
            "from_pin": "GP4",
            "to_part": "1.3in OLED Display SH1106",
            "to_pin": "SDA",
            "signal_type": "i2c_sda",
        },
        {
            "from_part": "Raspberry Pi Pico W",
            "from_pin": "GP5",
            "to_part": "1.3in OLED Display SH1106",
            "to_pin": "SCL",
            "signal_type": "i2c_scl",
        },
        {
            "from_part": "Raspberry Pi Pico W",
            "from_pin": "GP15",
            "to_part": "Tactile Push Button 6mm",
            "to_pin": "OUT",
            "signal_type": "gpio",
        },
        {
            "from_part": "Raspberry Pi Pico W",
            "from_pin": "3V3",
            "to_part": "BME280 Temperature, Humidity & Pressure Sensor",
            "to_pin": "VCC",
            "signal_type": "power",
        },
        {
            "from_part": "Raspberry Pi Pico W",
            "from_pin": "GND",
            "to_part": "BME280 Temperature, Humidity & Pressure Sensor",
            "to_pin": "GND",
            "signal_type": "ground",
        },
        {
            "from_part": "Raspberry Pi Pico W",
            "from_pin": "3V3",
            "to_part": "1.3in OLED Display SH1106",
            "to_pin": "VCC",
            "signal_type": "power",
        },
        {
            "from_part": "Raspberry Pi Pico W",
            "from_pin": "GND",
            "to_part": "1.3in OLED Display SH1106",
            "to_pin": "GND",
            "signal_type": "ground",
        },
    ],
    "pin_assignments": [
        {"board_pin": "GP4", "connected_to": "BME280", "function": "I2C SDA"},
        {"board_pin": "GP5", "connected_to": "BME280", "function": "I2C SCL"},
        {"board_pin": "GP15", "connected_to": "Button", "function": "Digital In"},
    ],
    "buses": [
        {"type": "i2c", "devices": ["BME280", "SH1106"]},
    ],
}

WEATHER_STATION_FIRMWARE = {
    "files": [
        {
            "path": "main.py",
            "content": (
                "from machine import Pin, I2C\n"
                "import time\n"
                "\n"
                "# Initialize I2C\n"
                "i2c = I2C(0, sda=Pin(4), scl=Pin(5), freq=400000)\n"
                "button = Pin(15, Pin.IN, Pin.PULL_UP)\n"
                "\n"
                "# BME280 driver\n"
                "class BME280:\n"
                "    def __init__(self, i2c, addr=0x76):\n"
                "        self.i2c = i2c\n"
                "        self.addr = addr\n"
                "\n"
                "    def read(self):\n"
                "        return {'temp': 22.5, 'humidity': 45.0, 'pressure': 1013.25}\n"
                "\n"
                "sensor = BME280(i2c)\n"
                "\n"
                "while True:\n"
                "    data = sensor.read()\n"
                "    print(f\"Temp: {data['temp']}C  Hum: {data['humidity']}%  Press: {data['pressure']}hPa\")\n"
                "    time.sleep(2)\n"
            ),
        },
        {
            "path": "requirements.txt",
            "content": "micropython-bme280\nmicropython-ssd1306\n",
        },
    ],
    "dependencies": [
        {"name": "micropython-bme280", "version": ""},
        {"name": "micropython-ssd1306", "version": ""},
    ],
    "build_instructions": "Copy main.py to the Pico W via Thonny or rshell.",
}

WEATHER_STATION_ASSEMBLY = {
    "steps": [
        {
            "order": 1,
            "title": "Mount the Pico W",
            "description": "Place the Raspberry Pi Pico W on the breadboard with pins on both sides of the center divider.",
            "parts_needed": ["Raspberry Pi Pico W"],
            "tip": "Solder headers first if not pre-soldered.",
        },
        {
            "order": 2,
            "title": "Connect the BME280 sensor",
            "description": "Wire the BME280 to the I2C bus: GP4 to SDA, GP5 to SCL, 3V3 to VCC, GND to GND.",
            "parts_needed": ["BME280 Sensor", "Dupont wires"],
            "tip": "BME280 I2C address is usually 0x76 or 0x77. Check the module markings.",
        },
        {
            "order": 3,
            "title": "Connect the OLED display",
            "description": "Wire the SH1106 OLED to the same I2C bus (GP4/GP5) and power rails.",
            "parts_needed": ["SH1106 OLED Display", "Dupont wires"],
            "tip": "I2C devices share the bus; no extra pins needed.",
        },
        {
            "order": 4,
            "title": "Final assembly and test",
            "description": "Add the button to GP15, attach rubber feet to the bottom, and connect USB power.",
            "parts_needed": ["Tactile Button", "Rubber Feet", "USB cable"],
            "tip": "Use Thonny IDE to upload main.py and see output.",
        },
    ],
    "tools_needed": ["Breadboard", "Dupont wires", "USB cable", "Soldering iron"],
    "estimated_time_minutes": 25,
    "difficulty": "beginner",
}

WEATHER_STATION_RESPONSES = {
    "structured": [
        WEATHER_STATION_INTERPRETER,
        WEATHER_STATION_PARTS_SELECTOR,
        WEATHER_STATION_WIRING,
        WEATHER_STATION_FIRMWARE,
        WEATHER_STATION_ASSEMBLY,
    ],
}


# ======================================================================
# Project 3: Smart Doorbell
# wall_mount, ESP32, battery + wifi
# ======================================================================

SMART_DOORBELL_INTERPRETER = {
    "name": "Smart Doorbell",
    "description": "WiFi-connected smart doorbell with LED ring and push notification",
    "category": "wall_mount",
    "platform_preference": "esp32",
    "requirements": {
        "sensors": [],
        "actuators": [],
        "display": None,
        "connectivity": ["wifi"],
        "power": "battery",
        "ui_elements": ["button", "buzzer", "neopixel"],
    },
    "constraints": {
        "max_size_mm": [80.0, 120.0, 30.0],
        "budget_usd": 40.0,
        "indoor_outdoor": "outdoor",
    },
}

SMART_DOORBELL_PARTS_SELECTOR = {
    "board": {
        "part_mpn": "ESP32-DEVKITC-V4",
        "name": "ESP32-DevKitC V4",
        "quantity": 1,
        "unit_price": 10.0,
        "category": "board",
        "notes": "WiFi for push notifications",
    },
    "components": [
        {
            "part_mpn": "PUSH-BTN-PANEL-16MM",
            "name": "Panel Mount Push Button 16mm",
            "quantity": 1,
            "unit_price": 2.0,
            "category": "ui",
            "notes": "Weatherproof doorbell button",
        },
        {
            "part_mpn": "PIEZO-BUZZER-5V",
            "name": "Piezo Buzzer Module 5V",
            "quantity": 1,
            "unit_price": 1.50,
            "category": "ui",
            "notes": "Local doorbell chime",
        },
        {
            "part_mpn": "WS2812B-RING-12",
            "name": "NeoPixel Ring 12 LEDs",
            "quantity": 1,
            "unit_price": 5.0,
            "category": "ui",
            "notes": "LED ring around button for status indication",
        },
    ],
    "power": [
        {
            "part_mpn": "LIPO-3.7V-2000",
            "name": "Li-Po Battery 3.7V 2000mAh",
            "quantity": 1,
            "unit_price": 8.0,
            "category": "power",
            "notes": "Long-lasting battery for outdoor use",
        },
        {
            "part_mpn": "TP4056-MODULE",
            "name": "TP4056 Li-Ion Charger Module",
            "quantity": 1,
            "unit_price": 1.50,
            "category": "power",
            "notes": "USB charging for battery",
        },
    ],
    "mechanical": [
        {
            "part_mpn": "SCREW-M3-8MM",
            "name": "M3x8mm Pan Head Screw",
            "quantity": 4,
            "unit_price": 0.05,
            "category": "mechanical",
            "notes": "Wall mounting screws",
        },
    ],
}

SMART_DOORBELL_WIRING = {
    "connections": [
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "GPIO14",
            "to_part": "Panel Mount Push Button 16mm",
            "to_pin": "OUT",
            "signal_type": "gpio",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "GPIO27",
            "to_part": "Piezo Buzzer Module 5V",
            "to_pin": "SIG",
            "signal_type": "gpio",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "GPIO13",
            "to_part": "NeoPixel Ring 12 LEDs",
            "to_pin": "DIN",
            "signal_type": "data",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "VIN",
            "to_part": "NeoPixel Ring 12 LEDs",
            "to_pin": "5V",
            "signal_type": "power",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "GND",
            "to_part": "NeoPixel Ring 12 LEDs",
            "to_pin": "GND",
            "signal_type": "ground",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "VIN",
            "to_part": "Piezo Buzzer Module 5V",
            "to_pin": "VCC",
            "signal_type": "power",
        },
        {
            "from_part": "ESP32-DevKitC V4",
            "from_pin": "GND",
            "to_part": "Piezo Buzzer Module 5V",
            "to_pin": "GND",
            "signal_type": "ground",
        },
    ],
    "pin_assignments": [
        {"board_pin": "GPIO14", "connected_to": "Button", "function": "Digital In"},
        {"board_pin": "GPIO27", "connected_to": "Buzzer", "function": "Digital Out"},
        {"board_pin": "GPIO13", "connected_to": "NeoPixel", "function": "Data Out"},
    ],
    "buses": [],
}

SMART_DOORBELL_FIRMWARE = {
    "files": [
        {
            "path": "src/main.cpp",
            "content": (
                '#include <Arduino.h>\n'
                '#include <WiFi.h>\n'
                '#include <HTTPClient.h>\n'
                '#include <Adafruit_NeoPixel.h>\n'
                '\n'
                '#define BUTTON_PIN 14\n'
                '#define BUZZER_PIN 27\n'
                '#define NEOPIXEL_PIN 13\n'
                '#define NUM_PIXELS 12\n'
                '\n'
                'const char* ssid = "YOUR_SSID";\n'
                'const char* password = "YOUR_PASS";\n'
                'const char* webhook_url = "http://your-server/doorbell";\n'
                '\n'
                'Adafruit_NeoPixel ring(NUM_PIXELS, NEOPIXEL_PIN, NEO_GRB + NEO_KHZ800);\n'
                'volatile bool doorbell_pressed = false;\n'
                '\n'
                'void IRAM_ATTR onButtonPress() {\n'
                '  doorbell_pressed = true;\n'
                '}\n'
                '\n'
                'void setup() {\n'
                '  Serial.begin(115200);\n'
                '  pinMode(BUTTON_PIN, INPUT_PULLUP);\n'
                '  pinMode(BUZZER_PIN, OUTPUT);\n'
                '  attachInterrupt(BUTTON_PIN, onButtonPress, FALLING);\n'
                '  ring.begin();\n'
                '  ring.setBrightness(50);\n'
                '  ring.show();\n'
                '  WiFi.begin(ssid, password);\n'
                '  while (WiFi.status() != WL_CONNECTED) {\n'
                '    delay(500);\n'
                '  }\n'
                '}\n'
                '\n'
                'void notifyDoorbell() {\n'
                '  // Flash NeoPixel ring blue\n'
                '  for (int i = 0; i < NUM_PIXELS; i++) {\n'
                '    ring.setPixelColor(i, ring.Color(0, 0, 255));\n'
                '  }\n'
                '  ring.show();\n'
                '  // Sound buzzer\n'
                '  digitalWrite(BUZZER_PIN, HIGH);\n'
                '  delay(500);\n'
                '  digitalWrite(BUZZER_PIN, LOW);\n'
                '  ring.clear();\n'
                '  ring.show();\n'
                '  // Send HTTP notification\n'
                '  if (WiFi.status() == WL_CONNECTED) {\n'
                '    HTTPClient http;\n'
                '    http.begin(webhook_url);\n'
                '    http.POST("doorbell pressed");\n'
                '    http.end();\n'
                '  }\n'
                '}\n'
                '\n'
                'void loop() {\n'
                '  if (doorbell_pressed) {\n'
                '    doorbell_pressed = false;\n'
                '    notifyDoorbell();\n'
                '  }\n'
                '  delay(50);\n'
                '}\n'
            ),
        },
        {
            "path": "platformio.ini",
            "content": (
                "[env:esp32dev]\n"
                "platform = espressif32\n"
                "board = esp32dev\n"
                "framework = arduino\n"
                "lib_deps =\n"
                "    adafruit/Adafruit NeoPixel@^1.11.0\n"
            ),
        },
    ],
    "dependencies": [
        {"name": "Adafruit NeoPixel", "version": "1.11.0"},
    ],
    "build_instructions": "Run `pio run -t upload` with ESP32 connected via USB.",
}

SMART_DOORBELL_ASSEMBLY = {
    "steps": [
        {
            "order": 1,
            "title": "Prepare the enclosure",
            "description": "Mark and drill holes in the wall-mount enclosure for the button, NeoPixel ring, and cable gland.",
            "parts_needed": ["Enclosure"],
            "tip": "Use a step drill bit for clean round holes.",
        },
        {
            "order": 2,
            "title": "Mount the ESP32 board",
            "description": "Secure the ESP32-DevKitC V4 inside the enclosure using M3 standoffs and screws.",
            "parts_needed": ["ESP32-DevKitC V4", "M3x8mm Screws"],
            "tip": "Leave space for the battery alongside the board.",
        },
        {
            "order": 3,
            "title": "Install the NeoPixel ring",
            "description": "Mount the NeoPixel ring around the button cutout and wire DIN to GPIO13, 5V to VIN, GND to GND.",
            "parts_needed": ["NeoPixel Ring 12 LEDs", "Dupont wires"],
            "tip": "Hot-glue the ring in place for a clean look.",
        },
        {
            "order": 4,
            "title": "Install the doorbell button",
            "description": "Screw the panel-mount button through the enclosure front panel and wire to GPIO14.",
            "parts_needed": ["Panel Mount Push Button 16mm"],
            "tip": "Apply silicone sealant around the button for weatherproofing.",
        },
        {
            "order": 5,
            "title": "Wire the buzzer and power",
            "description": "Connect the piezo buzzer to GPIO27 and wire the TP4056 charger module between the LiPo battery and ESP32.",
            "parts_needed": ["Piezo Buzzer", "LiPo Battery", "TP4056 Module"],
            "tip": "Tape or velcro the battery securely to prevent movement.",
        },
        {
            "order": 6,
            "title": "Final assembly and wall mount",
            "description": "Close the enclosure, upload firmware, test the doorbell, then mount to the wall using M3 screws.",
            "parts_needed": ["M3x8mm Screws", "Wall anchors"],
            "tip": "Test WiFi connectivity before final wall mounting.",
        },
    ],
    "tools_needed": ["Drill", "Step drill bit", "Screwdriver", "Hot glue gun", "Soldering iron", "USB cable"],
    "estimated_time_minutes": 60,
    "difficulty": "intermediate",
}

SMART_DOORBELL_RESPONSES = {
    "structured": [
        SMART_DOORBELL_INTERPRETER,
        SMART_DOORBELL_PARTS_SELECTOR,
        SMART_DOORBELL_WIRING,
        SMART_DOORBELL_FIRMWARE,
        SMART_DOORBELL_ASSEMBLY,
    ],
}


# ======================================================================
# All three project response sets in one dict for easy parameterization
# ======================================================================

ALL_PROJECT_RESPONSES = {
    "co2_monitor": CO2_MONITOR_RESPONSES,
    "weather_station": WEATHER_STATION_RESPONSES,
    "smart_doorbell": SMART_DOORBELL_RESPONSES,
}


# ======================================================================
# Helper: create a mock LLM client from a project response set
# ======================================================================


def create_mock_llm(project_responses: dict) -> AsyncMock:
    """Create a mock LLM that returns pre-configured responses.

    The orchestrator calls ``generate_structured`` five times (stages 1, 2, 5,
    6, 7) and never calls ``generate_text``.  This helper wires up a
    ``side_effect`` list so the mock returns the right dict on each call.

    Parameters
    ----------
    project_responses:
        A dict with key ``"structured"`` mapping to a list of 5 dicts in
        pipeline call order.

    Returns
    -------
    AsyncMock configured to behave like an :class:`LLMClient`.
    """
    llm = AsyncMock()
    llm.generate_structured = AsyncMock(
        side_effect=list(project_responses["structured"])
    )
    llm.generate_text = AsyncMock(return_value="")
    return llm
