import pytest

from app.models.bom import BOM, BOMEntry
from app.models.device_spec import Constraints, DeviceSpec
from app.models.part import ElectricalSpec, MechanicalSpec, Part
from app.pipeline.validator import Validator


def make_part(
    mpn: str,
    category: str = "sensor",
    current: float = 20.0,
    voltage: float = 3.3,
    interface: str = "i2c",
    logic: float = 3.3,
    i2c_addr: str | None = None,
) -> Part:
    return Part(
        mpn=mpn,
        name=mpn,
        description="test",
        category=category,
        electrical=ElectricalSpec(
            voltage_min=0,
            voltage_max=voltage,
            current_draw_mA=current,
            interface=interface,
            logic_level=logic,
            i2c_address=i2c_addr,
        ),
        mechanical=MechanicalSpec(width_mm=20, height_mm=20, depth_mm=5),
    )


def make_bom(
    board_mpn: str = "ESP32", components: list[BOMEntry] | None = None
) -> BOM:
    return BOM(
        board=BOMEntry(
            part_mpn=board_mpn,
            name="Board",
            quantity=1,
            unit_price=10.0,
            category="board",
        ),
        components=components or [],
    )


@pytest.fixture
def validator() -> Validator:
    return Validator()


@pytest.mark.asyncio
async def test_power_budget_passes(validator: Validator) -> None:
    parts = {
        "ESP32": make_part("ESP32", "board", current=0, logic=3.3),
        "BME280": make_part("BME280", current=3.6),
        "SSD1306": make_part("SSD1306", current=20.0),
    }
    bom = make_bom(
        components=[
            BOMEntry(
                part_mpn="BME280",
                name="BME280",
                quantity=1,
                unit_price=5,
                category="sensor",
            ),
            BOMEntry(
                part_mpn="SSD1306",
                name="OLED",
                quantity=1,
                unit_price=8,
                category="display",
            ),
        ]
    )
    spec = DeviceSpec(name="test", description="test")
    report = await validator.run(bom, spec, parts=parts)
    power_check = next(c for c in report.checks if c.name == "power_budget")
    assert power_check.passed is True


@pytest.mark.asyncio
async def test_power_budget_fails(validator: Validator) -> None:
    parts = {
        "ESP32": make_part("ESP32", "board"),
        "MOTOR": make_part("MOTOR", "actuator", current=300.0),
    }
    bom = make_bom(
        components=[
            BOMEntry(
                part_mpn="MOTOR",
                name="Motor",
                quantity=2,
                unit_price=5,
                category="actuator",
            ),
        ]
    )
    spec = DeviceSpec(name="test", description="test")
    report = await validator.run(bom, spec, parts=parts)
    power_check = next(c for c in report.checks if c.name == "power_budget")
    assert power_check.passed is False
    assert "OVER" in power_check.details


@pytest.mark.asyncio
async def test_voltage_compatibility_ok(validator: Validator) -> None:
    parts = {
        "ESP32": make_part("ESP32", "board", logic=3.3),
        "BME280": make_part("BME280", logic=3.3),
    }
    bom = make_bom(
        components=[
            BOMEntry(
                part_mpn="BME280",
                name="BME280",
                quantity=1,
                unit_price=5,
                category="sensor",
            ),
        ]
    )
    spec = DeviceSpec(name="test", description="test")
    report = await validator.run(bom, spec, parts=parts)
    voltage_check = next(
        c for c in report.checks if c.name == "voltage_compatibility"
    )
    assert voltage_check.passed is True


@pytest.mark.asyncio
async def test_i2c_address_conflict(validator: Validator) -> None:
    parts = {
        "ESP32": make_part("ESP32", "board"),
        "BME280": make_part("BME280", i2c_addr="0x76"),
        "BMP280": make_part("BMP280", i2c_addr="0x76"),
    }
    bom = make_bom(
        components=[
            BOMEntry(
                part_mpn="BME280",
                name="BME280",
                quantity=1,
                unit_price=5,
                category="sensor",
            ),
            BOMEntry(
                part_mpn="BMP280",
                name="BMP280",
                quantity=1,
                unit_price=4,
                category="sensor",
            ),
        ]
    )
    spec = DeviceSpec(name="test", description="test")
    report = await validator.run(bom, spec, parts=parts)
    iface_check = next(
        c for c in report.checks if c.name == "interface_compatibility"
    )
    assert iface_check.passed is False
    assert "conflict" in iface_check.details.lower()


@pytest.mark.asyncio
async def test_budget_check_passes(validator: Validator) -> None:
    bom = make_bom(
        components=[
            BOMEntry(
                part_mpn="X", name="X", quantity=1, unit_price=5, category="sensor"
            ),
        ]
    )
    spec = DeviceSpec(
        name="test", description="test", constraints=Constraints(budget_usd=50.0)
    )
    report = await validator.run(bom, spec, parts={})
    budget_check = next(c for c in report.checks if c.name == "budget")
    assert budget_check.passed is True


@pytest.mark.asyncio
async def test_budget_check_fails(validator: Validator) -> None:
    bom = make_bom(
        components=[
            BOMEntry(
                part_mpn="X",
                name="Expensive",
                quantity=1,
                unit_price=100,
                category="sensor",
            ),
        ]
    )
    spec = DeviceSpec(
        name="test", description="test", constraints=Constraints(budget_usd=50.0)
    )
    report = await validator.run(bom, spec, parts={})
    budget_check = next(c for c in report.checks if c.name == "budget")
    assert budget_check.passed is False


@pytest.mark.asyncio
async def test_overall_report_passes(validator: Validator) -> None:
    parts = {
        "ESP32": make_part("ESP32", "board"),
        "BME280": make_part("BME280", current=3.6),
    }
    bom = make_bom(
        components=[
            BOMEntry(
                part_mpn="BME280",
                name="BME280",
                quantity=1,
                unit_price=5,
                category="sensor",
            ),
        ]
    )
    spec = DeviceSpec(name="test", description="test")
    report = await validator.run(bom, spec, parts=parts)
    assert report.passed is True


@pytest.mark.asyncio
async def test_suggestions_on_failure(validator: Validator) -> None:
    parts = {
        "ESP32": make_part("ESP32", "board"),
        "MOTOR": make_part("MOTOR", "actuator", current=300.0),
    }
    bom = make_bom(
        components=[
            BOMEntry(
                part_mpn="MOTOR",
                name="Motor",
                quantity=2,
                unit_price=5,
                category="actuator",
            ),
        ]
    )
    spec = DeviceSpec(name="test", description="test")
    report = await validator.run(bom, spec, parts=parts)
    assert len(report.suggestions) > 0
    assert any("power" in s.lower() for s in report.suggestions)
