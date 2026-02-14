from app.llm.client import LLMClient
from app.models.assembly import AssemblyGuide, AssemblyStep
from app.models.bom import BOM
from app.models.device_spec import DeviceSpec
from app.models.enclosure import EnclosureDesign
from app.models.wiring import WiringDiagram

SYSTEM_PROMPT = """\
You are a hardware assembly guide writer. Given a complete hardware project \
(BOM, wiring, enclosure), write a clear step-by-step assembly guide for a \
DIY builder.

Rules:
- Start with mechanical assembly (mounting, standoffs)
- Then wiring (power first, then signal connections)
- Then verification (power-on test)
- Each step should be one action
- List parts needed per step
- Include helpful tips for tricky steps
- Estimate realistic difficulty and time

Return JSON:
{
  "steps": [
    {"order": 1, "title": "...", "description": "...", \
"parts_needed": ["..."], "tip": "..."},
    ...
  ],
  "tools_needed": ["Screwdriver", ...],
  "estimated_time_minutes": 30,
  "difficulty": "beginner" | "intermediate" | "advanced"
}"""


class AssemblyGenerator:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def run(
        self,
        bom: BOM,
        spec: DeviceSpec,
        wiring: WiringDiagram | None = None,
        enclosure: EnclosureDesign | None = None,
    ) -> AssemblyGuide:
        prompt = self._build_prompt(bom, spec, wiring, enclosure)
        result = await self.llm.generate_structured(
            system=SYSTEM_PROMPT, prompt=prompt
        )

        steps = [
            AssemblyStep(
                order=s["order"],
                title=s["title"],
                description=s["description"],
                parts_needed=s.get("parts_needed", []),
                tip=s.get("tip", ""),
            )
            for s in result.get("steps", [])
        ]

        return AssemblyGuide(
            steps=steps,
            tools_needed=result.get("tools_needed", []),
            estimated_time_minutes=result.get("estimated_time_minutes", 30),
            difficulty=result.get("difficulty", "beginner"),
        )

    def _build_prompt(
        self,
        bom: BOM,
        spec: DeviceSpec,
        wiring: WiringDiagram | None,
        enclosure: EnclosureDesign | None,
    ) -> str:
        lines = [f"Project: {spec.name} — {spec.description}"]
        lines.append(f"\nParts ({len(bom.all_entries)} total):")
        for e in bom.all_entries:
            lines.append(f"  - {e.name} ({e.part_mpn}) x{e.quantity}")
        if wiring and wiring.connections:
            lines.append(f"\nWiring: {len(wiring.connections)} connections")
        if enclosure:
            lines.append(f"\nEnclosure: {enclosure.dimensions_mm} mm")
        return "\n".join(lines)
