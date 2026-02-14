import json

import aiosqlite
from pathlib import Path

from app.models.part import Part

SEED_DATA_DIR = Path(__file__).parent / "seed_data"


class PartsDB:
    def __init__(self, db_path: str = "data/parts.db"):
        self.db_path = db_path

    async def initialize(self):
        """Create the parts table."""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS parts (
                    mpn TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    description TEXT,
                    category TEXT NOT NULL,
                    subcategory TEXT DEFAULT '',
                    data JSON NOT NULL
                )
            """)
            await db.execute("CREATE INDEX IF NOT EXISTS idx_category ON parts(category)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_subcategory ON parts(subcategory)")
            await db.commit()

    async def seed(self):
        """Load all seed data JSON files into the database."""
        async with aiosqlite.connect(self.db_path) as db:
            for json_file in sorted(SEED_DATA_DIR.glob("*.json")):
                parts_data = json.loads(json_file.read_text())
                for part_data in parts_data:
                    part = Part(**part_data)
                    await db.execute(
                        "INSERT OR REPLACE INTO parts (mpn, name, description, category, subcategory, data) VALUES (?, ?, ?, ?, ?, ?)",
                        (part.mpn, part.name, part.description, part.category, part.subcategory, part.model_dump_json()),
                    )
            await db.commit()

    async def get_all(self) -> list[Part]:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT data FROM parts")
            rows = await cursor.fetchall()
            return [Part.model_validate_json(row[0]) for row in rows]

    async def get_by_mpn(self, mpn: str) -> Part | None:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute("SELECT data FROM parts WHERE mpn = ?", (mpn,))
            row = await cursor.fetchone()
            return Part.model_validate_json(row[0]) if row else None

    async def search(self, category: str | None = None, interface: str | None = None,
                     platform: str | None = None, sensor_type: str | None = None,
                     subcategory: str | None = None) -> list[Part]:
        parts = await self.get_all()
        results = parts
        if category:
            results = [p for p in results if p.category == category]
        if subcategory or sensor_type:
            sub = subcategory or sensor_type
            results = [p for p in results if p.subcategory == sub]
        if interface:
            results = [p for p in results if p.electrical and (
                p.electrical.interface == interface or
                (isinstance(p.electrical.interface, list) and interface in p.electrical.interface)
            )]
        if platform:
            results = [p for p in results if platform in p.platform_compatibility]
        return results

    async def get_summary(self) -> str:
        """Get a compact summary of all parts for LLM context."""
        parts = await self.get_all()
        lines = []
        for p in parts:
            iface = ""
            if p.electrical:
                iface = f" [{p.electrical.interface}]" if isinstance(p.electrical.interface, str) else f" [{','.join(p.electrical.interface)}]"
            lines.append(f"- {p.mpn}: {p.name} ({p.category}/{p.subcategory}){iface}")
        return "\n".join(lines)
