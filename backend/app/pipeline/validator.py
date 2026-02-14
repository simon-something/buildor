from __future__ import annotations

from typing import Any, Protocol, runtime_checkable

from app.models.bom import BOM
from app.models.device_spec import DeviceSpec
from app.models.part import Part
from app.models.validation import ValidationCheck, ValidationReport


@runtime_checkable
class PartsDB(Protocol):
    async def get_by_mpn(self, mpn: str) -> Part | None: ...


class Validator:
    """Validates a BOM against a DeviceSpec with deterministic checks."""

    def __init__(self, parts_db: PartsDB | None = None):
        self.parts_db = parts_db

    async def run(
        self,
        bom: BOM,
        spec: DeviceSpec,
        parts: dict[str, Part] | None = None,
    ) -> ValidationReport:
        """Run all validation checks.

        Args:
            bom: The bill of materials to validate
            spec: The device specification to validate against
            parts: Optional dict of mpn -> Part for detailed checks. If not provided
                   and parts_db is set, will look up parts from DB.
        """
        if parts is None and self.parts_db:
            parts = {}
            for entry in bom.all_entries:
                part = await self.parts_db.get_by_mpn(entry.part_mpn)
                if part:
                    parts[entry.part_mpn] = part

        parts = parts or {}
        checks = [
            self._check_power_budget(bom, parts),
            self._check_voltage_compatibility(bom, parts),
            self._check_pin_availability(bom, parts),
            self._check_interface_compatibility(bom, parts),
            self._check_budget(bom, spec),
        ]

        suggestions = self._generate_suggestions(checks, bom, spec)

        return ValidationReport(checks=checks, suggestions=suggestions)

    def _check_power_budget(
        self, bom: BOM, parts: dict[str, Part]
    ) -> ValidationCheck:
        """Check total current draw doesn't exceed board supply."""
        total_current = 0.0
        board_supply = 500.0  # Default USB supply mA

        for entry in bom.all_entries:
            part = parts.get(entry.part_mpn)
            if part and part.electrical:
                if part.category == "board":
                    board_supply = 500.0
                else:
                    total_current += part.electrical.current_draw_mA * entry.quantity

        passed = total_current <= board_supply
        return ValidationCheck(
            name="power_budget",
            passed=passed,
            details=f"Total draw: {total_current:.0f}mA, Supply: {board_supply:.0f}mA"
            + ("" if passed else f" — OVER by {total_current - board_supply:.0f}mA"),
            severity="error",
        )

    def _check_voltage_compatibility(
        self, bom: BOM, parts: dict[str, Part]
    ) -> ValidationCheck:
        """Check all parts operate within compatible voltage ranges."""
        board_logic = 3.3  # Default

        for entry in bom.all_entries:
            part = parts.get(entry.part_mpn)
            if part and part.category == "board" and part.electrical:
                board_logic = part.electrical.logic_level
                break

        issues: list[str] = []
        for entry in bom.all_entries:
            part = parts.get(entry.part_mpn)
            if part and part.electrical and part.category != "board":
                if (
                    part.electrical.logic_level > 0
                    and part.electrical.logic_level != board_logic
                ):
                    if abs(part.electrical.logic_level - board_logic) > 1.8:
                        issues.append(
                            f"{part.name}: needs {part.electrical.logic_level}V logic, board is {board_logic}V"
                        )

        passed = len(issues) == 0
        return ValidationCheck(
            name="voltage_compatibility",
            passed=passed,
            details="All parts compatible"
            if passed
            else f"Issues: {'; '.join(issues)}",
            severity="error",
        )

    def _check_pin_availability(
        self, bom: BOM, parts: dict[str, Part]
    ) -> ValidationCheck:
        """Check board has enough pins for all components."""
        needed: dict[str, int] = {
            "gpio": 0,
            "i2c": 0,
            "spi": 0,
            "uart": 0,
            "analog": 0,
        }

        for entry in bom.all_entries:
            part = parts.get(entry.part_mpn)
            if part and part.electrical and part.category != "board":
                iface = part.electrical.interface
                interfaces = [iface] if isinstance(iface, str) else iface
                for i in interfaces:
                    if i in needed:
                        if i in ("i2c", "spi"):
                            needed[i] = 1  # Shared bus, just need 1
                        else:
                            needed[i] += entry.quantity

        # Typical board pin counts (conservative)
        available = {"gpio": 20, "i2c": 1, "spi": 2, "uart": 2, "analog": 6}

        issues: list[str] = []
        for pin_type, count in needed.items():
            if count > available.get(pin_type, 0):
                issues.append(
                    f"Need {count} {pin_type}, have {available.get(pin_type, 0)}"
                )

        passed = len(issues) == 0
        return ValidationCheck(
            name="pin_availability",
            passed=passed,
            details="Sufficient pins available"
            if passed
            else f"Pin conflicts: {'; '.join(issues)}",
            severity="error",
        )

    def _check_interface_compatibility(
        self, bom: BOM, parts: dict[str, Part]
    ) -> ValidationCheck:
        """Check for I2C address conflicts and bus issues."""
        i2c_addresses: dict[str, str] = {}
        issues: list[str] = []

        for entry in bom.all_entries:
            part = parts.get(entry.part_mpn)
            if part and part.electrical and part.electrical.i2c_address:
                addr = part.electrical.i2c_address
                if addr in i2c_addresses:
                    issues.append(
                        f"I2C conflict at {addr}: {i2c_addresses[addr]} and {part.name}"
                    )
                else:
                    i2c_addresses[addr] = part.name

        passed = len(issues) == 0
        return ValidationCheck(
            name="interface_compatibility",
            passed=passed,
            details="No bus conflicts"
            if passed
            else f"Conflicts: {'; '.join(issues)}",
            severity="error",
        )

    def _check_budget(self, bom: BOM, spec: DeviceSpec) -> ValidationCheck:
        """Check total cost against budget constraint."""
        if spec.constraints.budget_usd is None:
            return ValidationCheck(
                name="budget",
                passed=True,
                details="No budget constraint specified",
                severity="warning",
            )

        passed = bom.total_cost <= spec.constraints.budget_usd
        return ValidationCheck(
            name="budget",
            passed=passed,
            details=f"Total: ${bom.total_cost:.2f}, Budget: ${spec.constraints.budget_usd:.2f}"
            + (
                ""
                if passed
                else f" — OVER by ${bom.total_cost - spec.constraints.budget_usd:.2f}"
            ),
            severity="warning",
        )

    def _generate_suggestions(
        self,
        checks: list[ValidationCheck],
        bom: BOM,
        spec: DeviceSpec,
    ) -> list[str]:
        suggestions: list[str] = []
        for check in checks:
            if not check.passed:
                if check.name == "power_budget":
                    suggestions.append(
                        "Consider adding an external power supply or reducing component count"
                    )
                elif check.name == "voltage_compatibility":
                    suggestions.append(
                        "Consider adding a logic level shifter (e.g., BSS138-based module)"
                    )
                elif check.name == "pin_availability":
                    suggestions.append(
                        "Consider using an I2C GPIO expander (e.g., MCP23017) or a board with more pins"
                    )
                elif check.name == "interface_compatibility":
                    suggestions.append(
                        "Consider using an I2C multiplexer (e.g., TCA9548A) to resolve address conflicts"
                    )
                elif check.name == "budget":
                    suggestions.append(
                        "Consider cheaper alternatives or reducing features"
                    )
        return suggestions
