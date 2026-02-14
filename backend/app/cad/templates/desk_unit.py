"""Desk-unit enclosure template for the desk device category.

Generates a wider, lower-profile rectangular enclosure with optional tilted
display area, suited for desktop sensor stations, monitors, and similar
stationary devices.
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
    """Build a hollow rectangular shell centred at the origin."""
    panels: list[trimesh.Trimesh] = []

    # Bottom
    bottom = trimesh.creation.box(extents=[width, depth, wall])
    bottom.apply_translation([0, 0, -height / 2 + wall / 2])
    panels.append(bottom)

    # Top
    top = trimesh.creation.box(extents=[width, depth, wall])
    top.apply_translation([0, 0, height / 2 - wall / 2])
    panels.append(top)

    inner_h = height - 2 * wall

    # Front (-Y)
    front = trimesh.creation.box(extents=[width, wall, inner_h])
    front.apply_translation([0, -depth / 2 + wall / 2, 0])
    panels.append(front)

    # Back (+Y)
    back = trimesh.creation.box(extents=[width, wall, inner_h])
    back.apply_translation([0, depth / 2 - wall / 2, 0])
    panels.append(back)

    inner_d = depth - 2 * wall

    # Left (-X)
    left = trimesh.creation.box(extents=[wall, inner_d, inner_h])
    left.apply_translation([-width / 2 + wall / 2, 0, 0])
    panels.append(left)

    # Right (+X)
    right = trimesh.creation.box(extents=[wall, inner_d, inner_h])
    right.apply_translation([width / 2 - wall / 2, 0, 0])
    panels.append(right)

    return trimesh.util.concatenate(panels)


def _add_rubber_feet(
    mesh: trimesh.Trimesh,
    width: float,
    height: float,
    depth: float,
) -> trimesh.Trimesh:
    """Add four small cylindrical feet on the bottom panel."""
    feet: list[trimesh.Trimesh] = []
    foot_radius = 3.0
    foot_height = 2.0
    inset = 8.0

    for x in [-width / 2 + inset, width / 2 - inset]:
        for y in [-depth / 2 + inset, depth / 2 - inset]:
            foot = trimesh.creation.cylinder(
                radius=foot_radius, height=foot_height, sections=16,
            )
            foot.apply_translation([x, y, -height / 2 - foot_height / 2])
            feet.append(foot)

    return trimesh.util.concatenate([mesh] + feet)


def _add_display_cutout_marker(
    mesh: trimesh.Trimesh,
    width: float,
    height: float,
    depth: float,
    wall: float,
) -> trimesh.Trimesh:
    """Add a thin raised rectangle on the front face to mark display location."""
    display_w = width * 0.5
    display_h = height * 0.4
    marker_depth = wall * 0.2

    marker = trimesh.creation.box(extents=[display_w, marker_depth, display_h])
    marker.apply_translation([0, -depth / 2 - marker_depth / 2, height * 0.1])
    return trimesh.util.concatenate([mesh, marker])


def generate(
    width: float,
    height: float,
    depth: float,
    wall_thickness: float,
    components: list[dict],
    features: list[str],
) -> bytes:
    """Generate STL bytes for a desk-unit enclosure.

    Always includes rubber feet.  Adds a display cutout marker when
    ``"display_cutout"`` is in *features*, and ventilation markers when
    ``"ventilation_slots"`` is present.
    """
    mesh = _create_hollow_box(width, height, depth, wall_thickness)
    mesh = _add_rubber_feet(mesh, width, height, depth)

    if "display_cutout" in features:
        mesh = _add_display_cutout_marker(mesh, width, height, depth, wall_thickness)

    if "ventilation_slots" in features:
        slots: list[trimesh.Trimesh] = []
        slot_width = width * 0.4
        slot_depth_dim = wall_thickness * 0.5
        slot_h = wall_thickness * 0.3
        for i in range(4):
            slot = trimesh.creation.box(extents=[slot_width, slot_depth_dim, slot_h])
            slot.apply_translation([
                0,
                depth / 2 + slot_depth_dim / 2,
                -height * 0.15 + i * height * 0.1,
            ])
            slots.append(slot)
        mesh = trimesh.util.concatenate([mesh] + slots)

    if "cable_routing" in features:
        cable_marker = trimesh.creation.cylinder(
            radius=3.5, height=wall_thickness * 1.5, sections=16,
        )
        rotation = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
        cable_marker.apply_transform(rotation)
        cable_marker.apply_translation([0, depth / 2, -height / 4])
        mesh = trimesh.util.concatenate([mesh, cable_marker])

    return trimesh.exchange.stl.export_stl(mesh)
