import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from dataclasses import asdict

from app.pipeline.orchestrator import Orchestrator, PipelineEvent


# ---------------------------------------------------------------------------
# Fixtures: mock LLM responses for every stage that uses the LLM
# ---------------------------------------------------------------------------

INTERPRETER_RESPONSE = {
    "name": "Weather Station",
    "description": "Desktop weather monitor",
    "category": "desk",
    "platform_preference": "esp32",
    "requirements": {
        "sensors": [{"type": "temperature"}],
        "display": {"type": "oled", "size": "0.96"},
        "connectivity": ["wifi"],
        "power": "usb",
        "ui_elements": ["button"],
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
            "part_mpn": "BME280",
            "name": "BME280 Sensor",
            "quantity": 1,
            "unit_price": 5,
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
    "power": [],
    "mechanical": [],
}

WIRING_RESPONSE = {
    "connections": [
        {
            "from_part": "ESP32",
            "from_pin": "GPIO21",
            "to_part": "BME280",
            "to_pin": "SDA",
            "signal_type": "i2c_sda",
        },
    ],
    "pin_assignments": [
        {
            "board_pin": "GPIO21",
            "connected_to": "BME280",
            "function": "I2C SDA",
        },
    ],
    "buses": [{"type": "i2c", "devices": ["BME280"]}],
}

FIRMWARE_RESPONSE = {
    "files": [
        {
            "path": "src/main.cpp",
            "content": "#include <Arduino.h>\nvoid setup() {}\nvoid loop() {}",
        },
        {
            "path": "platformio.ini",
            "content": "[env:esp32dev]\nplatform = espressif32",
        },
    ],
    "dependencies": [{"name": "Adafruit BME280", "version": "2.2.2"}],
    "build_instructions": "pio run -t upload",
}

ASSEMBLY_RESPONSE = {
    "steps": [
        {
            "order": 1,
            "title": "Mount board",
            "description": "Secure the ESP32",
            "parts_needed": ["ESP32"],
            "tip": "Use standoffs",
        },
    ],
    "tools_needed": ["Screwdriver"],
    "estimated_time_minutes": 20,
    "difficulty": "beginner",
}


def _make_llm_mock():
    """Create a mock LLM that returns different responses for each stage.

    The orchestrator calls generate_structured for stages 1, 2, 5, 6, 7
    (interpreter, parts_selector, wiring, firmware, assembly).
    We use side_effect to return responses in order.
    """
    llm = AsyncMock()
    llm.generate_structured.side_effect = [
        INTERPRETER_RESPONSE,
        PARTS_SELECTOR_RESPONSE,
        WIRING_RESPONSE,
        FIRMWARE_RESPONSE,
        ASSEMBLY_RESPONSE,
    ]
    return llm


def _make_parts_db_mock():
    db = AsyncMock()
    db.get_summary.return_value = "- ESP32-DEVKITC-V4: ESP32 DevKit"
    db.get_by_mpn.return_value = None
    return db


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_all_stages_emit_started_and_completed():
    """All 7 stages should emit a started and completed event, plus a final complete event."""
    llm = _make_llm_mock()
    db = _make_parts_db_mock()
    orchestrator = Orchestrator(llm, db)

    events: list[PipelineEvent] = []
    async for event in orchestrator.run("build a weather station", "test-project-1"):
        events.append(event)

    stage_names = [
        "interpreter",
        "parts_selector",
        "validator",
        "cad_generator",
        "wiring_generator",
        "firmware_generator",
        "assembly_generator",
    ]

    # Each stage should have a started + completed pair
    for stage in stage_names:
        stage_events = [e for e in events if e.stage == stage]
        statuses = [e.status for e in stage_events]
        assert "started" in statuses, f"{stage} missing 'started' event"
        assert "completed" in statuses, f"{stage} missing 'completed' event"

    # Final complete event
    complete_events = [e for e in events if e.stage == "complete"]
    assert len(complete_events) == 1
    assert complete_events[0].data["project_id"] == "test-project-1"


@pytest.mark.asyncio
async def test_completed_events_contain_data():
    """Completed events should include stage output data."""
    llm = _make_llm_mock()
    db = _make_parts_db_mock()
    orchestrator = Orchestrator(llm, db)

    events: list[PipelineEvent] = []
    async for event in orchestrator.run("build something", "proj-2"):
        events.append(event)

    completed = {e.stage: e for e in events if e.status == "completed" and e.stage != "complete"}

    # Interpreter returns a DeviceSpec
    assert completed["interpreter"].data["name"] == "Weather Station"

    # Parts selector returns a BOM
    assert completed["parts_selector"].data["board"]["part_mpn"] == "ESP32-DEVKITC-V4"

    # Validator returns a ValidationReport
    assert "checks" in completed["validator"].data

    # CAD generator returns an EnclosureDesign (without stl_data)
    assert "dimensions_mm" in completed["cad_generator"].data
    assert "stl_data" not in completed["cad_generator"].data

    # Wiring generator
    assert len(completed["wiring_generator"].data["connections"]) >= 1

    # Firmware generator
    assert len(completed["firmware_generator"].data["files"]) == 2

    # Assembly generator
    assert len(completed["assembly_generator"].data["steps"]) == 1


@pytest.mark.asyncio
async def test_error_in_interpreter_stops_pipeline():
    """If the interpreter fails, the pipeline should stop and emit an error event."""
    llm = AsyncMock()
    llm.generate_structured.side_effect = ValueError("LLM is down")
    db = _make_parts_db_mock()
    orchestrator = Orchestrator(llm, db)

    events: list[PipelineEvent] = []
    async for event in orchestrator.run("broken prompt", "proj-err"):
        events.append(event)

    assert events[0].stage == "interpreter"
    assert events[0].status == "started"
    assert events[1].stage == "interpreter"
    assert events[1].status == "error"
    assert "LLM is down" in events[1].error

    # No further stages should have run
    stages_after = [e.stage for e in events[2:]]
    assert len(stages_after) == 0


@pytest.mark.asyncio
async def test_error_in_parts_selector_stops_pipeline():
    """If stage 2 fails, stages 3-7 should not run."""
    llm = AsyncMock()
    # Stage 1 succeeds, stage 2 fails
    llm.generate_structured.side_effect = [
        INTERPRETER_RESPONSE,
        RuntimeError("DB timeout"),
    ]
    db = _make_parts_db_mock()
    orchestrator = Orchestrator(llm, db)

    events: list[PipelineEvent] = []
    async for event in orchestrator.run("test", "proj-err-2"):
        events.append(event)

    stages = [e.stage for e in events]
    assert "interpreter" in stages
    assert "parts_selector" in stages
    # Should NOT have validator or later stages
    assert "validator" not in stages
    assert "cad_generator" not in stages

    error_event = [e for e in events if e.status == "error"][0]
    assert error_event.stage == "parts_selector"
    assert "DB timeout" in error_event.error


@pytest.mark.asyncio
async def test_error_in_middle_stage_stops_pipeline():
    """If the wiring generator (stage 5) fails, firmware and assembly should not run."""
    llm = AsyncMock()
    # Stages 1, 2 succeed via LLM; stage 5 (wiring) fails
    llm.generate_structured.side_effect = [
        INTERPRETER_RESPONSE,
        PARTS_SELECTOR_RESPONSE,
        # Stage 3 (validator) doesn't use LLM
        # Stage 4 (CAD) doesn't use LLM
        RuntimeError("Wiring failed"),  # Stage 5 wiring
    ]
    db = _make_parts_db_mock()
    orchestrator = Orchestrator(llm, db)

    events: list[PipelineEvent] = []
    async for event in orchestrator.run("test", "proj-err-3"):
        events.append(event)

    stages = [e.stage for e in events]
    assert "wiring_generator" in stages
    assert "firmware_generator" not in stages
    assert "assembly_generator" not in stages

    error_event = [e for e in events if e.status == "error"][0]
    assert error_event.stage == "wiring_generator"


@pytest.mark.asyncio
async def test_event_count():
    """Full successful run should yield 2 events per stage (started + completed) + 1 complete = 15."""
    llm = _make_llm_mock()
    db = _make_parts_db_mock()
    orchestrator = Orchestrator(llm, db)

    events = []
    async for event in orchestrator.run("test", "proj-count"):
        events.append(event)

    # 7 stages * 2 (started + completed) + 1 complete = 15
    assert len(events) == 15


@pytest.mark.asyncio
async def test_pipeline_event_dataclass():
    """PipelineEvent should be a proper dataclass with expected fields."""
    event = PipelineEvent(stage="test", status="started")
    assert event.stage == "test"
    assert event.status == "started"
    assert event.data is None
    assert event.error is None

    event_with_data = PipelineEvent(stage="test", status="completed", data={"key": "value"})
    assert event_with_data.data == {"key": "value"}

    event_with_error = PipelineEvent(stage="test", status="error", error="boom")
    assert event_with_error.error == "boom"
