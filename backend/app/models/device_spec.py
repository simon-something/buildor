from pydantic import BaseModel
from typing import Literal


class SensorReq(BaseModel):
    type: str  # "temperature", "humidity", "co2", "motion", etc.
    range: str | None = None
    accuracy: str | None = None


class ActuatorReq(BaseModel):
    type: str  # "servo", "motor", "relay", etc.
    specs: str | None = None


class DisplayReq(BaseModel):
    type: str  # "oled", "tft", "eink", "lcd", "7segment"
    size: str | None = None  # "0.96", "1.3", etc.


class Requirements(BaseModel):
    sensors: list[SensorReq] = []
    actuators: list[ActuatorReq] = []
    display: DisplayReq | None = None
    connectivity: list[str] = []  # ["wifi", "bluetooth", "lora"]
    power: Literal["usb", "battery", "both"] = "usb"
    ui_elements: list[str] = []  # ["button", "led", "buzzer"]


class Constraints(BaseModel):
    max_size_mm: list[float] | None = None  # [x, y, z]
    budget_usd: float | None = None
    indoor_outdoor: Literal["indoor", "outdoor", "both"] = "indoor"


class DeviceSpec(BaseModel):
    name: str
    description: str
    category: Literal["handheld", "desk", "wall_mount", "wearable"] = "desk"
    platform_preference: Literal["esp32", "pico", "auto"] = "auto"
    requirements: Requirements = Requirements()
    constraints: Constraints = Constraints()
