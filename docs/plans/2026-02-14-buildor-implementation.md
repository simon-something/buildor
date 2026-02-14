# Buildor Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Modo.is-like local platform that turns hardware descriptions into complete DIY project specs (BOM, enclosure, wiring, firmware, assembly guide).

**Architecture:** Multi-agent pipeline with Python/FastAPI backend, React/Vite frontend. Pipeline stages: Interpreter → Parts Selector → Validator → CAD → Wiring → Firmware → Assembly. LLM via OpenRouter (Claude). Parts DB in SQLite (~300 curated components). CadQuery for parametric enclosures. SSE for streaming progress.

**Tech Stack:** Python 3.11+, FastAPI, Pydantic, SQLite, CadQuery, pytest | React 18, Vite, TailwindCSS, Three.js (@react-three/fiber), Vitest

**Parallel Tracks:**
- **Track A (Foundation):** Tasks 1-4 — sequential, must complete before B/C
- **Track B (Pipeline):** Tasks 5-13 — stages can parallelize after Task 5
- **Track C (Frontend):** Tasks 14-20 — components can parallelize after Task 14
- **Track D (Integration):** Tasks 21-22 — after B+C complete

---

### Task 1: Backend Scaffolding

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/main.py`
- Create: `backend/app/config.py`
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/test_health.py`

**Step 1: Create pyproject.toml**

```toml
[project]
name = "buildor-backend"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.34.0",
    "pydantic>=2.10.0",
    "pydantic-settings>=2.7.0",
    "httpx>=0.28.0",
    "cadquery>=2.4.0",
    "sse-starlette>=2.2.0",
    "aiosqlite>=0.20.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.25.0",
    "pytest-cov>=6.0.0",
    "httpx>=0.28.0",
]

[build-system]
requires = ["setuptools>=75.0"]
build-backend = "setuptools.backends._legacy:_Backend"

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
```

**Step 2: Create config.py**

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    openrouter_api_key: str = ""
    openrouter_model: str = "anthropic/claude-sonnet-4-20250514"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    database_path: str = "data/parts.db"
    projects_path: str = "data/projects"
    debug: bool = False

    model_config = {"env_prefix": "BUILDOR_"}

settings = Settings()
```

**Step 3: Create main.py**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Buildor", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
async def health():
    return {"status": "ok"}
```

**Step 4: Write failing test**

```python
# tests/test_health.py
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app

@pytest.mark.asyncio
async def test_health():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        resp = await client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}
```

**Step 5: Run test, verify pass**

```bash
cd backend && pip install -e ".[dev]" && pytest tests/test_health.py -v
```

**Step 6: Commit**

```bash
git add backend/
git commit -m "feat: backend scaffolding with FastAPI and health endpoint"
```

---

### Task 2: Frontend Scaffolding

**Files:**
- Create: `frontend/` via Vite scaffold
- Modify: `frontend/package.json` (add deps)
- Create: `frontend/src/App.tsx`
- Create: `frontend/tailwind.config.js`

**Step 1: Scaffold Vite React project**

```bash
cd frontend && npm create vite@latest . -- --template react-ts
```

**Step 2: Install dependencies**

```bash
npm install @react-three/fiber @react-three/drei three tailwindcss @tailwindcss/vite
npm install -D vitest @testing-library/react @testing-library/jest-dom jsdom @types/three
```

**Step 3: Configure Tailwind in vite.config.ts**

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: { proxy: { '/api': 'http://localhost:8000' } },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: './src/test-setup.ts',
  },
})
```

**Step 4: Create minimal App.tsx**

```tsx
export default function App() {
  return (
    <div className="min-h-screen bg-gray-950 text-gray-100">
      <header className="border-b border-gray-800 px-6 py-4">
        <h1 className="text-xl font-bold">Buildor</h1>
      </header>
      <main className="mx-auto max-w-6xl p-6">
        <p>Describe hardware, get a buildable prototype.</p>
      </main>
    </div>
  )
}
```

**Step 5: Write test**

```typescript
// src/App.test.tsx
import { render, screen } from '@testing-library/react'
import App from './App'

test('renders app title', () => {
  render(<App />)
  expect(screen.getByText('Buildor')).toBeInTheDocument()
})
```

**Step 6: Run test**

```bash
cd frontend && npx vitest run
```

**Step 7: Commit**

```bash
git add frontend/
git commit -m "feat: frontend scaffolding with React, Vite, Tailwind"
```

---

### Task 3: Pydantic Data Models

**Files:**
- Create: `backend/app/models/__init__.py`
- Create: `backend/app/models/part.py`
- Create: `backend/app/models/device_spec.py`
- Create: `backend/app/models/bom.py`
- Create: `backend/app/models/validation.py`
- Create: `backend/app/models/enclosure.py`
- Create: `backend/app/models/wiring.py`
- Create: `backend/app/models/firmware.py`
- Create: `backend/app/models/assembly.py`
- Test: `backend/tests/unit/test_models.py`

**Step 1: Write failing tests for all models**

```python
# tests/unit/test_models.py
import pytest
from app.models.part import Part, SupplierLink, ElectricalSpec, MechanicalSpec, PinDef
from app.models.device_spec import DeviceSpec, Requirements, Constraints
from app.models.bom import BOM, BOMEntry
from app.models.validation import ValidationReport, ValidationCheck
from app.models.enclosure import EnclosureDesign, ComponentPosition
from app.models.wiring import WiringDiagram, Connection, PinAssignment
from app.models.firmware import FirmwareProject, FirmwareFile, Dependency
from app.models.assembly import AssemblyGuide, AssemblyStep

def test_part_creation():
    part = Part(
        mpn="ESP32-DEVKITC-32E",
        name="ESP32 DevKitC",
        description="ESP32 development board",
        category="board",
        supplier_links=[SupplierLink(vendor="Amazon", url="https://amazon.com/x", price=9.99)],
        electrical=ElectricalSpec(voltage_min=3.0, voltage_max=3.6, current_draw_mA=240.0, interface="gpio", logic_level=3.3),
        mechanical=MechanicalSpec(width_mm=27.9, height_mm=54.4, depth_mm=13.2),
        pinout=[PinDef(pin_number=1, name="3V3", function="power")],
        platform_compatibility=["esp32"],
    )
    assert part.mpn == "ESP32-DEVKITC-32E"

def test_device_spec_defaults():
    spec = DeviceSpec(name="CO2 Monitor", description="Portable CO2 monitor")
    assert spec.category == "desk"
    assert spec.platform_preference == "auto"

def test_bom_total_cost():
    entry = BOMEntry(part_mpn="X", name="X", quantity=2, unit_price=5.0, category="sensor")
    bom = BOM(board=BOMEntry(part_mpn="ESP", name="ESP32", quantity=1, unit_price=10.0, category="board"), components=[entry])
    assert bom.total_cost == 20.0

def test_validation_report_passed():
    report = ValidationReport(checks=[
        ValidationCheck(name="power_budget", passed=True, details="OK"),
        ValidationCheck(name="voltage", passed=True, details="OK"),
    ])
    assert report.passed is True
    report_fail = ValidationReport(checks=[
        ValidationCheck(name="power_budget", passed=False, details="Over budget"),
    ])
    assert report_fail.passed is False

def test_wiring_diagram():
    conn = Connection(from_part="ESP32", from_pin="GPIO21", to_part="BME280", to_pin="SDA", wire_color="blue")
    diagram = WiringDiagram(connections=[conn], pin_assignments=[])
    assert len(diagram.connections) == 1

def test_firmware_project():
    proj = FirmwareProject(
        platform="esp32_arduino",
        files=[FirmwareFile(path="src/main.cpp", content="void setup(){}")],
        dependencies=[Dependency(name="Wire", version="1.0")],
        build_instructions="Upload via Arduino IDE",
    )
    assert proj.platform == "esp32_arduino"

def test_assembly_guide():
    guide = AssemblyGuide(
        steps=[AssemblyStep(order=1, title="Mount board", description="Place ESP32")],
        tools_needed=["Screwdriver"],
        estimated_time_minutes=30,
        difficulty="beginner",
    )
    assert guide.steps[0].order == 1
```

**Step 2: Implement all model files** (see design doc for field specs). Key patterns:
- All models inherit from `pydantic.BaseModel`
- Use `Literal` types for enums (category, platform, etc.)
- BOM has a `@computed_field` for `total_cost`
- ValidationReport has a `@computed_field` for `passed` (all checks pass)

**Step 3: Run tests, verify pass**

```bash
cd backend && pytest tests/unit/test_models.py -v
```

**Step 4: Commit**

```bash
git add backend/app/models/ backend/tests/unit/test_models.py
git commit -m "feat: add all Pydantic data models for pipeline stages"
```

---

### Task 4: Parts Database

**Files:**
- Create: `backend/app/parts_db/__init__.py`
- Create: `backend/app/parts_db/db.py`
- Create: `backend/app/parts_db/seed_data/boards.json`
- Create: `backend/app/parts_db/seed_data/sensors.json`
- Create: `backend/app/parts_db/seed_data/displays.json`
- Create: `backend/app/parts_db/seed_data/actuators.json`
- Create: `backend/app/parts_db/seed_data/communication.json`
- Create: `backend/app/parts_db/seed_data/ui_elements.json`
- Create: `backend/app/parts_db/seed_data/power.json`
- Create: `backend/app/parts_db/seed_data/mechanical.json`
- Test: `backend/tests/unit/test_parts_db.py`

**Step 1: Write failing tests**

```python
# tests/unit/test_parts_db.py
import pytest
from app.parts_db.db import PartsDB

@pytest.fixture
async def db(tmp_path):
    database = PartsDB(str(tmp_path / "test.db"))
    await database.initialize()
    await database.seed()
    return database

@pytest.mark.asyncio
async def test_get_all_parts(db):
    parts = await db.get_all()
    assert len(parts) >= 300

@pytest.mark.asyncio
async def test_search_by_category(db):
    boards = await db.search(category="board")
    assert len(boards) >= 5
    assert all(p.category == "board" for p in boards)

@pytest.mark.asyncio
async def test_search_by_interface(db):
    i2c_parts = await db.search(interface="i2c")
    assert len(i2c_parts) >= 5

@pytest.mark.asyncio
async def test_get_by_mpn(db):
    part = await db.get_by_mpn("ESP32-DEVKITC-32E")
    assert part is not None
    assert part.name == "ESP32 DevKitC V4"

@pytest.mark.asyncio
async def test_search_by_type(db):
    temp_sensors = await db.search(category="sensor", sensor_type="temperature")
    assert len(temp_sensors) >= 3

@pytest.mark.asyncio
async def test_platform_filter(db):
    pico_parts = await db.search(platform="pico")
    assert all("pico" in p.platform_compatibility for p in pico_parts)
```

**Step 2: Implement db.py** — SQLite async wrapper with:
- `initialize()` — creates table from Part model schema
- `seed()` — loads all JSON files from seed_data/
- `get_all()`, `get_by_mpn(mpn)`, `search(category, interface, platform, sensor_type)` — query methods returning `Part` objects

**Step 3: Create seed data JSON files** — ~300 parts across 8 categories. Each JSON file is an array of Part objects. Use real MPNs, real dimensions, real pinouts. Reference the design doc's "Parts Database Scope" section for the full list.

**Step 4: Run tests, verify pass**

```bash
cd backend && pytest tests/unit/test_parts_db.py -v
```

**Step 5: Commit**

```bash
git add backend/app/parts_db/ backend/tests/unit/test_parts_db.py
git commit -m "feat: parts database with SQLite and 300+ curated components"
```

---

### Task 5: LLM Client

**Files:**
- Create: `backend/app/llm/__init__.py`
- Create: `backend/app/llm/client.py`
- Test: `backend/tests/unit/test_llm_client.py`

**Step 1: Write failing tests**

```python
# tests/unit/test_llm_client.py
import pytest
from unittest.mock import AsyncMock, patch
from app.llm.client import LLMClient

@pytest.fixture
def client():
    return LLMClient(api_key="test-key", model="anthropic/claude-sonnet-4-20250514")

@pytest.mark.asyncio
async def test_structured_output(client):
    mock_response = {"choices": [{"message": {"content": '{"name": "test"}'}}]}
    with patch.object(client._http, "post", new_callable=AsyncMock, return_value=AsyncMock(json=lambda: mock_response, status_code=200)):
        result = await client.generate_structured(
            system="You are a hardware assistant.",
            prompt="Parse this",
            schema={"type": "object", "properties": {"name": {"type": "string"}}},
        )
    assert result == {"name": "test"}

@pytest.mark.asyncio
async def test_generate_text(client):
    mock_response = {"choices": [{"message": {"content": "Hello"}}]}
    with patch.object(client._http, "post", new_callable=AsyncMock, return_value=AsyncMock(json=lambda: mock_response, status_code=200)):
        result = await client.generate_text(system="sys", prompt="hi")
    assert result == "Hello"
```

**Step 2: Implement client.py** — thin wrapper around OpenRouter API:
- `generate_structured(system, prompt, schema)` → parsed JSON
- `generate_text(system, prompt)` → string
- Uses `httpx.AsyncClient` for requests
- Includes retry logic (3 attempts) and JSON parsing with fallback

**Step 3: Run tests, commit**

```bash
cd backend && pytest tests/unit/test_llm_client.py -v
git add backend/app/llm/ backend/tests/unit/test_llm_client.py
git commit -m "feat: LLM client for OpenRouter with structured output"
```

---

### Task 6: Interpreter Stage

**Files:**
- Create: `backend/app/pipeline/__init__.py`
- Create: `backend/app/pipeline/interpreter.py`
- Test: `backend/tests/unit/test_interpreter.py`

**Step 1: Write failing tests with mock LLM**

```python
# tests/unit/test_interpreter.py
import pytest
from unittest.mock import AsyncMock
from app.pipeline.interpreter import Interpreter
from app.models.device_spec import DeviceSpec

@pytest.fixture
def mock_llm():
    return AsyncMock()

@pytest.mark.asyncio
async def test_interpret_co2_monitor(mock_llm):
    mock_llm.generate_structured.return_value = {
        "name": "Portable CO2 Monitor",
        "description": "A handheld CO2 monitor with display and buzzer alert",
        "category": "handheld",
        "platform_preference": "esp32",
        "requirements": {
            "sensors": [{"type": "co2", "range": "400-5000ppm", "accuracy": "50ppm"}],
            "display": {"type": "oled", "size": "0.96"},
            "connectivity": ["wifi"],
            "power": "battery",
            "ui_elements": ["buzzer", "button"],
        },
        "constraints": {"indoor_outdoor": "indoor"},
    }
    interpreter = Interpreter(mock_llm)
    spec = await interpreter.run("I want a portable CO2 monitor with a display and buzzer")
    assert isinstance(spec, DeviceSpec)
    assert spec.category == "handheld"
    assert len(spec.requirements.sensors) == 1
    assert spec.requirements.sensors[0].type == "co2"

@pytest.mark.asyncio
async def test_interpret_weather_station(mock_llm):
    mock_llm.generate_structured.return_value = {
        "name": "Desktop Weather Station",
        "description": "Indoor weather station with temp, humidity, pressure",
        "category": "desk",
        "platform_preference": "auto",
        "requirements": {
            "sensors": [
                {"type": "temperature"},
                {"type": "humidity"},
                {"type": "pressure"},
            ],
            "display": {"type": "oled", "size": "1.3"},
            "connectivity": ["wifi"],
            "power": "usb",
            "ui_elements": ["button"],
        },
        "constraints": {"indoor_outdoor": "indoor"},
    }
    interpreter = Interpreter(mock_llm)
    spec = await interpreter.run("build me a weather station")
    assert len(spec.requirements.sensors) == 3
```

**Step 2: Implement interpreter.py** — sends user prompt + DeviceSpec JSON schema to LLM, parses response into DeviceSpec.

**Step 3: Run tests, commit**

```bash
cd backend && pytest tests/unit/test_interpreter.py -v
git add backend/app/pipeline/interpreter.py backend/tests/unit/test_interpreter.py
git commit -m "feat: interpreter pipeline stage - prompt to DeviceSpec"
```

---

### Task 7: Parts Selector Stage

**Files:**
- Create: `backend/app/pipeline/parts_selector.py`
- Test: `backend/tests/unit/test_parts_selector.py`

**Step 1: Write tests** — mock LLM returns part MPNs from DB, verify BOM is constructed correctly with real Part objects looked up from DB.

**Step 2: Implement** — sends DeviceSpec + available parts summary to LLM, LLM returns selected MPNs, stage looks up full Part data from DB and builds BOM.

**Step 3: Run tests, commit**

```bash
git commit -m "feat: parts selector stage - DeviceSpec to BOM"
```

---

### Task 8: Validator Stage

**Files:**
- Create: `backend/app/pipeline/validator.py`
- Test: `backend/tests/unit/test_validator.py`

**Step 1: Write tests** for each validation check:
- Power budget: total current draw vs supply capacity
- Voltage compatibility: all parts within board's logic level
- Pin availability: enough GPIO/I2C/SPI pins on chosen board
- Interface compatibility: no bus conflicts
- Size feasibility: component volumes vs enclosure constraints

**Step 2: Implement** — mostly deterministic checks (no LLM needed), loop over BOM entries and verify constraints. LLM only used for generating human-readable suggestions.

**Step 3: Run tests, commit**

```bash
git commit -m "feat: validator stage - BOM validation with 5 check types"
```

---

### Task 9: CAD Generator Stage

**Files:**
- Create: `backend/app/cad/__init__.py`
- Create: `backend/app/cad/templates/box.py`
- Create: `backend/app/cad/templates/wall_mount.py`
- Create: `backend/app/cad/templates/desk_unit.py`
- Create: `backend/app/cad/renderer.py`
- Create: `backend/app/pipeline/cad_generator.py`
- Test: `backend/tests/unit/test_cad_generator.py`

**Step 1: Write tests** — verify STL file is generated, bounding box matches expected dimensions, mounting holes present for each component.

**Step 2: Implement CadQuery templates** — each template (box, wall_mount, desk_unit) takes component positions/dimensions and generates parametric enclosure with:
- Walls with configurable thickness
- Component mounting posts/holes
- Lid with snap-fit or screw holes
- Ventilation slots, cable routing
- Export to STL + STEP + glTF (via trimesh for glTF conversion)

**Step 3: Run tests, commit**

```bash
git commit -m "feat: CAD generator with parametric enclosure templates"
```

---

### Task 10: Wiring Generator Stage

**Files:**
- Create: `backend/app/pipeline/wiring_generator.py`
- Test: `backend/tests/unit/test_wiring_generator.py`

**Step 1: Write tests** — verify all components are connected, no duplicate pin assignments, SVG output is valid XML, I2C/SPI buses properly shared.

**Step 2: Implement** — LLM assigns pins based on BOM and board pinout, then deterministic SVG renderer draws the wiring diagram with color-coded wires, labeled pins, and component blocks.

**Step 3: Run tests, commit**

```bash
git commit -m "feat: wiring generator with SVG diagram output"
```

---

### Task 11: Firmware Generator Stage

**Files:**
- Create: `backend/app/pipeline/firmware_generator.py`
- Test: `backend/tests/unit/test_firmware_generator.py`

**Step 1: Write tests** — verify generated code has correct includes, pin definitions match wiring, compiles (syntax check), correct platform structure.

**Step 2: Implement** — LLM generates firmware using BOM, wiring pin map, and platform. Outputs complete project structure:
- ESP32 Arduino: `src/main.cpp`, `platformio.ini`
- Pico MicroPython: `main.py`, `requirements.txt`

**Step 3: Run tests, commit**

```bash
git commit -m "feat: firmware generator for ESP32 Arduino and Pico MicroPython"
```

---

### Task 12: Assembly Guide Generator

**Files:**
- Create: `backend/app/pipeline/assembly_generator.py`
- Test: `backend/tests/unit/test_assembly_generator.py`

**Step 1: Write tests** — verify steps are ordered, all parts mentioned, tools listed, difficulty assigned.

**Step 2: Implement** — LLM generates step-by-step assembly guide from all previous outputs.

**Step 3: Run tests, commit**

```bash
git commit -m "feat: assembly guide generator with step-by-step instructions"
```

---

### Task 13: Pipeline Orchestrator + SSE API

**Files:**
- Create: `backend/app/pipeline/orchestrator.py`
- Modify: `backend/app/main.py` (add build endpoint)
- Create: `backend/app/storage/__init__.py`
- Create: `backend/app/storage/projects.py`
- Test: `backend/tests/unit/test_orchestrator.py`
- Test: `backend/tests/integration/test_pipeline.py`

**Step 1: Write tests** — orchestrator runs all 7 stages in sequence, yields SSE events for each stage start/complete/error, stores results to project directory.

**Step 2: Implement orchestrator** — async generator that yields `PipelineEvent` objects:
```python
@dataclass
class PipelineEvent:
    stage: str          # "interpreter", "parts_selector", etc.
    status: str         # "started", "completed", "error"
    data: dict | None   # Stage output or error details
```

**Step 3: Implement SSE endpoint in main.py:**
```python
@app.post("/api/build")
async def build(request: BuildRequest):
    # Returns SSE stream
```

**Step 4: Implement project storage** — save all outputs to `data/projects/{project_id}/`

**Step 5: Add download endpoint** — ZIP all project files

**Step 6: Run tests, commit**

```bash
git commit -m "feat: pipeline orchestrator with SSE streaming and project storage"
```

---

### Task 14: Frontend Core Layout + Prompt Input

**Files:**
- Modify: `frontend/src/App.tsx`
- Create: `frontend/src/components/PromptInput.tsx`
- Create: `frontend/src/types/index.ts`
- Create: `frontend/src/api/client.ts`
- Test: `frontend/src/components/PromptInput.test.tsx`

**Step 1: Write tests** — prompt input renders, submit button works, calls API on submit.

**Step 2: Implement** — textarea with Build button, dark theme, responsive layout. Types matching backend models.

**Step 3: Run tests, commit**

```bash
git commit -m "feat: frontend core layout with prompt input"
```

---

### Task 15: SSE Hook + Progress Bar

**Files:**
- Create: `frontend/src/hooks/useSSE.ts`
- Create: `frontend/src/hooks/useBuild.ts`
- Create: `frontend/src/components/ProgressBar.tsx`
- Test: `frontend/src/hooks/useSSE.test.ts`
- Test: `frontend/src/components/ProgressBar.test.tsx`

**Step 1: Write tests** — SSE hook handles events, progress bar shows stage status, handles errors.

**Step 2: Implement** — `useSSE` connects to EventSource, `useBuild` manages build state, `ProgressBar` shows 7 stages with status icons.

**Step 3: Run tests, commit**

```bash
git commit -m "feat: SSE streaming hook and progress bar component"
```

---

### Task 16: BOM Tab

**Files:**
- Create: `frontend/src/components/ResultTabs.tsx`
- Create: `frontend/src/components/BomTab.tsx`
- Test: `frontend/src/components/BomTab.test.tsx`

**Step 1: Write tests** — renders parts table, shows prices, supplier links open in new tab.

**Step 2: Implement** — sortable table with columns: Part, MPN, Qty, Price, Supplier. Total cost at bottom.

**Step 3: Run tests, commit**

```bash
git commit -m "feat: BOM tab with parts table and supplier links"
```

---

### Task 17: Wiring Tab

**Files:**
- Create: `frontend/src/components/WiringTab.tsx`
- Test: `frontend/src/components/WiringTab.test.tsx`

**Step 1: Write tests** — renders SVG, shows pin map table.

**Step 2: Implement** — displays SVG wiring diagram (dangerouslySetInnerHTML from trusted backend), plus pin assignment table below.

**Step 3: Run tests, commit**

```bash
git commit -m "feat: wiring tab with SVG diagram and pin map"
```

---

### Task 18: Firmware Tab

**Files:**
- Create: `frontend/src/components/FirmwareTab.tsx`
- Test: `frontend/src/components/FirmwareTab.test.tsx`

**Step 1: Write tests** — renders code with syntax highlighting, download button works.

**Step 2: Implement** — file tree on left, code viewer on right with basic syntax highlighting (prism or highlight.js). Download individual files or all as ZIP.

**Step 3: Run tests, commit**

```bash
git commit -m "feat: firmware tab with code viewer and downloads"
```

---

### Task 19: Build/Assembly Tab

**Files:**
- Create: `frontend/src/components/BuildTab.tsx`
- Test: `frontend/src/components/BuildTab.test.tsx`

**Step 1: Write tests** — renders steps in order, shows tools, difficulty badge.

**Step 2: Implement** — numbered step cards with description, parts needed per step, tools sidebar, difficulty/time estimate header.

**Step 3: Run tests, commit**

```bash
git commit -m "feat: build tab with assembly guide steps"
```

---

### Task 20: 3D Preview Tab

**Files:**
- Create: `frontend/src/components/PreviewTab.tsx`
- Test: `frontend/src/components/PreviewTab.test.tsx`

**Step 1: Write tests** — component renders, handles loading state, handles missing model.

**Step 2: Implement** — Three.js viewer with:
- OrbitControls for rotate/zoom/pan
- Load glTF model from backend
- Ambient + directional lighting
- Grid helper
- Component color coding
- Download STL/STEP buttons

**Step 3: Run tests, commit**

```bash
git commit -m "feat: 3D preview tab with Three.js model viewer"
```

---

### Task 21: Refinement Flow

**Files:**
- Modify: `frontend/src/App.tsx` (add refinement prompt below results)
- Modify: `backend/app/main.py` (add refine endpoint)
- Modify: `backend/app/pipeline/orchestrator.py` (support partial re-runs)
- Test: `backend/tests/integration/test_refine.py`

**Step 1: Write tests** — refinement prompt updates constraints, only affected stages re-run.

**Step 2: Implement** — backend stores current project state, refinement endpoint accepts new constraints + existing project ID, orchestrator determines which stages need re-running.

**Step 3: Run tests, commit**

```bash
git commit -m "feat: refinement flow - update constraints and re-run affected stages"
```

---

### Task 22: End-to-End Integration Tests

**Files:**
- Create: `backend/tests/integration/test_full_pipeline.py`
- Create: `backend/tests/fixtures/mock_llm_responses.py`

**Step 1: Write integration tests** — full pipeline with mock LLM responses for 3 example projects:
1. Portable CO2 monitor (handheld, ESP32, battery)
2. Desktop weather station (desk, Pico, USB)
3. Smart doorbell (wall mount, ESP32, battery + wifi)

Each test verifies: all 7 stages complete, outputs are valid, files are generated.

**Step 2: Run all tests with coverage**

```bash
cd backend && pytest --cov=app --cov-report=term-missing -v
cd frontend && npx vitest run --coverage
```

**Step 3: Commit**

```bash
git commit -m "test: end-to-end integration tests for 3 example projects"
```
