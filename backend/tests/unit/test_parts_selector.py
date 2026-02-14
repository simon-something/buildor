import pytest
from unittest.mock import AsyncMock

from app.models.bom import BOM
from app.models.device_spec import DeviceSpec, DisplayReq, Requirements, SensorReq
from app.models.part import (
    ElectricalSpec,
    MechanicalSpec,
    Part,
    SupplierLink,
)
from app.pipeline.parts_selector import PartsSelector


@pytest.fixture
def mock_llm() -> AsyncMock:
    llm = AsyncMock()
    llm.generate_structured.return_value = {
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
        "mechanical": [
            {
                "part_mpn": "M3-STANDOFF-KIT",
                "name": "M3 Standoffs",
                "quantity": 4,
                "unit_price": 0.5,
                "category": "mechanical",
            },
        ],
    }
    return llm


@pytest.fixture
def mock_db() -> AsyncMock:
    db = AsyncMock()
    db.get_summary.return_value = (
        "- ESP32-DEVKITC-V4: ESP32 DevKit\n- BME280: BME280 Sensor"
    )
    db.get_by_mpn.return_value = Part(
        mpn="ESP32-DEVKITC-V4",
        name="ESP32 DevKit",
        description="Dev board",
        category="board",
        supplier_links=[
            SupplierLink(
                vendor="Amazon", url="https://amazon.com/esp32", price=9.99
            )
        ],
        electrical=ElectricalSpec(
            voltage_min=3.0,
            voltage_max=3.6,
            current_draw_mA=240,
            interface="gpio",
            logic_level=3.3,
        ),
        mechanical=MechanicalSpec(width_mm=27.9, height_mm=54.4, depth_mm=13.2),
    )
    return db


@pytest.mark.asyncio
async def test_selects_parts(mock_llm: AsyncMock, mock_db: AsyncMock) -> None:
    selector = PartsSelector(mock_llm, mock_db)
    spec = DeviceSpec(
        name="Weather Station",
        description="test",
        requirements=Requirements(
            sensors=[SensorReq(type="temperature")],
            display=DisplayReq(type="oled"),
        ),
    )
    bom = await selector.run(spec)
    assert isinstance(bom, BOM)
    assert bom.board.part_mpn == "ESP32-DEVKITC-V4"
    assert len(bom.components) == 2


@pytest.mark.asyncio
async def test_looks_up_prices(mock_llm: AsyncMock, mock_db: AsyncMock) -> None:
    selector = PartsSelector(mock_llm, mock_db)
    spec = DeviceSpec(name="Test", description="test")
    bom = await selector.run(spec)
    assert bom.board.supplier_url == "https://amazon.com/esp32"


@pytest.mark.asyncio
async def test_sends_catalog_to_llm(
    mock_llm: AsyncMock, mock_db: AsyncMock
) -> None:
    selector = PartsSelector(mock_llm, mock_db)
    spec = DeviceSpec(name="Test", description="test")
    await selector.run(spec)
    call_kwargs = mock_llm.generate_structured.call_args.kwargs
    assert "ESP32-DEVKITC-V4" in call_kwargs["prompt"]
