"""Integration tests for the refinement flow."""

import pytest
from unittest.mock import AsyncMock

from app.pipeline.orchestrator import Orchestrator, PipelineEvent
from app.storage.projects import ProjectStore


# ---------------------------------------------------------------------------
# Shared mock LLM responses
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

REFINED_INTERPRETER_RESPONSE = {
    "name": "CO2 Monitor Pro",
    "description": "Portable CO2 monitor with TFT display and LED alerts",
    "category": "handheld",
    "platform_preference": "esp32",
    "requirements": {
        "sensors": [{"type": "co2", "range": "400-5000ppm"}],
        "display": {"type": "tft", "size": "1.8"},
        "connectivity": ["wifi", "bluetooth"],
        "power": "battery",
        "ui_elements": ["buzzer", "button", "neopixel"],
    },
    "constraints": {"indoor_outdoor": "indoor", "budget_usd": 50},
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
    ],
    "pin_assignments": [
        {"board_pin": "GPIO21", "connected_to": "SCD40", "function": "I2C SDA"},
    ],
    "buses": [{"type": "i2c", "devices": ["SCD40", "SSD1306"]}],
}

FIRMWARE_RESPONSE = {
    "files": [
        {
            "path": "src/main.cpp",
            "content": '#include <Arduino.h>\nvoid setup() {}\nvoid loop() {}',
        },
        {
            "path": "platformio.ini",
            "content": "[env:esp32dev]\nplatform = espressif32\nboard = esp32dev",
        },
    ],
    "dependencies": [{"name": "Sensirion I2C SCD4x", "version": "0.4.0"}],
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
    ],
    "tools_needed": ["Breadboard"],
    "estimated_time_minutes": 20,
    "difficulty": "beginner",
}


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
# Tests: Orchestrator.refine()
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_refine_returns_all_stage_events(mock_parts_db):
    """Refine should yield started+completed for all 7 stages plus a final complete."""
    llm = AsyncMock()
    llm.generate_structured.side_effect = [
        REFINED_INTERPRETER_RESPONSE,
        PARTS_SELECTOR_RESPONSE,
        WIRING_RESPONSE,
        FIRMWARE_RESPONSE,
        ASSEMBLY_RESPONSE,
    ]

    orchestrator = Orchestrator(llm, mock_parts_db)

    events: list[PipelineEvent] = []
    async for event in orchestrator.refine(
        "build a CO2 monitor", "use a TFT display instead", "refine-001"
    ):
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

    # Final complete event
    final = [e for e in events if e.stage == "complete"]
    assert len(final) == 1
    assert final[0].data["project_id"] == "refine-001"


@pytest.mark.asyncio
async def test_refine_passes_combined_prompt_to_interpreter(mock_parts_db):
    """The interpreter should receive the original prompt + refinement instruction."""
    llm = AsyncMock()
    llm.generate_structured.side_effect = [
        REFINED_INTERPRETER_RESPONSE,
        PARTS_SELECTOR_RESPONSE,
        WIRING_RESPONSE,
        FIRMWARE_RESPONSE,
        ASSEMBLY_RESPONSE,
    ]

    orchestrator = Orchestrator(llm, mock_parts_db)

    events = []
    async for event in orchestrator.refine(
        "build a CO2 monitor", "use a TFT display instead", "refine-002"
    ):
        events.append(event)

    # The first LLM call (interpreter) should contain both original + refinement
    first_call = llm.generate_structured.call_args_list[0]
    prompt_arg = first_call.kwargs.get("prompt", first_call.args[0] if first_call.args else "")
    # The prompt is passed through Interpreter.run which prefixes "User wants to build: "
    # So we check the generate_structured call contains the combined prompt
    assert "Refinement: use a TFT display instead" in prompt_arg


@pytest.mark.asyncio
async def test_refine_uses_updated_spec_data(mock_parts_db):
    """Refined interpreter output should flow into subsequent stages."""
    llm = AsyncMock()
    llm.generate_structured.side_effect = [
        REFINED_INTERPRETER_RESPONSE,
        PARTS_SELECTOR_RESPONSE,
        WIRING_RESPONSE,
        FIRMWARE_RESPONSE,
        ASSEMBLY_RESPONSE,
    ]

    orchestrator = Orchestrator(llm, mock_parts_db)

    completed_data = {}
    async for event in orchestrator.refine(
        "build a CO2 monitor", "use a TFT display", "refine-003"
    ):
        if event.status == "completed" and event.stage != "complete":
            completed_data[event.stage] = event.data

    # The refined interpreter should produce the updated spec
    assert completed_data["interpreter"]["name"] == "CO2 Monitor Pro"
    assert completed_data["interpreter"]["requirements"]["display"]["type"] == "tft"

    # All downstream stages should still produce output
    assert "parts_selector" in completed_data
    assert "validator" in completed_data
    assert "cad_generator" in completed_data
    assert "wiring_generator" in completed_data
    assert "firmware_generator" in completed_data
    assert "assembly_generator" in completed_data


@pytest.mark.asyncio
async def test_refine_overwrites_results_in_storage(mock_parts_db, tmp_store):
    """Refinement should overwrite previous project results on disk."""
    # First run: original pipeline
    llm_original = AsyncMock()
    llm_original.generate_structured.side_effect = [
        INTERPRETER_RESPONSE,
        PARTS_SELECTOR_RESPONSE,
        WIRING_RESPONSE,
        FIRMWARE_RESPONSE,
        ASSEMBLY_RESPONSE,
    ]

    orchestrator1 = Orchestrator(llm_original, mock_parts_db)
    results1 = {}
    async for event in orchestrator1.run("build a CO2 monitor", "refine-store-001"):
        if event.status == "completed" and event.data and event.stage != "complete":
            results1[event.stage] = event.data

    await tmp_store.save_project("refine-store-001", results1)

    loaded1 = await tmp_store.get_project("refine-store-001")
    assert loaded1["interpreter"]["name"] == "CO2 Monitor"

    # Second run: refinement pipeline (overwrites)
    llm_refined = AsyncMock()
    llm_refined.generate_structured.side_effect = [
        REFINED_INTERPRETER_RESPONSE,
        PARTS_SELECTOR_RESPONSE,
        WIRING_RESPONSE,
        FIRMWARE_RESPONSE,
        ASSEMBLY_RESPONSE,
    ]

    orchestrator2 = Orchestrator(llm_refined, mock_parts_db)
    results2 = {}
    async for event in orchestrator2.refine(
        "build a CO2 monitor", "use a TFT display", "refine-store-001"
    ):
        if event.status == "completed" and event.data and event.stage != "complete":
            results2[event.stage] = event.data

    await tmp_store.save_project("refine-store-001", results2)

    loaded2 = await tmp_store.get_project("refine-store-001")
    assert loaded2["interpreter"]["name"] == "CO2 Monitor Pro"
    assert loaded2["interpreter"]["requirements"]["display"]["type"] == "tft"


@pytest.mark.asyncio
async def test_refine_error_in_interpreter_stops_pipeline(mock_parts_db):
    """If the interpreter fails during refinement, pipeline should stop."""
    llm = AsyncMock()
    llm.generate_structured.side_effect = ValueError("LLM is down")

    orchestrator = Orchestrator(llm, mock_parts_db)

    events: list[PipelineEvent] = []
    async for event in orchestrator.refine(
        "build a CO2 monitor", "make it bigger", "refine-err-001"
    ):
        events.append(event)

    assert events[0].stage == "interpreter"
    assert events[0].status == "started"
    assert events[1].stage == "interpreter"
    assert events[1].status == "error"
    assert "LLM is down" in events[1].error

    # No further stages should have run
    assert len(events) == 2


@pytest.mark.asyncio
async def test_refine_event_count(mock_parts_db):
    """Full successful refine should yield 15 events (7 stages * 2 + 1 complete)."""
    llm = AsyncMock()
    llm.generate_structured.side_effect = [
        REFINED_INTERPRETER_RESPONSE,
        PARTS_SELECTOR_RESPONSE,
        WIRING_RESPONSE,
        FIRMWARE_RESPONSE,
        ASSEMBLY_RESPONSE,
    ]

    orchestrator = Orchestrator(llm, mock_parts_db)

    events = []
    async for event in orchestrator.refine(
        "build a CO2 monitor", "add bluetooth", "refine-count"
    ):
        events.append(event)

    assert len(events) == 15
