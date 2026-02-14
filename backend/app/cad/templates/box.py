"""Box enclosure template for handheld and wearable device categories.

Generates a compact rectangular enclosure with rounded proportions suitable
for portable devices. Includes optional ventilation slots and cable routing
cutouts on the side walls.
"""

from __future__ import annotations

import trimesh
import numpy as np


def _create_hollow_box(
    width: float,
    height: float,
    depth: float,
    wall: float,
) -> trimesh.Trimesh:
    """Build a hollow rectangular enclosure from six wall panels.

    The box is centred at the origin.  *width* runs along X, *depth* along Y,
    and *height* along Z.
    """
    panels: list[trimesh.Trimesh] = []

    # Bottom panel
    bottom = trimesh.creation.box(extents=[width, depth, wall])
    bottom.apply_translation([0, 0, -height / 2 + wall / 2])
    panels.append(bottom)

    # Top panel (lid)
    top = trimesh.creation.box(extents=[width, depth, wall])
    top.apply_translation([0, 0, height / 2 - wall / 2])
    panels.append(top)

    inner_h = height - 2 * wall

    # Front wall (-Y)
    front = trimesh.creation.box(extents=[width, wall, inner_h])
    front.apply_translation([0, -depth / 2 + wall / 2, 0])
    panels.append(front)

    # Back wall (+Y)
    back = trimesh.creation.box(extents=[width, wall, inner_h])
    back.apply_translation([0, depth / 2 - wall / 2, 0])
    panels.append(back)

    inner_d = depth - 2 * wall

    # Left wall (-X)
    left = trimesh.creation.box(extents=[wall, inner_d, inner_h])
    left.apply_translation([-width / 2 + wall / 2, 0, 0])
    panels.append(left)

    # Right wall (+X)
    right = trimesh.creation.box(extents=[wall, inner_d, inner_h])
    right.apply_translation([width / 2 - wall / 2, 0, 0])
    panels.append(right)

    return trimesh.util.concatenate(panels)


def _add_ventilation_slots(
    mesh: trimesh.Trimesh,
    width: float,
    height: float,
    depth: float,
    wall: float,
) -> trimesh.Trimesh:
    """Append thin slot markers on the top panel to indicate ventilation.

    Since boolean difference is unavailable without manifold3d we represent
    ventilation slots as thin raised ridges on the top surface.
    """
    slots: list[trimesh.Trimesh] = []
    slot_width = width * 0.5
    slot_depth = wall * 0.5
    slot_height = wall * 0.3
    num_slots = 4
    spacing = depth * 0.6 / max(num_slots, 1)
    start_y = -spacing * (num_slots - 1) / 2

    for i in range(num_slots):
        slot = trimesh.creation.box(extents=[slot_width, slot_depth, slot_height])
        slot.apply_translation([0, start_y + i * spacing, height / 2 + slot_height / 2])
        slots.append(slot)

    return trimesh.util.concatenate([mesh] + slots)


def _add_cable_hole_marker(
    mesh: trimesh.Trimesh,
    width: float,
    height: float,
    depth: float,
    wall: float,
) -> trimesh.Trimesh:
    """Append a small cylinder on the back wall to mark cable routing."""
    cable_marker = trimesh.creation.cylinder(
        radius=3.0,
        height=wall * 1.5,
        sections=16,
    )
    # Rotate to point along Y axis and place on back wall
    rotation = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
    cable_marker.apply_transform(rotation)
    cable_marker.apply_translation([0, depth / 2, -height / 4])
    return trimesh.util.concatenate([mesh, cable_marker])


def generate(
    width: float,
    height: float,
    depth: float,
    wall_thickness: float,
    components: list[dict],
    features: list[str],
) -> bytes:
    """Generate STL bytes for a box-style enclosure.

    Parameters
    ----------
    width : outer width in mm  (X axis)
    height : outer height in mm (Z axis)
    depth : outer depth in mm  (Y axis)
    wall_thickness : wall thickness in mm
    components : list of dicts with component placement info (unused for geometry but reserved)
    features : list of feature strings (e.g. "ventilation_slots", "cable_routing")

    Returns
    -------
    bytes : binary STL data
    """
    mesh = _create_hollow_box(width, height, depth, wall_thickness)

    if "ventilation_slots" in features:
        mesh = _add_ventilation_slots(mesh, width, height, depth, wall_thickness)

    if "cable_routing" in features:
        mesh = _add_cable_hole_marker(mesh, width, height, depth, wall_thickness)

    return trimesh.exchange.stl.export_stl(mesh)
