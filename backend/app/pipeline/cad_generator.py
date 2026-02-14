"""Pipeline stage that generates a parametric 3D enclosure for the device.

Unlike most other pipeline stages this one does **not** require an LLM --
dimensions and geometry are computed deterministically from the BOM and
device specification.
"""

from __future__ import annotations

from app.cad.renderer import render_enclosure
from app.models.bom import BOM
from app.models.device_spec import DeviceSpec
from app.models.enclosure import EnclosureDesign


class CADGenerator:
    """Generate an :class:`EnclosureDesign` from a BOM and DeviceSpec."""

    def __init__(self) -> None:
        pass  # No LLM needed for CAD

    async def run(self, bom: BOM, spec: DeviceSpec) -> EnclosureDesign:
        """Compute enclosure dimensions, place components, and produce STL.

        Parameters
        ----------
        bom : Bill of Materials containing all parts
        spec : parsed device specification with category and constraints

        Returns
        -------
        EnclosureDesign with dimensions, component positions, features, and
        (when possible) binary STL data.
        """
        category = spec.category
        return render_enclosure(category=category, bom=bom, spec=spec)
