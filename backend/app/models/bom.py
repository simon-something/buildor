from pydantic import BaseModel, computed_field


class BOMEntry(BaseModel):
    part_mpn: str
    name: str
    quantity: int = 1
    unit_price: float = 0.0
    category: str
    supplier_url: str = ""
    notes: str = ""


class BOM(BaseModel):
    board: BOMEntry
    components: list[BOMEntry] = []
    power: list[BOMEntry] = []
    mechanical: list[BOMEntry] = []

    @computed_field
    @property
    def total_cost(self) -> float:
        all_entries = [self.board] + self.components + self.power + self.mechanical
        return sum(e.unit_price * e.quantity for e in all_entries)

    @computed_field
    @property
    def all_entries(self) -> list[BOMEntry]:
        return [self.board] + self.components + self.power + self.mechanical
