"""Enclosure renderer that selects a template, computes dimensions, and
produces an :class:`EnclosureDesign`.
"""

from __future__ import annotations

from app.cad.templates import box, desk_unit, wall_mount
from app.models.bom import BOM
from app.models.device_spec import DeviceSpec
from app.models.enclosure import ComponentPosition, EnclosureDesign

# Approximate physical sizes (mm) for common component categories.
# Used when the BOM does not carry explicit dimensions.
_DEFAULT_COMPONENT_SIZES: dict[str, tuple[float, float, float]] = {
    "board":   (55.0, 28.0, 12.0),
    "sensor":  (15.0, 12.0, 5.0),
    "display": (30.0, 20.0, 5.0),
    "actuator": (25.0, 20.0, 15.0),
    "power":   (20.0, 15.0, 10.0),
    "connectivity": (18.0, 14.0, 4.0),
    "ui":      (12.0, 12.0, 8.0),
}

# Minimum padding around the packed components (mm).
_PADDING_MM = 10.0

# Maps device category -> template module.
_TEMPLATE_MAP = {
    "handheld":   box,
    "wearable":   box,
    "wall_mount": wall_mount,
    "desk":       desk_unit,
}


def _component_size(category: str) -> tuple[float, float, float]:
    """Return (width, depth, height) for a BOM entry category."""
    return _DEFAULT_COMPONENT_SIZES.get(category, (15.0, 15.0, 8.0))


def _infer_features(spec: DeviceSpec) -> list[str]:
    """Derive a list of enclosure feature strings from the device spec."""
    features: list[str] = []

    # Ventilation if there are sensors that might generate heat or need
    # air flow, or if there are actuators.
    has_sensors = bool(spec.requirements.sensors)
    has_actuators = bool(spec.requirements.actuators)
    if has_sensors or has_actuators:
        features.append("ventilation_slots")

    # Cable routing for USB / wired power
    if spec.requirements.power in ("usb", "both"):
        features.append("cable_routing")

    # Display cutout for devices with a screen
    if spec.requirements.display:
        features.append("display_cutout")

    # Mounting tabs for wall-mount devices (template adds them regardless,
    # but we track in features for metadata).
    if spec.category == "wall_mount":
        features.append("mounting_tabs")

    return features


def render_enclosure(
    category: str,
    bom: BOM,
    spec: DeviceSpec,
) -> EnclosureDesign:
    """Compute enclosure dimensions, place components, and generate STL.

    Parameters
    ----------
    category : device category (``"handheld"``, ``"desk"``, etc.)
    bom : Bill of Materials
    spec : parsed device specification

    Returns
    -------
    EnclosureDesign
    """
    wall_thickness = 2.0

    # ----- Compute required interior volume -----
    all_entries = [bom.board] + bom.components + bom.power + bom.mechanical
    component_info: list[dict] = []
    total_w = 0.0
    max_d = 0.0
    max_h = 0.0

    x_cursor = 0.0  # simple left-to-right packing along X

    for entry in all_entries:
        w, d, h = _component_size(entry.category)
        component_info.append({
            "part_mpn": entry.part_mpn,
            "name": entry.name,
            "x": x_cursor,
            "y": 0.0,
            "z": 0.0,
            "w": w,
            "d": d,
            "h": h,
        })
        x_cursor += w + 2.0  # 2 mm gap between components
        total_w = x_cursor - 2.0  # remove trailing gap
        max_d = max(max_d, d)
        max_h = max(max_h, h)

    # Outer enclosure dimensions (interior + padding + walls)
    enc_width = total_w + 2 * _PADDING_MM + 2 * wall_thickness
    enc_depth = max_d + 2 * _PADDING_MM + 2 * wall_thickness
    enc_height = max_h + 2 * _PADDING_MM + 2 * wall_thickness

    # Respect any user-provided size constraints
    if spec.constraints.max_size_mm:
        mx, my, mz = spec.constraints.max_size_mm
        enc_width = min(enc_width, mx)
        enc_depth = min(enc_depth, my)
        enc_height = min(enc_height, mz)

    # Build ComponentPosition list -- positions are relative to the
    # enclosure interior origin (bottom-left-front corner).
    positions: list[ComponentPosition] = []
    for ci in component_info:
        positions.append(ComponentPosition(
            part_mpn=ci["part_mpn"],
            x_mm=ci["x"] + _PADDING_MM + wall_thickness,
            y_mm=ci["y"] + _PADDING_MM + wall_thickness,
            z_mm=ci["z"] + _PADDING_MM + wall_thickness,
        ))

    features = _infer_features(spec)

    # ----- Generate STL via the appropriate template -----
    template = _TEMPLATE_MAP.get(category, box)

    stl_data: bytes | None = None
    try:
        stl_data = template.generate(
            width=enc_width,
            height=enc_height,
            depth=enc_depth,
            wall_thickness=wall_thickness,
            components=component_info,
            features=features,
        )
    except Exception:
        # If 3D generation fails for any reason, we still return valid
        # metadata with stl_path empty.
        pass

    stl_path = ""
    if stl_data is not None:
        stl_path = "enclosure.stl"

    return EnclosureDesign(
        stl_path=stl_path,
        stl_data=stl_data,
        dimensions_mm=[enc_width, enc_depth, enc_height],
        wall_thickness_mm=wall_thickness,
        component_positions=positions,
        features=features,
    )
