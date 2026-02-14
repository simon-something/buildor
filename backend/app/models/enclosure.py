from pydantic import BaseModel


class ComponentPosition(BaseModel):
    part_mpn: str
    x_mm: float
    y_mm: float
    z_mm: float
    rotation_deg: float = 0.0


class EnclosureDesign(BaseModel):
    stl_path: str = ""
    step_path: str = ""
    gltf_path: str = ""
    stl_data: bytes | None = None
    dimensions_mm: list[float] = []  # [x, y, z]
    wall_thickness_mm: float = 2.0
    component_positions: list[ComponentPosition] = []
    features: list[str] = []  # ["ventilation_slots", "mounting_tabs", etc.]
