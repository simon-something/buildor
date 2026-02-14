# Buildor Platform Design

> Modo.is-like local platform: prompt → full DIY hardware project specs

**Date:** 2026-02-14
**Status:** Approved

## Summary

Buildor is a local web application that turns natural language hardware descriptions into complete, buildable DIY project specifications. It generates a bill of materials (real MPNs), 3D-printable enclosures, wiring diagrams, firmware scaffolds, and step-by-step assembly guides.

## Design Decisions

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Build scope | Dev boards + modules only | 80% of the value, no custom PCB complexity |
| Backend | Python (FastAPI) | Best ecosystem for CAD (CadQuery), LLM orchestration |
| Frontend | React + Vite + TailwindCSS | Modern, fast, good Three.js integration |
| LLM | Claude via OpenRouter | Configurable, good structured output quality |
| Parts DB | SQLite + JSON (~300 components) | No external DB, easy to ship and extend |
| CAD | CadQuery parametric templates | Pythonic, clean API, exports STL/STEP natively |
| Architecture | Multi-agent pipeline | Best testability, streaming UX, stage isolation |
| Platforms | ESP32 (Arduino) + Pico (MicroPython) | Most popular DIY platforms |

## Architecture

```
┌─────────────────────────────────────────────────────┐
│                   React Frontend                     │
│  Chat UI │ 3D Preview (Three.js) │ Tabbed Results    │
│  SSE streaming for real-time progress                │
└──────────────────────┬──────────────────────────────┘
                       │ HTTP / SSE
┌──────────────────────┴──────────────────────────────┐
│                 FastAPI Backend                       │
│                                                      │
│  Orchestrator ──→ Pipeline Stages ──→ Project Store  │
│       │                                              │
│       ├── Parts DB (SQLite)                          │
│       └── LLM Client (OpenRouter)                    │
└─────────────────────────────────────────────────────┘
```

## Pipeline Stages

### Stage 1: Interpreter
- **Input:** User prompt (string)
- **Output:** `DeviceSpec` — structured specification with category, platform preference, sensor/actuator/display/connectivity/power requirements, and constraints (size, budget, environment)
- **How:** LLM parses the prompt against a schema, asks clarifying questions if ambiguous

### Stage 2: Parts Selector
- **Input:** `DeviceSpec` + Parts DB
- **Output:** `BOM` — board, components, power parts, mechanical parts with MPNs, supplier links, electrical specs, mechanical dimensions, and pinouts
- **How:** LLM selects from curated DB, constrained to real parts only

### Stage 3: Validator
- **Input:** `BOM` + `DeviceSpec`
- **Output:** `ValidationReport` — pass/fail checks for power budget, voltage compatibility, pin availability, interface compatibility, size feasibility, plus suggestions
- **How:** Deterministic checks (no LLM needed for most), LLM for suggestions

### Stage 4: CAD Generator
- **Input:** `BOM` + `DeviceSpec`
- **Output:** `EnclosureDesign` — STL, STEP, glTF files with component positions and enclosure features
- **How:** CadQuery parametric templates selected by category, sized to component dimensions

### Stage 5: Wiring Generator
- **Input:** `BOM` + pin assignments from validator
- **Output:** `WiringDiagram` — SVG diagram, connection list, pin map, bus definitions
- **How:** LLM assigns pins, then deterministic SVG generation

### Stage 6: Firmware Generator
- **Input:** `BOM` + `WiringDiagram` + `DeviceSpec`
- **Output:** `FirmwareProject` — source files, dependencies, build instructions
- **How:** LLM generates code using templates and driver snippets per component

### Stage 7: Assembly Guide
- **Input:** All previous outputs
- **Output:** `AssemblyGuide` — ordered steps, tools needed, time estimate, difficulty rating
- **How:** LLM generates from build context

## Data Models

### Part (in Parts DB)
```
mpn: str                    # Manufacturer Part Number
name: str
description: str
category: str               # sensor, actuator, display, board, power, mechanical
supplier_links: [{vendor, url, price}]
electrical:
  voltage_min/max: float
  current_draw_mA: float
  interface: "i2c" | "spi" | "uart" | "gpio" | "analog"
  logic_level: float
mechanical:
  width_mm, height_mm, depth_mm: float
  mounting_holes: [{x, y, diameter}]
  connector_keepouts: [{x, y, w, h}]
pinout: [{pin_number, name, function}]
platform_compatibility: ["esp32", "pico"]
datasheet_url: str
```

### DeviceSpec
```
name, description: str
category: "handheld" | "desk" | "wall_mount" | "wearable"
platform_preference: "esp32" | "pico" | "auto"
requirements:
  sensors: [{type, range, accuracy}]
  actuators: [{type, specs}]
  display: {type, size} | null
  connectivity: ["wifi", "bluetooth", "lora"]
  power: "usb" | "battery" | "both"
  ui_elements: ["button", "led", "buzzer"]
constraints:
  max_size_mm: [x, y, z] | null
  budget_usd: float | null
  indoor_outdoor: "indoor" | "outdoor" | "both"
```

## Frontend Design

### Layout
- **Prompt area** — textarea with "Build" button at top
- **Progress bar** — streaming status of each pipeline stage
- **Tabbed results:**
  - Preview: Three.js 3D viewer (orbit, exploded view, component highlighting)
  - BOM: Table with parts, quantities, prices, supplier links
  - Wiring: SVG diagram + pin map table
  - Firmware: Syntax-highlighted code viewer + download
  - Build: Step-by-step assembly guide
- **Refinement prompt** — update constraints, re-runs affected stages
- **Download all** — ZIP with all outputs

### Tech: React 18, Vite, TailwindCSS, @react-three/fiber, @react-three/drei

## Testing Strategy

### Backend (pytest)
- Unit tests for each pipeline stage (mock LLM, verify transformations)
- Parts DB: schema validation, queries, data integrity
- Validator: known-good/bad BOMs, edge cases
- CAD: STL generation, bounding boxes, mount holes
- Wiring: connection completeness, pin conflicts, bus validation
- Firmware: syntax validation, template rendering
- Integration: full pipeline with mock LLM
- API: SSE streaming, error handling, project storage

### Frontend (Vitest + React Testing Library)
- Component tests per tab with sample data
- SSE handling, error states
- User flows: prompt → build → view → refine → download

### Target: ~80% code coverage

## Parts Database Scope (~300 components)

### Dev Boards
ESP32-DevKitC, ESP32-S3, ESP32-C3, Raspberry Pi Pico, Pico W, Arduino Nano, Nano 33 IoT

### Sensors
Temperature (DHT11, DHT22, BME280, DS18B20), Humidity (BME280, SHT31), Pressure (BMP280, BME280), CO2 (MH-Z19B, SCD30), Motion (HC-SR501, MPU6050), Distance (HC-SR04, VL53L0X), Light (BH1750, TSL2561, LDR), Sound (INMP441, MAX4466), Gas (MQ-2, MQ-135), Touch (TTP223), Hall effect, Current (INA219), Weight (HX711 + load cell)

### Displays
OLED 0.96" I2C, OLED 1.3" I2C, TFT 1.8" SPI, TFT 2.4" SPI, E-ink 2.9", 7-segment, LCD 16x2 I2C

### Actuators
Servo (SG90, MG996R), DC motor + L298N/DRV8833, Stepper (28BYJ-48 + ULN2003), Relay modules, Solenoid

### Communication
LoRa (RFM95W, SX1276), GPS (NEO-6M), RFID (RC522), IR receiver/transmitter, RS485

### UI Elements
Buttons, Rotary encoders, Potentiometers, LEDs, NeoPixel strips/rings, Buzzers, Piezo speakers

### Power
Li-Po batteries (various), TP4056 charger, MT3608 boost, LM2596 buck, USB-C breakout, AA/AAA holders, Solar panels (small)

### Mechanical
Standoffs (M2, M2.5, M3), screws, heat-set inserts, JST connectors, Dupont wires, breadboard, perfboard

## File Structure

```
buildor/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, SSE endpoints
│   │   ├── config.py            # Settings, API keys
│   │   ├── models/              # Pydantic data models
│   │   │   ├── device_spec.py
│   │   │   ├── bom.py
│   │   │   ├── validation.py
│   │   │   ├── enclosure.py
│   │   │   ├── wiring.py
│   │   │   ├── firmware.py
│   │   │   └── assembly.py
│   │   ├── pipeline/            # Pipeline stages
│   │   │   ├── orchestrator.py
│   │   │   ├── interpreter.py
│   │   │   ├── parts_selector.py
│   │   │   ├── validator.py
│   │   │   ├── cad_generator.py
│   │   │   ├── wiring_generator.py
│   │   │   ├── firmware_generator.py
│   │   │   └── assembly_generator.py
│   │   ├── parts_db/            # Parts database
│   │   │   ├── db.py            # SQLite interface
│   │   │   ├── schema.sql
│   │   │   └── seed_data/       # JSON files per category
│   │   ├── llm/                 # LLM client
│   │   │   └── client.py        # OpenRouter abstraction
│   │   ├── cad/                 # CadQuery templates
│   │   │   ├── templates/
│   │   │   └── renderer.py
│   │   └── storage/             # Project file storage
│   │       └── projects.py
│   ├── tests/
│   │   ├── unit/
│   │   ├── integration/
│   │   └── fixtures/
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── PromptInput.tsx
│   │   │   ├── ProgressBar.tsx
│   │   │   ├── ResultTabs.tsx
│   │   │   ├── PreviewTab.tsx
│   │   │   ├── BomTab.tsx
│   │   │   ├── WiringTab.tsx
│   │   │   ├── FirmwareTab.tsx
│   │   │   └── BuildTab.tsx
│   │   ├── hooks/
│   │   │   ├── useSSE.ts
│   │   │   └── useBuild.ts
│   │   ├── api/
│   │   │   └── client.ts
│   │   └── types/
│   │       └── index.ts
│   ├── tests/
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   └── tsconfig.json
├── docs/
│   └── plans/
└── README.md
```
