"""End-to-end integration tests for the full pipeline with 3 example projects.

Each test scenario runs the complete orchestrator pipeline (7 stages) using
mock LLM responses and a **real** PartsDB seeded with the 329 seed components.
The tests verify:

1. All 7 stage events are emitted (started + completed) plus the final complete.
2. All outputs are valid Pydantic models.
3. Data flows correctly between stages.
4. Project storage saves and loads correctly.
5. STL data is generated (bytes).
6. Wiring SVG is valid.
7. Firmware files are present.
"""

import pytest

from app.models.assembly import AssemblyGuide
from app.models.bom import BOM
from app.models.device_spec import DeviceSpec
from app.models.enclosure import EnclosureDesign
from app.models.firmware import FirmwareProject
from app.models.validation import ValidationReport
from app.models.wiring import WiringDiagram
from app.parts_db.db import PartsDB
from app.pipeline.orchestrator import Orchestrator, PipelineEvent
from app.storage.projects import ProjectStore
from tests.fixtures.mock_llm_responses import (
    ALL_PROJECT_RESPONSES,
    create_mock_llm,
)


# -----------------------------------------------------------------------
# Fixtures
# -----------------------------------------------------------------------


@pytest.fixture
async def real_parts_db(tmp_path):
    """A real PartsDB initialised with seed data in a temporary directory."""
    db_path = str(tmp_path / "parts.db")
    db = PartsDB(db_path=db_path)
    await db.initialize()
    await db.seed()
    return db


@pytest.fixture
def tmp_store(tmp_path):
    """A ProjectStore backed by a temporary directory."""
    return ProjectStore(base_path=str(tmp_path / "projects"))


# Stage names in pipeline execution order.
EXPECTED_STAGES = [
    "interpreter",
    "parts_selector",
    "validator",
    "cad_generator",
    "wiring_generator",
    "firmware_generator",
    "assembly_generator",
]

# Helper: descriptive IDs for parameterized tests
PROJECT_IDS = list(ALL_PROJECT_RESPONSES.keys())


async def _run_pipeline(responses_key: str, real_parts_db, project_id: str | None = None):
    """Run the full pipeline for a given project and return all events."""
    project_responses = ALL_PROJECT_RESPONSES[responses_key]
    llm = create_mock_llm(project_responses)
    pid = project_id or f"e2e-{responses_key}"
    orchestrator = Orchestrator(llm, real_parts_db)

    events: list[PipelineEvent] = []
    async for event in orchestrator.run(f"build a {responses_key}", pid):
        events.append(event)
    return events, llm


def _completed_data(events: list[PipelineEvent]) -> dict[str, dict]:
    """Extract stage -> data mapping from completed events."""
    return {
        e.stage: e.data
        for e in events
        if e.status == "completed" and e.stage != "complete"
    }


# -----------------------------------------------------------------------
# 1. All 7 stages emit started + completed + final complete
# -----------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("project_key", PROJECT_IDS)
async def test_full_pipeline_produces_all_stage_events(project_key, real_parts_db):
    """Each project should produce started+completed for every stage and a final complete."""
    events, _ = await _run_pipeline(project_key, real_parts_db)

    for stage in EXPECTED_STAGES:
        started = [e for e in events if e.stage == stage and e.status == "started"]
        completed = [e for e in events if e.stage == stage and e.status == "completed"]
        assert len(started) == 1, f"{project_key}/{stage}: missing started event"
        assert len(completed) == 1, f"{project_key}/{stage}: missing completed event"

    final = [e for e in events if e.stage == "complete"]
    assert len(final) == 1
    assert final[0].data["project_id"] == f"e2e-{project_key}"


@pytest.mark.asyncio
@pytest.mark.parametrize("project_key", PROJECT_IDS)
async def test_event_count(project_key, real_parts_db):
    """7 stages * 2 (started + completed) + 1 complete = 15 events."""
    events, _ = await _run_pipeline(project_key, real_parts_db)
    assert len(events) == 15, f"{project_key}: expected 15 events, got {len(events)}"


# -----------------------------------------------------------------------
# 2. All outputs are valid Pydantic models
# -----------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("project_key", PROJECT_IDS)
async def test_outputs_are_valid_pydantic_models(project_key, real_parts_db):
    """Verify each stage output can be parsed into its Pydantic model."""
    events, _ = await _run_pipeline(project_key, real_parts_db)
    data = _completed_data(events)

    # DeviceSpec
    spec = DeviceSpec(**data["interpreter"])
    assert spec.name, "DeviceSpec name should not be empty"

    # BOM
    bom = BOM(**data["parts_selector"])
    assert bom.board.part_mpn, "BOM board should have a part MPN"

    # ValidationReport
    report = ValidationReport(**data["validator"])
    assert isinstance(report.checks, list)

    # EnclosureDesign (stl_data is stripped from SSE event)
    enclosure = EnclosureDesign(**data["cad_generator"])
    assert len(enclosure.dimensions_mm) == 3

    # WiringDiagram
    wiring = WiringDiagram(**data["wiring_generator"])
    assert isinstance(wiring.connections, list)

    # FirmwareProject
    firmware = FirmwareProject(**data["firmware_generator"])
    assert len(firmware.files) >= 1

    # AssemblyGuide
    assembly = AssemblyGuide(**data["assembly_generator"])
    assert len(assembly.steps) >= 1


# -----------------------------------------------------------------------
# 3. Data flows correctly between stages
# -----------------------------------------------------------------------


@pytest.mark.asyncio
async def test_co2_monitor_data_flow(real_parts_db):
    """CO2 Monitor: verify data flows correctly across stages."""
    events, _ = await _run_pipeline("co2_monitor", real_parts_db)
    data = _completed_data(events)

    # Interpreter -> DeviceSpec
    assert data["interpreter"]["name"] == "Portable CO2 Monitor"
    assert data["interpreter"]["category"] == "handheld"
    assert data["interpreter"]["platform_preference"] == "esp32"
    sensor_types = [s["type"] for s in data["interpreter"]["requirements"]["sensors"]]
    assert "co2" in sensor_types

    # PartsSelector -> BOM
    assert data["parts_selector"]["board"]["part_mpn"] == "ESP32-DEVKITC-V4"
    component_mpns = [c["part_mpn"] for c in data["parts_selector"]["components"]]
    assert "MH-Z19B" in component_mpns
    assert "SSD1306-096" in component_mpns
    assert "ACTIVE-BUZZER-5V" in component_mpns

    # Validator
    assert "checks" in data["validator"]
    assert "passed" in data["validator"]

    # Wiring -> connections reference parts from the BOM
    assert len(data["wiring_generator"]["connections"]) >= 4

    # Firmware -> ESP32 Arduino
    assert data["firmware_generator"]["platform"] == "esp32_arduino"
    file_paths = [f["path"] for f in data["firmware_generator"]["files"]]
    assert "src/main.cpp" in file_paths
    assert "platformio.ini" in file_paths

    # Assembly -> 5 steps
    assert len(data["assembly_generator"]["steps"]) == 5
    assert data["assembly_generator"]["difficulty"] == "intermediate"


@pytest.mark.asyncio
async def test_weather_station_data_flow(real_parts_db):
    """Weather Station: verify data flows correctly across stages."""
    events, _ = await _run_pipeline("weather_station", real_parts_db)
    data = _completed_data(events)

    # Interpreter -> desk / pico
    assert data["interpreter"]["name"] == "Desktop Weather Station"
    assert data["interpreter"]["category"] == "desk"
    assert data["interpreter"]["platform_preference"] == "pico"

    # PartsSelector -> Pico W board
    assert data["parts_selector"]["board"]["part_mpn"] == "PICO-W"
    component_mpns = [c["part_mpn"] for c in data["parts_selector"]["components"]]
    assert "BME280" in component_mpns

    # Firmware -> MicroPython
    assert data["firmware_generator"]["platform"] == "pico_micropython"
    file_paths = [f["path"] for f in data["firmware_generator"]["files"]]
    assert "main.py" in file_paths

    # Assembly -> 4 steps, beginner
    assert len(data["assembly_generator"]["steps"]) == 4
    assert data["assembly_generator"]["difficulty"] == "beginner"


@pytest.mark.asyncio
async def test_smart_doorbell_data_flow(real_parts_db):
    """Smart Doorbell: verify data flows correctly across stages."""
    events, _ = await _run_pipeline("smart_doorbell", real_parts_db)
    data = _completed_data(events)

    # Interpreter -> wall_mount / esp32 / wifi
    assert data["interpreter"]["name"] == "Smart Doorbell"
    assert data["interpreter"]["category"] == "wall_mount"
    assert "wifi" in data["interpreter"]["requirements"]["connectivity"]

    # PartsSelector -> ESP32 board with doorbell components
    assert data["parts_selector"]["board"]["part_mpn"] == "ESP32-DEVKITC-V4"
    component_mpns = [c["part_mpn"] for c in data["parts_selector"]["components"]]
    assert "PUSH-BTN-PANEL-16MM" in component_mpns
    assert "PIEZO-BUZZER-5V" in component_mpns
    assert "WS2812B-RING-12" in component_mpns

    # Firmware -> ESP32 Arduino with WiFi
    assert data["firmware_generator"]["platform"] == "esp32_arduino"
    main_file = next(
        f for f in data["firmware_generator"]["files"] if f["path"] == "src/main.cpp"
    )
    assert "WiFi" in main_file["content"]

    # Assembly -> 6 steps, intermediate
    assert len(data["assembly_generator"]["steps"]) == 6
    assert data["assembly_generator"]["difficulty"] == "intermediate"


# -----------------------------------------------------------------------
# 4. Project storage saves and loads correctly
# -----------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("project_key", PROJECT_IDS)
async def test_project_storage_save_and_load(project_key, real_parts_db, tmp_store):
    """Save pipeline results to the project store and load them back."""
    events, _ = await _run_pipeline(project_key, real_parts_db, project_id=f"store-{project_key}")
    results = _completed_data(events)

    await tmp_store.save_project(f"store-{project_key}", results)
    loaded = await tmp_store.get_project(f"store-{project_key}")

    for stage in EXPECTED_STAGES:
        assert stage in loaded, f"{project_key}: stage '{stage}' missing after load"

    # Spot-check that data survives the round-trip
    assert loaded["interpreter"]["name"] == results["interpreter"]["name"]
    assert loaded["parts_selector"]["board"]["part_mpn"] == results["parts_selector"]["board"]["part_mpn"]


@pytest.mark.asyncio
@pytest.mark.parametrize("project_key", PROJECT_IDS)
async def test_project_storage_artifact_files(project_key, real_parts_db, tmp_store):
    """Verify individual artifact files are created on disk."""
    from pathlib import Path

    pid = f"artifacts-{project_key}"
    events, _ = await _run_pipeline(project_key, real_parts_db, project_id=pid)
    results = _completed_data(events)

    await tmp_store.save_project(pid, results)

    project_dir = Path(tmp_store.base_path) / pid
    assert (project_dir / "manifest.json").exists()
    assert (project_dir / "bom.json").exists()
    assert (project_dir / "wiring.svg").exists()
    assert (project_dir / "wiring.json").exists()
    assert (project_dir / "firmware.json").exists()
    assert (project_dir / "enclosure.json").exists()
    assert (project_dir / "assembly.json").exists()

    # Firmware source files should be extracted
    firmware_files = results["firmware_generator"]["files"]
    for fw_file in firmware_files:
        assert (project_dir / "firmware" / fw_file["path"]).exists(), (
            f"{project_key}: firmware file '{fw_file['path']}' not found on disk"
        )


# -----------------------------------------------------------------------
# 5. STL data is generated (bytes)
# -----------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("project_key", PROJECT_IDS)
async def test_stl_data_is_generated(project_key, real_parts_db):
    """The CAD generator should produce non-empty STL binary data.

    Note: the SSE event strips ``stl_data``, so we reconstruct the enclosure
    from the BOM and spec directly to verify STL generation.
    """
    from app.pipeline.cad_generator import CADGenerator

    events, _ = await _run_pipeline(project_key, real_parts_db)
    data = _completed_data(events)

    spec = DeviceSpec(**data["interpreter"])
    bom = BOM(**data["parts_selector"])

    cad = CADGenerator()
    enclosure = await cad.run(bom, spec)

    assert enclosure.stl_data is not None, f"{project_key}: STL data is None"
    assert len(enclosure.stl_data) > 0, f"{project_key}: STL data is empty"
    assert isinstance(enclosure.stl_data, bytes), f"{project_key}: STL data should be bytes"
    assert enclosure.stl_path == "enclosure.stl"


# -----------------------------------------------------------------------
# 6. Wiring SVG is valid
# -----------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("project_key", PROJECT_IDS)
async def test_wiring_svg_is_valid(project_key, real_parts_db):
    """The wiring generator should produce valid SVG content."""
    events, _ = await _run_pipeline(project_key, real_parts_db)
    data = _completed_data(events)

    svg = data["wiring_generator"]["svg_content"]
    assert svg, f"{project_key}: SVG content is empty"
    assert svg.strip().startswith("<svg"), f"{project_key}: SVG should start with <svg"
    assert svg.strip().endswith("</svg>"), f"{project_key}: SVG should end with </svg>"
    assert "xmlns" in svg, f"{project_key}: SVG should have xmlns attribute"
    # Board name should appear in the SVG
    board_name = data["parts_selector"]["board"]["name"]
    assert board_name in svg, f"{project_key}: board name should appear in SVG"


# -----------------------------------------------------------------------
# 7. Firmware files are present
# -----------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("project_key", PROJECT_IDS)
async def test_firmware_files_present(project_key, real_parts_db):
    """The firmware generator should produce at least one source file."""
    events, _ = await _run_pipeline(project_key, real_parts_db)
    data = _completed_data(events)

    firmware = FirmwareProject(**data["firmware_generator"])
    assert len(firmware.files) >= 1, f"{project_key}: should have at least 1 firmware file"

    for fw_file in firmware.files:
        assert fw_file.path, f"{project_key}: firmware file path should not be empty"
        assert fw_file.content, f"{project_key}: firmware file content should not be empty"

    assert firmware.build_instructions, f"{project_key}: build instructions should not be empty"


@pytest.mark.asyncio
async def test_co2_monitor_firmware_is_arduino(real_parts_db):
    """CO2 Monitor firmware should be ESP32 Arduino with specific files."""
    events, _ = await _run_pipeline("co2_monitor", real_parts_db)
    data = _completed_data(events)

    firmware = FirmwareProject(**data["firmware_generator"])
    assert firmware.platform == "esp32_arduino"

    paths = [f.path for f in firmware.files]
    assert "src/main.cpp" in paths
    assert "platformio.ini" in paths

    main_cpp = next(f for f in firmware.files if f.path == "src/main.cpp")
    assert "#include" in main_cpp.content
    assert "void setup()" in main_cpp.content


@pytest.mark.asyncio
async def test_weather_station_firmware_is_micropython(real_parts_db):
    """Weather Station firmware should be Pico MicroPython with main.py."""
    events, _ = await _run_pipeline("weather_station", real_parts_db)
    data = _completed_data(events)

    firmware = FirmwareProject(**data["firmware_generator"])
    assert firmware.platform == "pico_micropython"

    paths = [f.path for f in firmware.files]
    assert "main.py" in paths

    main_py = next(f for f in firmware.files if f.path == "main.py")
    assert "from machine" in main_py.content


@pytest.mark.asyncio
async def test_smart_doorbell_firmware_has_wifi(real_parts_db):
    """Smart Doorbell firmware should include WiFi code."""
    events, _ = await _run_pipeline("smart_doorbell", real_parts_db)
    data = _completed_data(events)

    firmware = FirmwareProject(**data["firmware_generator"])
    assert firmware.platform == "esp32_arduino"

    main_cpp = next(f for f in firmware.files if f.path == "src/main.cpp")
    assert "WiFi" in main_cpp.content
    assert "HTTPClient" in main_cpp.content


# -----------------------------------------------------------------------
# Bonus: validation checks run correctly with real PartsDB
# -----------------------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("project_key", PROJECT_IDS)
async def test_validation_runs_all_checks(project_key, real_parts_db):
    """The validator should run all 5 standard checks using real seed parts data."""
    events, _ = await _run_pipeline(project_key, real_parts_db)
    data = _completed_data(events)

    report = ValidationReport(**data["validator"])

    expected_check_names = {
        "power_budget",
        "voltage_compatibility",
        "pin_availability",
        "interface_compatibility",
        "budget",
    }
    actual_check_names = {c.name for c in report.checks}
    assert expected_check_names == actual_check_names, (
        f"{project_key}: expected checks {expected_check_names}, got {actual_check_names}"
    )

    # Every check should have a non-empty details string
    for check in report.checks:
        assert check.details, f"{project_key}/{check.name}: details should not be empty"

    # Voltage compatibility, pin availability, and interface checks should pass
    # (Power budget may legitimately fail for battery-powered designs with
    # high-current components in the seed data; budget may be a warning.)
    for check_name in ("voltage_compatibility", "pin_availability", "interface_compatibility"):
        check = next(c for c in report.checks if c.name == check_name)
        assert check.passed, (
            f"{project_key}/validation/{check_name}: "
            f"expected pass, got fail -- {check.details}"
        )


@pytest.mark.asyncio
@pytest.mark.parametrize("project_key", PROJECT_IDS)
async def test_enclosure_has_features(project_key, real_parts_db):
    """The enclosure design should include relevant features for each project."""
    events, _ = await _run_pipeline(project_key, real_parts_db)
    data = _completed_data(events)

    enclosure = EnclosureDesign(**data["cad_generator"])
    assert len(enclosure.dimensions_mm) == 3
    assert all(d > 0 for d in enclosure.dimensions_mm), "All dimensions should be > 0"
    assert len(enclosure.component_positions) > 0, "Should have component positions"


@pytest.mark.asyncio
@pytest.mark.parametrize("project_key", PROJECT_IDS)
async def test_bom_total_cost_is_positive(project_key, real_parts_db):
    """The BOM should have a positive total cost."""
    events, _ = await _run_pipeline(project_key, real_parts_db)
    data = _completed_data(events)

    bom = BOM(**data["parts_selector"])
    assert bom.total_cost > 0, f"{project_key}: BOM total cost should be > 0"


@pytest.mark.asyncio
@pytest.mark.parametrize("project_key", PROJECT_IDS)
async def test_llm_called_exactly_5_times(project_key, real_parts_db):
    """The LLM generate_structured should be called exactly 5 times (stages 1,2,5,6,7)."""
    _, llm = await _run_pipeline(project_key, real_parts_db)
    assert llm.generate_structured.call_count == 5, (
        f"{project_key}: expected 5 LLM calls, got {llm.generate_structured.call_count}"
    )
