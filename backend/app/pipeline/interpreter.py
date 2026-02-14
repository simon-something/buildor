from app.llm.client import LLMClient
from app.models.device_spec import DeviceSpec

SYSTEM_PROMPT = """You are a hardware project interpreter. Given a user's description of a hardware project they want to build, extract a structured specification.

Parse the user's intent into these fields:
- name: A short project name
- description: One sentence description
- category: One of "handheld", "desk", "wall_mount", "wearable" (infer from context)
- platform_preference: "esp32" (if needs WiFi/BLE), "pico" (if simple/low-power), "auto" (if unclear)
- requirements.sensors: List of needed sensors with type (temperature, humidity, co2, motion, distance, light, sound, gas, touch, current, weight, pressure, soil_moisture)
- requirements.actuators: List of actuators with type (servo, motor, stepper, relay, solenoid)
- requirements.display: Display needed (type: oled/tft/eink/lcd/7segment, size)
- requirements.connectivity: List from [wifi, bluetooth, lora, gps, rfid, nfc, ir]
- requirements.power: "usb", "battery", or "both"
- requirements.ui_elements: List from [button, led, buzzer, rotary_encoder, potentiometer, keypad, neopixel]
- constraints.max_size_mm: [x, y, z] if mentioned, null otherwise
- constraints.budget_usd: if mentioned, null otherwise
- constraints.indoor_outdoor: "indoor", "outdoor", or "both"

Infer reasonable defaults:
- If portable/handheld → category=handheld, power=battery
- If monitoring/station → category=desk, power=usb
- If doorbell/alarm → category=wall_mount
- If WiFi/BLE needed → platform=esp32
- If simple/educational → platform=pico
"""


class Interpreter:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def run(self, prompt: str) -> DeviceSpec:
        schema = DeviceSpec.model_json_schema()
        result = await self.llm.generate_structured(
            system=SYSTEM_PROMPT,
            prompt=f"User wants to build: {prompt}",
            schema=schema,
        )
        return DeviceSpec(**result)
