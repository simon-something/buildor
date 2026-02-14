from app.llm.client import LLMClient
from app.models.bom import BOM
from app.models.device_spec import DeviceSpec
from app.models.wiring import WiringDiagram
from app.models.firmware import FirmwareProject, FirmwareFile, Dependency

SYSTEM_PROMPT_ARDUINO = """You are a firmware generator for ESP32 Arduino projects. Generate a complete, compilable firmware project.

Given a bill of materials, wiring pin map, and device specification, produce:
1. src/main.cpp — main firmware with setup() and loop()
2. platformio.ini — PlatformIO configuration

Requirements:
- Include all necessary #include statements
- Define pin constants matching the wiring diagram
- Initialize all sensors/actuators in setup()
- Read sensors and update display in loop()
- Use standard Arduino libraries
- Add comments explaining each section
- Handle errors gracefully

Return JSON with:
{
  "files": [{"path": "src/main.cpp", "content": "..."}, {"path": "platformio.ini", "content": "..."}],
  "dependencies": [{"name": "library_name", "version": "x.y.z"}],
  "build_instructions": "How to build and upload"
}"""

SYSTEM_PROMPT_MICROPYTHON = """You are a firmware generator for Raspberry Pi Pico MicroPython projects. Generate a complete MicroPython project.

Given a bill of materials, wiring pin map, and device specification, produce:
1. main.py — main script
2. requirements.txt — dependencies (if any)

Requirements:
- Import all needed modules (machine, time, etc.)
- Define pin constants matching the wiring diagram
- Initialize all peripherals
- Main loop reads sensors and updates outputs
- Add comments explaining each section
- Handle errors with try/except

Return JSON with:
{
  "files": [{"path": "main.py", "content": "..."}, {"path": "requirements.txt", "content": "..."}],
  "dependencies": [{"name": "library_name", "version": ""}],
  "build_instructions": "How to upload and run"
}"""


class FirmwareGenerator:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def run(self, bom: BOM, wiring: WiringDiagram, spec: DeviceSpec) -> FirmwareProject:
        """Generate firmware project from BOM, wiring, and spec."""
        platform = self._determine_platform(spec, bom)
        system_prompt = SYSTEM_PROMPT_ARDUINO if platform == "esp32_arduino" else SYSTEM_PROMPT_MICROPYTHON

        prompt = self._build_prompt(bom, wiring, spec)
        result = await self.llm.generate_structured(system=system_prompt, prompt=prompt)

        files = [FirmwareFile(path=f["path"], content=f["content"]) for f in result.get("files", [])]
        deps = [Dependency(name=d["name"], version=d.get("version", "")) for d in result.get("dependencies", [])]

        return FirmwareProject(
            platform=platform,
            files=files,
            dependencies=deps,
            build_instructions=result.get("build_instructions", ""),
        )

    def _determine_platform(self, spec: DeviceSpec, bom: BOM) -> str:
        if spec.platform_preference == "esp32":
            return "esp32_arduino"
        elif spec.platform_preference == "pico":
            return "pico_micropython"
        # Auto-detect from board
        board_mpn = bom.board.part_mpn.lower()
        if "pico" in board_mpn:
            return "pico_micropython"
        return "esp32_arduino"

    def _build_prompt(self, bom: BOM, wiring: WiringDiagram, spec: DeviceSpec) -> str:
        lines = [f"Project: {spec.name}", f"Description: {spec.description}", ""]
        lines.append(f"Board: {bom.board.name} ({bom.board.part_mpn})")
        lines.append("\nComponents:")
        for entry in bom.components:
            lines.append(f"  - {entry.name} ({entry.part_mpn})")
        lines.append("\nPin Assignments:")
        for pa in wiring.pin_assignments:
            lines.append(f"  - {pa.board_pin} -> {pa.connected_to} ({pa.function})")
        if spec.requirements.display:
            lines.append(f"\nDisplay: {spec.requirements.display.type} {spec.requirements.display.size or ''}")
        if spec.requirements.connectivity:
            lines.append(f"Connectivity: {', '.join(spec.requirements.connectivity)}")
        return "\n".join(lines)
