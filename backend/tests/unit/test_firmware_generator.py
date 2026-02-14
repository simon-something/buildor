import pytest
from unittest.mock import AsyncMock
from app.pipeline.firmware_generator import FirmwareGenerator
from app.models.bom import BOM, BOMEntry
from app.models.wiring import WiringDiagram, PinAssignment
from app.models.device_spec import DeviceSpec, Requirements, DisplayReq
from app.models.firmware import FirmwareProject


@pytest.fixture
def mock_llm():
    llm = AsyncMock()
    llm.generate_structured.return_value = {
        "files": [
            {"path": "src/main.cpp", "content": "#include <Arduino.h>\nvoid setup() {}\nvoid loop() {}"},
            {"path": "platformio.ini", "content": "[env:esp32dev]\nplatform = espressif32"},
        ],
        "dependencies": [{"name": "Adafruit BME280 Library", "version": "2.2.2"}],
        "build_instructions": "Upload via PlatformIO: pio run -t upload",
    }
    return llm


@pytest.fixture
def sample_bom():
    return BOM(
        board=BOMEntry(part_mpn="ESP32-DEVKITC-V4", name="ESP32 DevKit", quantity=1, unit_price=10, category="board"),
        components=[BOMEntry(part_mpn="BME280", name="BME280", quantity=1, unit_price=5, category="sensor")],
    )


@pytest.fixture
def sample_wiring():
    return WiringDiagram(
        connections=[],
        pin_assignments=[
            PinAssignment(board_pin="GPIO21", connected_to="BME280", function="I2C SDA"),
            PinAssignment(board_pin="GPIO22", connected_to="BME280", function="I2C SCL"),
        ],
    )


@pytest.fixture
def sample_spec():
    return DeviceSpec(
        name="Weather Station",
        description="Indoor weather monitor",
        platform_preference="esp32",
        requirements=Requirements(
            sensors=[],
            display=DisplayReq(type="oled", size="0.96"),
            connectivity=["wifi"],
        ),
    )


@pytest.mark.asyncio
async def test_generates_esp32_firmware(mock_llm, sample_bom, sample_wiring, sample_spec):
    gen = FirmwareGenerator(mock_llm)
    result = await gen.run(sample_bom, sample_wiring, sample_spec)
    assert isinstance(result, FirmwareProject)
    assert result.platform == "esp32_arduino"
    assert len(result.files) == 2
    assert result.files[0].path == "src/main.cpp"


@pytest.mark.asyncio
async def test_generates_pico_firmware(mock_llm, sample_bom, sample_wiring, sample_spec):
    mock_llm.generate_structured.return_value = {
        "files": [{"path": "main.py", "content": "import machine"}],
        "dependencies": [],
        "build_instructions": "Copy to Pico via USB",
    }
    sample_spec.platform_preference = "pico"
    gen = FirmwareGenerator(mock_llm)
    result = await gen.run(sample_bom, sample_wiring, sample_spec)
    assert result.platform == "pico_micropython"


@pytest.mark.asyncio
async def test_auto_detect_platform_from_board(mock_llm, sample_wiring, sample_spec):
    sample_spec.platform_preference = "auto"
    pico_bom = BOM(
        board=BOMEntry(part_mpn="PICO-W", name="Pico W", quantity=1, unit_price=6, category="board"),
        components=[],
    )
    gen = FirmwareGenerator(mock_llm)
    result = await gen.run(pico_bom, sample_wiring, sample_spec)
    assert result.platform == "pico_micropython"


@pytest.mark.asyncio
async def test_includes_dependencies(mock_llm, sample_bom, sample_wiring, sample_spec):
    gen = FirmwareGenerator(mock_llm)
    result = await gen.run(sample_bom, sample_wiring, sample_spec)
    assert len(result.dependencies) == 1
    assert result.dependencies[0].name == "Adafruit BME280 Library"


@pytest.mark.asyncio
async def test_includes_build_instructions(mock_llm, sample_bom, sample_wiring, sample_spec):
    gen = FirmwareGenerator(mock_llm)
    result = await gen.run(sample_bom, sample_wiring, sample_spec)
    assert "PlatformIO" in result.build_instructions
