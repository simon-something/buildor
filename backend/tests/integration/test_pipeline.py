"""Integration tests for the full pipeline orchestrator with project storage."""

import pytest
import tempfile
import zipfile
import io
import json
from unittest.mock import AsyncMock

from app.pipeline.orchestrator import Orchestrator, PipelineEvent
from app.storage.projects import ProjectStore


# ---------------------------------------------------------------------------
# Shared mock LLM responses (same as unit tests, but used end-to-end)
# ---------------------------------------------------------------------------

INTERPRETER_RESPONSE = {
    "name": "CO2 Monitor",
    "description": "Portable CO2 monitor with display",
    "category": "handheld",
    "platform_preference": "esp32",
    "requirements": {
        "sensors": [{"type": "co2", "range": "400-5000ppm"}],
        "display": {"type": "oled", "size": "0.96"},
        "connectivity": ["wifi"],
        "power": "battery",
        "ui_elements": ["buzzer", "button"],
    },
    "constraints": {"indoor_outdoor": "indoor"},
}

PARTS_SELECTOR_RESPONSE = {
    "board": {
        "part_mpn": "ESP32-DEVKITC-V4",
        "name": "ESP32 DevKit",
        "quantity": 1,
        "unit_price": 10,
        "category": "board",
    },
    "components": [
        {
            "part_mpn": "SCD40",
            "name": "SCD40 CO2 Sensor",
            "quantity": 1,
            "unit_price": 25,
            "category": "sensor",
        },
        {
            "part_mpn": "SSD1306-096",
            "name": "OLED Display",
            "quantity": 1,
            "unit_price": 8,
            "category": "display",
        },
    ],
    "power": [
        {
            "part_mpn": "LIPO-3.7V-1000",
            "name": "LiPo Battery",
            "quantity": 1,
            "unit_price": 5,
            "category": "power",
        },
    ],
    "mechanical": [],
}

WIRING_RESPONSE = {
    "connections": [
        {
            "from_part": "ESP32 DevKit",
            "from_pin": "GPIO21",
            "to_part": "SCD40 CO2 Sensor",
            "to_pin": "SDA",
            "signal_type": "i2c_sda",
        },
        {
            "from_part": "ESP32 DevKit",
            "from_pin": "GPIO22",
            "to_part": "SCD40 CO2 Sensor",
            "to_pin": "SCL",
            "signal_type": "i2c_scl",
        },
    ],
    "pin_assignments": [
        {"board_pin": "GPIO21", "connected_to": "SCD40", "function": "I2C SDA"},
        {"board_pin": "GPIO22", "connected_to": "SCD40", "function": "I2C SCL"},
    ],
    "buses": [{"type": "i2c", "devices": ["SCD40", "SSD1306"]}],
}

FIRMWARE_RESPONSE = {
    "files": [
        {
            "path": "src/main.cpp",
            "content": '#include <Arduino.h>\n#include <Wire.h>\nvoid setup() { Wire.begin(); }\nvoid loop() {}',
        },
        {
            "path": "platformio.ini",
            "content": "[env:esp32dev]\nplatform = espressif32\nboard = esp32dev",
        },
    ],
    "dependencies": [
        {"name": "Sensirion I2C SCD4x", "version": "0.4.0"},
        {"name": "Adafruit SSD1306", "version": "2.5.7"},
    ],
    "build_instructions": "pio run -t upload",
}

ASSEMBLY_RESPONSE = {
    "steps": [
        {
            "order": 1,
            "title": "Prepare the board",
            "description": "Place ESP32 on breadboard",
            "parts_needed": ["ESP32 DevKit"],
            "tip": "Straddle the center divider",
        },
        {
            "order": 2,
            "title": "Connect CO2 sensor",
            "description": "Wire SCD40 via I2C",
            "parts_needed": ["SCD40", "Dupont wires"],
            "tip": "Check I2C address",
        },
        {
            "order": 3,
            "title": "Connect display",
            "description": "Wire SSD1306 via I2C",
            "parts_needed": ["SSD1306"],
            "tip": "",
        },
        {
            "order": 4,
            "title": "Power and test",
            "description": "Connect battery and verify display",
            "parts_needed": ["LiPo Battery"],
            "tip": "Check polarity",
        },
    ],
    "tools_needed": ["Breadboard", "Dupont wires"],
    "estimated_time_minutes": 30,
    "difficulty": "beginner",
}


@pytest.fixture
def mock_llm():
    llm = AsyncMock()
    llm.generate_structured.side_effect = [
        INTERPRETER_RESPONSE,
        PARTS_SELECTOR_RESPONSE,
        WIRING_RESPONSE,
        FIRMWARE_RESPONSE,
        ASSEMBLY_RESPONSE,
    ]
    return llm


@pytest.fixture
def mock_parts_db():
    db = AsyncMock()
    db.get_summary.return_value = "- ESP32-DEVKITC-V4: ESP32 DevKit\n- SCD40: CO2 Sensor"
    db.get_by_mpn.return_value = None
    return db


@pytest.fixture
def tmp_store(tmp_path):
    return ProjectStore(base_path=str(tmp_path))


# ---------------------------------------------------------------------------
# Integration: full pipeline from prompt to all outputs
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_full_pipeline_produces_all_stage_events(mock_llm, mock_parts_db):
    """Run the full pipeline and verify all stages complete."""
    orchestrator = Orchestrator(mock_llm, mock_parts_db)

    events: list[PipelineEvent] = []
    async for event in orchestrator.run("build a CO2 monitor", "integ-001"):
        events.append(event)

    expected_stages = [
        "interpreter",
        "parts_selector",
        "validator",
        "cad_generator",
        "wiring_generator",
        "firmware_generator",
        "assembly_generator",
    ]

    for stage in expected_stages:
        started = [e for e in events if e.stage == stage and e.status == "started"]
        completed = [e for e in events if e.stage == stage and e.status == "completed"]
        assert len(started) == 1, f"{stage} should have exactly one started event"
        assert len(completed) == 1, f"{stage} should have exactly one completed event"

    # Complete event
    final = [e for e in events if e.stage == "complete"]
    assert len(final) == 1
    assert final[0].data["project_id"] == "integ-001"


@pytest.mark.asyncio
async def test_full_pipeline_data_flows_between_stages(mock_llm, mock_parts_db):
    """Verify that data flows correctly from early stages to later stages."""
    orchestrator = Orchestrator(mock_llm, mock_parts_db)

    completed_data = {}
    async for event in orchestrator.run("CO2 monitor", "integ-002"):
        if event.status == "completed" and event.stage != "complete":
            completed_data[event.stage] = event.data

    # Interpreter produces a spec
    assert completed_data["interpreter"]["name"] == "CO2 Monitor"
    assert completed_data["interpreter"]["category"] == "handheld"

    # Parts selector uses the spec and produces a BOM
    assert completed_data["parts_selector"]["board"]["part_mpn"] == "ESP32-DEVKITC-V4"

    # Validator validates the BOM against the spec
    assert "checks" in completed_data["validator"]
    assert "passed" in completed_data["validator"]

    # CAD uses BOM + spec
    assert "dimensions_mm" in completed_data["cad_generator"]

    # Wiring uses BOM
    assert len(completed_data["wiring_generator"]["connections"]) == 2

    # Firmware uses BOM + wiring + spec
    assert completed_data["firmware_generator"]["platform"] == "esp32_arduino"
    assert len(completed_data["firmware_generator"]["files"]) == 2

    # Assembly uses everything
    assert len(completed_data["assembly_generator"]["steps"]) == 4
    assert completed_data["assembly_generator"]["difficulty"] == "beginner"


# ---------------------------------------------------------------------------
# Integration: project storage saves and loads correctly
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_project_store_save_and_load(mock_llm, mock_parts_db, tmp_store):
    """Run the pipeline, save results, and verify they load back."""
    orchestrator = Orchestrator(mock_llm, mock_parts_db)

    results = {}
    async for event in orchestrator.run("CO2 monitor", "store-001"):
        if event.status == "completed" and event.data and event.stage != "complete":
            results[event.stage] = event.data

    await tmp_store.save_project("store-001", results)

    loaded = await tmp_store.get_project("store-001")
    assert "interpreter" in loaded
    assert "parts_selector" in loaded
    assert "validator" in loaded
    assert "cad_generator" in loaded
    assert "wiring_generator" in loaded
    assert "firmware_generator" in loaded
    assert "assembly_generator" in loaded

    assert loaded["interpreter"]["name"] == "CO2 Monitor"
    assert loaded["parts_selector"]["board"]["part_mpn"] == "ESP32-DEVKITC-V4"


@pytest.mark.asyncio
async def test_project_store_creates_artifact_files(mock_llm, mock_parts_db, tmp_store):
    """Verify that individual artifact files are saved."""
    orchestrator = Orchestrator(mock_llm, mock_parts_db)

    results = {}
    async for event in orchestrator.run("CO2 monitor", "store-002"):
        if event.status == "completed" and event.data and event.stage != "complete":
            results[event.stage] = event.data

    await tmp_store.save_project("store-002", results)

    from pathlib import Path

    project_dir = Path(tmp_store.base_path) / "store-002"
    assert (project_dir / "manifest.json").exists()
    assert (project_dir / "bom.json").exists()
    assert (project_dir / "wiring.svg").exists()
    assert (project_dir / "wiring.json").exists()
    assert (project_dir / "firmware.json").exists()
    assert (project_dir / "firmware" / "src" / "main.cpp").exists()
    assert (project_dir / "firmware" / "platformio.ini").exists()
    assert (project_dir / "enclosure.json").exists()
    assert (project_dir / "assembly.json").exists()


@pytest.mark.asyncio
async def test_project_store_creates_zip(mock_llm, mock_parts_db, tmp_store):
    """Verify that a ZIP can be created from saved project files."""
    orchestrator = Orchestrator(mock_llm, mock_parts_db)

    results = {}
    async for event in orchestrator.run("CO2 monitor", "store-003"):
        if event.status == "completed" and event.data and event.stage != "complete":
            results[event.stage] = event.data

    await tmp_store.save_project("store-003", results)

    zip_bytes = await tmp_store.create_zip("store-003")
    assert len(zip_bytes) > 0

    # Verify ZIP contents
    zf = zipfile.ZipFile(io.BytesIO(zip_bytes))
    names = zf.namelist()
    assert "manifest.json" in names
    assert "bom.json" in names
    assert "wiring.svg" in names
    assert "assembly.json" in names

    # Verify JSON inside ZIP is valid
    manifest = json.loads(zf.read("manifest.json"))
    assert "interpreter" in manifest


@pytest.mark.asyncio
async def test_project_store_not_found(tmp_store):
    """Loading a non-existent project should raise FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        await tmp_store.get_project("nonexistent")


@pytest.mark.asyncio
async def test_project_store_zip_not_found(tmp_store):
    """Creating a ZIP for a non-existent project should raise FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        await tmp_store.create_zip("nonexistent")
