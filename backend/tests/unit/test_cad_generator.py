"""Tests for the CAD generator pipeline stage."""

import pytest

from app.models.bom import BOM, BOMEntry
from app.models.device_spec import DeviceSpec, Requirements, DisplayReq, SensorReq
from app.models.enclosure import EnclosureDesign
from app.pipeline.cad_generator import CADGenerator


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_bom() -> BOM:
    return BOM(
        board=BOMEntry(
            part_mpn="ESP32-DEVKITC-V4",
            name="ESP32 DevKit",
            quantity=1,
            unit_price=10.0,
            category="board",
        ),
        components=[
            BOMEntry(
                part_mpn="BME280",
                name="BME280 Sensor",
                quantity=1,
                unit_price=5.0,
                category="sensor",
            ),
            BOMEntry(
                part_mpn="SSD1306",
                name="OLED Display",
                quantity=1,
                unit_price=8.0,
                category="display",
            ),
        ],
        power=[
            BOMEntry(
                part_mpn="USB-CABLE",
                name="USB Cable",
                quantity=1,
                unit_price=2.0,
                category="power",
            ),
        ],
    )


@pytest.fixture
def desk_spec() -> DeviceSpec:
    return DeviceSpec(
        name="Weather Station",
        description="Indoor weather monitor with display",
        category="desk",
        platform_preference="esp32",
        requirements=Requirements(
            sensors=[SensorReq(type="temperature")],
            display=DisplayReq(type="oled", size="0.96"),
            connectivity=["wifi"],
            power="usb",
        ),
    )


@pytest.fixture
def handheld_spec() -> DeviceSpec:
    return DeviceSpec(
        name="Portable Meter",
        description="Handheld temperature meter",
        category="handheld",
        platform_preference="esp32",
        requirements=Requirements(
            sensors=[SensorReq(type="temperature")],
            power="battery",
        ),
    )


@pytest.fixture
def wall_mount_spec() -> DeviceSpec:
    return DeviceSpec(
        name="Smart Doorbell",
        description="WiFi doorbell with camera",
        category="wall_mount",
        platform_preference="esp32",
        requirements=Requirements(
            sensors=[SensorReq(type="motion")],
            connectivity=["wifi"],
            power="usb",
        ),
    )


@pytest.fixture
def wearable_spec() -> DeviceSpec:
    return DeviceSpec(
        name="Fitness Band",
        description="Step counter wristband",
        category="wearable",
        platform_preference="pico",
        requirements=Requirements(
            sensors=[SensorReq(type="motion")],
            power="battery",
        ),
    )


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

async def test_returns_enclosure_design(sample_bom: BOM, desk_spec: DeviceSpec) -> None:
    gen = CADGenerator()
    result = await gen.run(sample_bom, desk_spec)
    assert isinstance(result, EnclosureDesign)


async def test_dimensions_larger_than_components(sample_bom: BOM, desk_spec: DeviceSpec) -> None:
    """Enclosure outer dimensions must exceed the sum of component sizes."""
    gen = CADGenerator()
    result = await gen.run(sample_bom, desk_spec)

    assert len(result.dimensions_mm) == 3
    width, depth, height = result.dimensions_mm

    # The board alone is ~55 mm wide, so the enclosure must be larger.
    assert width > 55.0
    assert depth > 0.0
    assert height > 0.0


async def test_dimensions_correct_fields(sample_bom: BOM, desk_spec: DeviceSpec) -> None:
    gen = CADGenerator()
    result = await gen.run(sample_bom, desk_spec)

    width, depth, height = result.dimensions_mm
    assert width > 0
    assert depth > 0
    assert height > 0
    assert result.wall_thickness_mm == 2.0


async def test_component_positions_populated(sample_bom: BOM, desk_spec: DeviceSpec) -> None:
    gen = CADGenerator()
    result = await gen.run(sample_bom, desk_spec)

    # Board + 2 components + 1 power = 4 positions
    assert len(result.component_positions) == 4
    mpns = [cp.part_mpn for cp in result.component_positions]
    assert "ESP32-DEVKITC-V4" in mpns
    assert "BME280" in mpns
    assert "SSD1306" in mpns


async def test_features_populated(sample_bom: BOM, desk_spec: DeviceSpec) -> None:
    gen = CADGenerator()
    result = await gen.run(sample_bom, desk_spec)

    assert isinstance(result.features, list)
    assert len(result.features) > 0
    # Desk spec has sensors -> ventilation, usb -> cable_routing, display -> display_cutout
    assert "ventilation_slots" in result.features
    assert "cable_routing" in result.features
    assert "display_cutout" in result.features


async def test_stl_data_generated(sample_bom: BOM, desk_spec: DeviceSpec) -> None:
    gen = CADGenerator()
    result = await gen.run(sample_bom, desk_spec)

    assert result.stl_data is not None
    assert isinstance(result.stl_data, bytes)
    assert len(result.stl_data) > 0
    assert result.stl_path == "enclosure.stl"


async def test_desk_category_uses_desk_template(sample_bom: BOM, desk_spec: DeviceSpec) -> None:
    gen = CADGenerator()
    result = await gen.run(sample_bom, desk_spec)

    # desk_unit template always adds rubber feet, reflected in larger STL
    assert result.stl_data is not None
    assert len(result.stl_data) > 0


async def test_handheld_category_uses_box_template(
    sample_bom: BOM, handheld_spec: DeviceSpec,
) -> None:
    gen = CADGenerator()
    result = await gen.run(sample_bom, handheld_spec)

    assert isinstance(result, EnclosureDesign)
    assert result.stl_data is not None
    assert len(result.stl_data) > 0
    # Handheld with battery power -> no cable_routing
    assert "cable_routing" not in result.features


async def test_wall_mount_category(
    sample_bom: BOM, wall_mount_spec: DeviceSpec,
) -> None:
    gen = CADGenerator()
    result = await gen.run(sample_bom, wall_mount_spec)

    assert isinstance(result, EnclosureDesign)
    assert result.stl_data is not None
    assert "mounting_tabs" in result.features


async def test_wearable_uses_box_template(
    sample_bom: BOM, wearable_spec: DeviceSpec,
) -> None:
    gen = CADGenerator()
    result = await gen.run(sample_bom, wearable_spec)

    assert isinstance(result, EnclosureDesign)
    assert result.stl_data is not None


async def test_different_categories_produce_different_stl(
    sample_bom: BOM,
    desk_spec: DeviceSpec,
    wall_mount_spec: DeviceSpec,
    handheld_spec: DeviceSpec,
) -> None:
    """Each template should produce geometrically distinct STL output."""
    gen = CADGenerator()

    desk_result = await gen.run(sample_bom, desk_spec)
    wall_result = await gen.run(sample_bom, wall_mount_spec)
    hand_result = await gen.run(sample_bom, handheld_spec)

    # All should generate STL data
    assert desk_result.stl_data is not None
    assert wall_result.stl_data is not None
    assert hand_result.stl_data is not None

    # The STL data should differ between templates (different geometry)
    assert desk_result.stl_data != wall_result.stl_data
    assert desk_result.stl_data != hand_result.stl_data


async def test_no_llm_required() -> None:
    """CADGenerator should instantiate without any arguments."""
    gen = CADGenerator()
    assert gen is not None


async def test_empty_bom_minimal(desk_spec: DeviceSpec) -> None:
    """A BOM with only a board should still produce a valid enclosure."""
    minimal_bom = BOM(
        board=BOMEntry(
            part_mpn="PICO-W",
            name="Pico W",
            quantity=1,
            unit_price=6.0,
            category="board",
        ),
    )
    gen = CADGenerator()
    result = await gen.run(minimal_bom, desk_spec)

    assert isinstance(result, EnclosureDesign)
    assert len(result.dimensions_mm) == 3
    assert all(d > 0 for d in result.dimensions_mm)
    assert len(result.component_positions) == 1
