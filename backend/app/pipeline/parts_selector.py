from app.llm.client import LLMClient
from app.models.bom import BOM, BOMEntry
from app.models.device_spec import DeviceSpec
from app.parts_db.db import PartsDB

SYSTEM_PROMPT = """\
You are a hardware parts selector. Given a device specification and a list of \
available parts, select the best components to build the device.

Rules:
- ONLY select parts from the provided catalog (use exact MPNs)
- Select ONE main board (ESP32 or Pico based on requirements)
- Select sensors/actuators/displays matching the requirements
- Include power components if battery-powered
- Include basic mechanical parts (standoffs, wires)
- Prefer I2C parts when possible (fewer pins)
- Stay within budget if specified
- Choose common, well-documented parts for beginners

Return JSON:
{
  "board": {"part_mpn": "...", "name": "...", "quantity": 1, \
"unit_price": 0, "category": "board", "notes": "why selected"},
  "components": [{"part_mpn": "...", "name": "...", "quantity": 1, \
"unit_price": 0, "category": "...", "notes": "..."}],
  "power": [{"part_mpn": "...", "name": "...", "quantity": 1, \
"unit_price": 0, "category": "power", "notes": "..."}],
  "mechanical": [{"part_mpn": "...", "name": "...", "quantity": 1, \
"unit_price": 0, "category": "mechanical", "notes": "..."}]
}"""


class PartsSelector:
    def __init__(self, llm: LLMClient, parts_db: PartsDB):
        self.llm = llm
        self.parts_db = parts_db

    async def run(self, spec: DeviceSpec) -> BOM:
        catalog = await self.parts_db.get_summary()

        prompt = (
            f"Device specification:\n{spec.model_dump_json(indent=2)}"
            f"\n\nAvailable parts catalog:\n{catalog}"
        )
        result = await self.llm.generate_structured(
            system=SYSTEM_PROMPT, prompt=prompt
        )

        board = await self._make_entry(result["board"])
        components = [await self._make_entry(c) for c in result.get("components", [])]
        power = [await self._make_entry(p) for p in result.get("power", [])]
        mechanical = [await self._make_entry(m) for m in result.get("mechanical", [])]

        return BOM(
            board=board, components=components, power=power, mechanical=mechanical
        )

    async def _make_entry(self, data: dict) -> BOMEntry:
        part = await self.parts_db.get_by_mpn(data["part_mpn"])
        price = 0.0
        supplier_url = ""
        if part and part.supplier_links:
            price = part.supplier_links[0].price
            supplier_url = part.supplier_links[0].url
        return BOMEntry(
            part_mpn=data["part_mpn"],
            name=data.get("name", data["part_mpn"]),
            quantity=data.get("quantity", 1),
            unit_price=data.get("unit_price", 0) or price,
            category=data.get("category", ""),
            supplier_url=supplier_url,
            notes=data.get("notes", ""),
        )
