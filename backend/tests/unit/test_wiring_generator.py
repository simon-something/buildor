import pytest
from unittest.mock import AsyncMock
from app.pipeline.wiring_generator import WiringGenerator
from app.models.bom import BOM, BOMEntry
from app.models.wiring import WiringDiagram


@pytest.fixture
def mock_llm():
    llm = AsyncMock()
    llm.generate_structured.return_value = {
        "connections": [
            {"from_part": "ESP32", "from_pin": "GPIO21", "to_part": "BME280", "to_pin": "SDA", "signal_type": "i2c_sda"},
            {"from_part": "ESP32", "from_pin": "GPIO22", "to_part": "BME280", "to_pin": "SCL", "signal_type": "i2c_scl"},
            {"from_part": "ESP32", "from_pin": "3V3", "to_part": "BME280", "to_pin": "VIN", "signal_type": "power"},
            {"from_part": "ESP32", "from_pin": "GND", "to_part": "BME280", "to_pin": "GND", "signal_type": "ground"},
            {"from_part": "ESP32", "from_pin": "GPIO21", "to_part": "SSD1306", "to_pin": "SDA", "signal_type": "i2c_sda"},
            {"from_part": "ESP32", "from_pin": "GPIO22", "to_part": "SSD1306", "to_pin": "SCL", "signal_type": "i2c_scl"},
        ],
        "pin_assignments": [
            {"board_pin": "GPIO21", "connected_to": "BME280, SSD1306", "function": "I2C SDA"},
            {"board_pin": "GPIO22", "connected_to": "BME280, SSD1306", "function": "I2C SCL"},
        ],
        "buses": [
            {"type": "i2c", "devices": ["BME280", "SSD1306"]},
        ],
    }
    return llm


@pytest.fixture
def sample_bom():
    return BOM(
        board=BOMEntry(part_mpn="ESP32-DEVKITC-V4", name="ESP32", quantity=1, unit_price=10, category="board"),
        components=[
            BOMEntry(part_mpn="BME280", name="BME280", quantity=1, unit_price=5, category="sensor"),
            BOMEntry(part_mpn="SSD1306", name="SSD1306 OLED", quantity=1, unit_price=8, category="display"),
        ],
    )


@pytest.mark.asyncio
async def test_wiring_generates_connections(mock_llm, sample_bom):
    gen = WiringGenerator(mock_llm)
    result = await gen.run(sample_bom)
    assert isinstance(result, WiringDiagram)
    assert len(result.connections) == 6
    assert result.connections[0].from_pin == "GPIO21"


@pytest.mark.asyncio
async def test_wiring_generates_svg(mock_llm, sample_bom):
    gen = WiringGenerator(mock_llm)
    result = await gen.run(sample_bom)
    assert "<svg" in result.svg_content
    assert "</svg>" in result.svg_content
    assert "ESP32" in result.svg_content


@pytest.mark.asyncio
async def test_wiring_pin_assignments(mock_llm, sample_bom):
    gen = WiringGenerator(mock_llm)
    result = await gen.run(sample_bom)
    assert len(result.pin_assignments) == 2
    assert result.pin_assignments[0].board_pin == "GPIO21"


@pytest.mark.asyncio
async def test_wiring_buses(mock_llm, sample_bom):
    gen = WiringGenerator(mock_llm)
    result = await gen.run(sample_bom)
    assert len(result.buses) == 1
    assert result.buses[0]["type"] == "i2c"


@pytest.mark.asyncio
async def test_wire_colors_applied(mock_llm, sample_bom):
    gen = WiringGenerator(mock_llm)
    result = await gen.run(sample_bom)
    i2c_conn = result.connections[0]
    assert i2c_conn.wire_color == "#4488ff"  # i2c_sda color
    power_conn = result.connections[2]
    assert power_conn.wire_color == "#ff4444"  # power color
