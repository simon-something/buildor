import pytest
from unittest.mock import AsyncMock

from app.models.assembly import AssemblyGuide
from app.models.bom import BOM, BOMEntry
from app.models.device_spec import DeviceSpec
from app.pipeline.assembly_generator import AssemblyGenerator


@pytest.fixture
def mock_llm() -> AsyncMock:
    llm = AsyncMock()
    llm.generate_structured.return_value = {
        "steps": [
            {
                "order": 1,
                "title": "Mount board",
                "description": "Secure ESP32 with standoffs",
                "parts_needed": ["ESP32", "M3 standoffs"],
                "tip": "Use nylon standoffs",
            },
            {
                "order": 2,
                "title": "Wire sensor",
                "description": "Connect BME280 via I2C",
                "parts_needed": ["BME280", "Dupont wires"],
                "tip": "",
            },
            {
                "order": 3,
                "title": "Power on",
                "description": "Connect USB and verify LED",
                "parts_needed": ["USB cable"],
                "tip": "Check for shorts first",
            },
        ],
        "tools_needed": ["Screwdriver", "Wire strippers"],
        "estimated_time_minutes": 25,
        "difficulty": "beginner",
    }
    return llm


@pytest.fixture
def sample_bom() -> BOM:
    return BOM(
        board=BOMEntry(
            part_mpn="ESP32",
            name="ESP32",
            quantity=1,
            unit_price=10,
            category="board",
        ),
        components=[
            BOMEntry(
                part_mpn="BME280",
                name="BME280",
                quantity=1,
                unit_price=5,
                category="sensor",
            )
        ],
    )


@pytest.mark.asyncio
async def test_generates_assembly_guide(
    mock_llm: AsyncMock, sample_bom: BOM
) -> None:
    gen = AssemblyGenerator(mock_llm)
    spec = DeviceSpec(name="Weather Station", description="Test")
    result = await gen.run(sample_bom, spec)
    assert isinstance(result, AssemblyGuide)
    assert len(result.steps) == 3


@pytest.mark.asyncio
async def test_steps_ordered(mock_llm: AsyncMock, sample_bom: BOM) -> None:
    gen = AssemblyGenerator(mock_llm)
    result = await gen.run(sample_bom, DeviceSpec(name="Test", description="Test"))
    orders = [s.order for s in result.steps]
    assert orders == [1, 2, 3]


@pytest.mark.asyncio
async def test_includes_tools(mock_llm: AsyncMock, sample_bom: BOM) -> None:
    gen = AssemblyGenerator(mock_llm)
    result = await gen.run(sample_bom, DeviceSpec(name="Test", description="Test"))
    assert "Screwdriver" in result.tools_needed


@pytest.mark.asyncio
async def test_difficulty_and_time(mock_llm: AsyncMock, sample_bom: BOM) -> None:
    gen = AssemblyGenerator(mock_llm)
    result = await gen.run(sample_bom, DeviceSpec(name="Test", description="Test"))
    assert result.difficulty == "beginner"
    assert result.estimated_time_minutes == 25


@pytest.mark.asyncio
async def test_steps_have_parts(mock_llm: AsyncMock, sample_bom: BOM) -> None:
    gen = AssemblyGenerator(mock_llm)
    result = await gen.run(sample_bom, DeviceSpec(name="Test", description="Test"))
    assert "ESP32" in result.steps[0].parts_needed
