from pydantic import BaseModel
from typing import Literal


class SupplierLink(BaseModel):
    vendor: str
    url: str
    price: float


class ElectricalSpec(BaseModel):
    voltage_min: float
    voltage_max: float
    current_draw_mA: float
    interface: Literal["i2c", "spi", "uart", "gpio", "analog", "onewire", "pwm"] | list[str]
    logic_level: float
    i2c_address: str | None = None


class MechanicalSpec(BaseModel):
    width_mm: float
    height_mm: float
    depth_mm: float
    mounting_holes: list[dict] = []  # [{x, y, diameter}]
    connector_keepouts: list[dict] = []  # [{x, y, w, h}]


class PinDef(BaseModel):
    pin_number: int | str
    name: str
    function: str


class Part(BaseModel):
    mpn: str  # Manufacturer Part Number
    name: str
    description: str
    category: Literal["board", "sensor", "actuator", "display", "communication", "ui", "power", "mechanical"]
    subcategory: str = ""  # e.g., "temperature", "humidity", "oled"
    supplier_links: list[SupplierLink] = []
    electrical: ElectricalSpec | None = None
    mechanical: MechanicalSpec | None = None
    pinout: list[PinDef] = []
    platform_compatibility: list[str] = ["esp32", "pico"]
    datasheet_url: str = ""
    tags: list[str] = []  # searchable tags like ["temperature", "i2c", "low-power"]
