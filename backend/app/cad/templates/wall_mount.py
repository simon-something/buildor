"""Wall-mount enclosure template for wall_mount device category.

Generates a flat-backed rectangular enclosure with mounting tabs on the
rear panel, suitable for wall-mounted sensors, controllers, and similar
devices.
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

    # Back (+Y) -- the wall-facing side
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


def _add_mounting_tabs(
    mesh: trimesh.Trimesh,
    width: float,
    height: float,
    depth: float,
    wall: float,
) -> trimesh.Trimesh:
    """Add two mounting tabs with screw-hole markers on the back panel."""
    tabs: list[trimesh.Trimesh] = []
    tab_width = 12.0
    tab_height = 18.0
    tab_depth = wall

    for x_offset in [-width / 3, width / 3]:
        # Tab body
        tab = trimesh.creation.box(extents=[tab_width, tab_depth, tab_height])
        tab.apply_translation([x_offset, depth / 2 + tab_depth / 2, height / 4])
        tabs.append(tab)

        # Screw-hole marker (small cylinder protruding from tab)
        hole_marker = trimesh.creation.cylinder(radius=2.0, height=tab_depth * 0.5, sections=16)
        rotation = trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0])
        hole_marker.apply_transform(rotation)
        hole_marker.apply_translation([x_offset, depth / 2 + tab_depth + 0.5, height / 4])
        tabs.append(hole_marker)

    return trimesh.util.concatenate([mesh] + tabs)


def generate(
    width: float,
    height: float,
    depth: float,
    wall_thickness: float,
    components: list[dict],
    features: list[str],
) -> bytes:
    """Generate STL bytes for a wall-mount enclosure.

    Always includes mounting tabs.  Additional features (ventilation, cable
    routing) are added as visual markers.
    """
    mesh = _create_hollow_box(width, height, depth, wall_thickness)
    mesh = _add_mounting_tabs(mesh, width, height, depth, wall_thickness)

    if "ventilation_slots" in features:
        # Add vent markers on the bottom panel
        slots: list[trimesh.Trimesh] = []
        slot_width = width * 0.4
        slot_depth_dim = wall_thickness * 0.5
        slot_height = wall_thickness * 0.3
        for i in range(3):
            slot = trimesh.creation.box(extents=[slot_width, slot_depth_dim, slot_height])
            slot.apply_translation([
                0,
                -depth * 0.2 + i * depth * 0.2,
                -height / 2 - slot_height / 2,
            ])
            slots.append(slot)
        mesh = trimesh.util.concatenate([mesh] + slots)

    return trimesh.exchange.stl.export_stl(mesh)
