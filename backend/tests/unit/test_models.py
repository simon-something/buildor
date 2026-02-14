"""Comprehensive tests for all Pydantic data models."""
import json

import pytest

from app.models.part import Part, SupplierLink, ElectricalSpec, MechanicalSpec, PinDef
from app.models.device_spec import (
    DeviceSpec, Requirements, Constraints, SensorReq, ActuatorReq, DisplayReq,
)
from app.models.bom import BOM, BOMEntry
from app.models.validation import ValidationReport, ValidationCheck
from app.models.enclosure import EnclosureDesign, ComponentPosition
from app.models.wiring import WiringDiagram, Connection, PinAssignment
from app.models.firmware import FirmwareProject, FirmwareFile, Dependency
from app.models.assembly import AssemblyGuide, AssemblyStep


# ── Fixtures ────────────────────────────────────────────────────────


@pytest.fixture
def supplier_link():
    return SupplierLink(vendor="DigiKey", url="https://digikey.com/part/123", price=4.50)


@pytest.fixture
def electrical_spec():
    return ElectricalSpec(
        voltage_min=3.0,
        voltage_max=5.0,
        current_draw_mA=25.0,
        interface="i2c",
        logic_level=3.3,
        i2c_address="0x76",
    )


@pytest.fixture
def mechanical_spec():
    return MechanicalSpec(
        width_mm=25.0,
        height_mm=20.0,
        depth_mm=3.0,
        mounting_holes=[{"x": 2.5, "y": 2.5, "diameter": 2.2}],
    )


@pytest.fixture
def full_part(supplier_link, electrical_spec, mechanical_spec):
    return Part(
        mpn="BME280",
        name="BME280 Breakout",
        description="Temperature, humidity, and pressure sensor",
        category="sensor",
        subcategory="temperature",
        supplier_links=[supplier_link],
        electrical=electrical_spec,
        mechanical=mechanical_spec,
        pinout=[
            PinDef(pin_number=1, name="VCC", function="power"),
            PinDef(pin_number=2, name="GND", function="ground"),
            PinDef(pin_number=3, name="SDA", function="i2c_data"),
            PinDef(pin_number=4, name="SCL", function="i2c_clock"),
        ],
        datasheet_url="https://example.com/bme280.pdf",
        tags=["temperature", "humidity", "pressure", "i2c"],
    )


@pytest.fixture
def board_entry():
    return BOMEntry(
        part_mpn="ESP32-S3-DEVKIT",
        name="ESP32-S3 DevKit",
        quantity=1,
        unit_price=8.00,
        category="board",
    )


@pytest.fixture
def sensor_entry():
    return BOMEntry(
        part_mpn="BME280",
        name="BME280 Sensor",
        quantity=2,
        unit_price=4.50,
        category="sensor",
    )


@pytest.fixture
def power_entry():
    return BOMEntry(
        part_mpn="USB-C-CABLE",
        name="USB-C Cable",
        quantity=1,
        unit_price=3.00,
        category="power",
    )


# ── Part tests ──────────────────────────────────────────────────────


class TestPart:
    def test_create_minimal(self):
        part = Part(mpn="ESP32", name="ESP32", description="MCU board", category="board")
        assert part.mpn == "ESP32"
        assert part.category == "board"
        assert part.supplier_links == []
        assert part.electrical is None
        assert part.platform_compatibility == ["esp32", "pico"]

    def test_create_full(self, full_part):
        assert full_part.mpn == "BME280"
        assert full_part.category == "sensor"
        assert full_part.subcategory == "temperature"
        assert len(full_part.supplier_links) == 1
        assert full_part.supplier_links[0].price == 4.50
        assert full_part.electrical is not None
        assert full_part.electrical.i2c_address == "0x76"
        assert full_part.mechanical is not None
        assert len(full_part.pinout) == 4
        assert full_part.pinout[0].name == "VCC"
        assert "temperature" in full_part.tags

    def test_electrical_spec_interface_literal(self, electrical_spec):
        assert electrical_spec.interface == "i2c"
        assert electrical_spec.voltage_min == 3.0
        assert electrical_spec.voltage_max == 5.0

    def test_electrical_spec_interface_list(self):
        spec = ElectricalSpec(
            voltage_min=3.3,
            voltage_max=3.3,
            current_draw_mA=10.0,
            interface=["i2c", "spi"],
            logic_level=3.3,
        )
        assert spec.interface == ["i2c", "spi"]

    def test_mechanical_spec_defaults(self):
        spec = MechanicalSpec(width_mm=10.0, height_mm=10.0, depth_mm=2.0)
        assert spec.mounting_holes == []
        assert spec.connector_keepouts == []

    def test_pin_def_string_number(self):
        pin = PinDef(pin_number="A0", name="ADC0", function="analog_input")
        assert pin.pin_number == "A0"


# ── DeviceSpec tests ────────────────────────────────────────────────


class TestDeviceSpec:
    def test_defaults(self):
        spec = DeviceSpec(name="Weather Station", description="Monitors weather")
        assert spec.category == "desk"
        assert spec.platform_preference == "auto"
        assert spec.requirements.sensors == []
        assert spec.requirements.power == "usb"
        assert spec.constraints.indoor_outdoor == "indoor"
        assert spec.constraints.budget_usd is None

    def test_full_spec(self):
        spec = DeviceSpec(
            name="Plant Monitor",
            description="Monitors soil and air for plants",
            category="desk",
            platform_preference="esp32",
            requirements=Requirements(
                sensors=[
                    SensorReq(type="temperature", range="-40 to 85C", accuracy="±0.5C"),
                    SensorReq(type="humidity"),
                ],
                actuators=[ActuatorReq(type="relay", specs="5V 10A")],
                display=DisplayReq(type="oled", size="0.96"),
                connectivity=["wifi"],
                power="both",
                ui_elements=["button", "led"],
            ),
            constraints=Constraints(
                max_size_mm=[100.0, 80.0, 50.0],
                budget_usd=50.0,
                indoor_outdoor="both",
            ),
        )
        assert len(spec.requirements.sensors) == 2
        assert spec.requirements.sensors[0].accuracy == "±0.5C"
        assert spec.requirements.display is not None
        assert spec.requirements.display.type == "oled"
        assert spec.requirements.power == "both"
        assert spec.constraints.budget_usd == 50.0
        assert spec.constraints.max_size_mm == [100.0, 80.0, 50.0]


# ── BOM tests ───────────────────────────────────────────────────────


class TestBOM:
    def test_total_cost_single_board(self, board_entry):
        bom = BOM(board=board_entry)
        assert bom.total_cost == 8.00

    def test_total_cost_with_quantities(self, board_entry, sensor_entry, power_entry):
        bom = BOM(
            board=board_entry,
            components=[sensor_entry],
            power=[power_entry],
        )
        # board: 1 * 8.00 = 8.00
        # sensor: 2 * 4.50 = 9.00
        # power:  1 * 3.00 = 3.00
        assert bom.total_cost == 20.00

    def test_all_entries(self, board_entry, sensor_entry, power_entry):
        mech = BOMEntry(part_mpn="SCREW-M3", name="M3 Screw", quantity=4, unit_price=0.10, category="mechanical")
        bom = BOM(
            board=board_entry,
            components=[sensor_entry],
            power=[power_entry],
            mechanical=[mech],
        )
        entries = bom.all_entries
        assert len(entries) == 4
        assert entries[0].part_mpn == "ESP32-S3-DEVKIT"
        assert entries[1].part_mpn == "BME280"
        assert entries[2].part_mpn == "USB-C-CABLE"
        assert entries[3].part_mpn == "SCREW-M3"

    def test_total_cost_with_mechanical(self, board_entry):
        mech = BOMEntry(part_mpn="SCREW-M3", name="M3 Screw", quantity=4, unit_price=0.10, category="mechanical")
        bom = BOM(board=board_entry, mechanical=[mech])
        # board: 8.00 + screws: 4 * 0.10 = 0.40
        assert bom.total_cost == pytest.approx(8.40)


# ── Validation tests ────────────────────────────────────────────────


class TestValidation:
    def test_all_checks_pass(self):
        report = ValidationReport(
            checks=[
                ValidationCheck(name="power_budget", passed=True, details="OK"),
                ValidationCheck(name="pin_conflicts", passed=True, details="No conflicts"),
            ],
        )
        assert report.passed is True

    def test_error_fails(self):
        report = ValidationReport(
            checks=[
                ValidationCheck(name="power_budget", passed=True, details="OK"),
                ValidationCheck(name="pin_conflicts", passed=False, details="GPIO4 conflict", severity="error"),
            ],
        )
        assert report.passed is False

    def test_warning_does_not_fail(self):
        report = ValidationReport(
            checks=[
                ValidationCheck(name="power_budget", passed=True, details="OK"),
                ValidationCheck(name="cost_check", passed=False, details="Over budget", severity="warning"),
            ],
        )
        assert report.passed is True

    def test_empty_checks_passes(self):
        report = ValidationReport()
        assert report.passed is True

    def test_suggestions(self):
        report = ValidationReport(
            checks=[ValidationCheck(name="ok", passed=True, details="fine")],
            suggestions=["Consider adding a decoupling capacitor"],
        )
        assert len(report.suggestions) == 1


# ── Enclosure tests ─────────────────────────────────────────────────


class TestEnclosure:
    def test_defaults(self):
        enc = EnclosureDesign()
        assert enc.wall_thickness_mm == 2.0
        assert enc.component_positions == []
        assert enc.features == []

    def test_with_positions(self):
        enc = EnclosureDesign(
            dimensions_mm=[100.0, 80.0, 40.0],
            component_positions=[
                ComponentPosition(part_mpn="ESP32", x_mm=10.0, y_mm=10.0, z_mm=0.0),
                ComponentPosition(part_mpn="BME280", x_mm=50.0, y_mm=30.0, z_mm=0.0, rotation_deg=90.0),
            ],
            features=["ventilation_slots", "mounting_tabs"],
        )
        assert len(enc.component_positions) == 2
        assert enc.component_positions[1].rotation_deg == 90.0
        assert "ventilation_slots" in enc.features


# ── Wiring tests ────────────────────────────────────────────────────


class TestWiring:
    def test_empty_diagram(self):
        diagram = WiringDiagram()
        assert diagram.connections == []
        assert diagram.pin_assignments == []

    def test_full_diagram(self):
        diagram = WiringDiagram(
            connections=[
                Connection(
                    from_part="ESP32",
                    from_pin="GPIO21",
                    to_part="BME280",
                    to_pin="SDA",
                    wire_color="blue",
                    signal_type="i2c_sda",
                ),
                Connection(
                    from_part="ESP32",
                    from_pin="GPIO22",
                    to_part="BME280",
                    to_pin="SCL",
                    wire_color="yellow",
                    signal_type="i2c_scl",
                ),
            ],
            pin_assignments=[
                PinAssignment(board_pin="GPIO21", connected_to="BME280", function="I2C SDA"),
                PinAssignment(board_pin="GPIO22", connected_to="BME280", function="I2C SCL"),
            ],
            buses=[{"type": "i2c", "devices": ["BME280"]}],
        )
        assert len(diagram.connections) == 2
        assert diagram.connections[0].wire_color == "blue"
        assert len(diagram.pin_assignments) == 2
        assert diagram.buses[0]["type"] == "i2c"


# ── Firmware tests ──────────────────────────────────────────────────


class TestFirmware:
    def test_minimal(self):
        proj = FirmwareProject(platform="esp32_arduino")
        assert proj.platform == "esp32_arduino"
        assert proj.files == []
        assert proj.dependencies == []

    def test_full_project(self):
        proj = FirmwareProject(
            platform="pico_micropython",
            files=[
                FirmwareFile(path="main.py", content="import machine\nprint('hello')"),
                FirmwareFile(path="lib/bme280.py", content="# BME280 driver"),
            ],
            dependencies=[
                Dependency(name="micropython-bme280", version="1.0.0"),
            ],
            build_instructions="Flash using Thonny IDE",
        )
        assert len(proj.files) == 2
        assert proj.files[0].path == "main.py"
        assert len(proj.dependencies) == 1
        assert proj.dependencies[0].name == "micropython-bme280"
        assert proj.build_instructions == "Flash using Thonny IDE"


# ── Assembly tests ──────────────────────────────────────────────────


class TestAssembly:
    def test_defaults(self):
        guide = AssemblyGuide()
        assert guide.steps == []
        assert guide.tools_needed == []
        assert guide.estimated_time_minutes == 30
        assert guide.difficulty == "beginner"

    def test_full_guide(self):
        guide = AssemblyGuide(
            steps=[
                AssemblyStep(
                    order=1,
                    title="Solder headers",
                    description="Solder the pin headers onto the ESP32 board",
                    parts_needed=["ESP32", "Pin Headers"],
                    tip="Use flux for cleaner joints",
                ),
                AssemblyStep(
                    order=2,
                    title="Connect sensor",
                    description="Wire the BME280 to the ESP32 via I2C",
                    parts_needed=["BME280", "Jumper Wires"],
                ),
            ],
            tools_needed=["Soldering iron", "Wire strippers"],
            estimated_time_minutes=45,
            difficulty="intermediate",
        )
        assert len(guide.steps) == 2
        assert guide.steps[0].tip == "Use flux for cleaner joints"
        assert guide.difficulty == "intermediate"
        assert "Soldering iron" in guide.tools_needed


# ── JSON round-trip tests ───────────────────────────────────────────


class TestRoundTrip:
    """Verify all models can serialize to JSON and deserialize back identically."""

    def test_part_round_trip(self, full_part):
        data = json.loads(full_part.model_dump_json())
        restored = Part(**data)
        assert restored == full_part

    def test_device_spec_round_trip(self):
        spec = DeviceSpec(
            name="Test",
            description="Test device",
            requirements=Requirements(
                sensors=[SensorReq(type="temperature")],
                display=DisplayReq(type="oled"),
                connectivity=["wifi"],
            ),
        )
        data = json.loads(spec.model_dump_json())
        restored = DeviceSpec(**data)
        assert restored == spec

    def test_bom_round_trip(self, board_entry, sensor_entry):
        bom = BOM(board=board_entry, components=[sensor_entry])
        data = json.loads(bom.model_dump_json())
        restored = BOM(**data)
        assert restored.total_cost == bom.total_cost
        assert restored.board == bom.board

    def test_validation_round_trip(self):
        report = ValidationReport(
            checks=[
                ValidationCheck(name="test", passed=True, details="OK"),
                ValidationCheck(name="warn", passed=False, details="meh", severity="warning"),
            ],
            suggestions=["Try harder"],
        )
        data = json.loads(report.model_dump_json())
        restored = ValidationReport(**data)
        assert restored.passed == report.passed
        assert len(restored.checks) == 2

    def test_enclosure_round_trip(self):
        enc = EnclosureDesign(
            dimensions_mm=[100.0, 80.0, 40.0],
            component_positions=[
                ComponentPosition(part_mpn="ESP32", x_mm=10.0, y_mm=10.0, z_mm=0.0),
            ],
        )
        data = json.loads(enc.model_dump_json())
        restored = EnclosureDesign(**data)
        assert restored == enc

    def test_wiring_round_trip(self):
        diagram = WiringDiagram(
            connections=[
                Connection(from_part="A", from_pin="1", to_part="B", to_pin="2"),
            ],
            pin_assignments=[
                PinAssignment(board_pin="GPIO1", connected_to="SensorA", function="data"),
            ],
        )
        data = json.loads(diagram.model_dump_json())
        restored = WiringDiagram(**data)
        assert restored == diagram

    def test_firmware_round_trip(self):
        proj = FirmwareProject(
            platform="esp32_arduino",
            files=[FirmwareFile(path="main.cpp", content="void setup(){}")],
            dependencies=[Dependency(name="Wire", version="1.0")],
        )
        data = json.loads(proj.model_dump_json())
        restored = FirmwareProject(**data)
        assert restored == proj

    def test_assembly_round_trip(self):
        guide = AssemblyGuide(
            steps=[AssemblyStep(order=1, title="Step 1", description="Do thing")],
            tools_needed=["Screwdriver"],
            difficulty="advanced",
        )
        data = json.loads(guide.model_dump_json())
        restored = AssemblyGuide(**data)
        assert restored == guide
