from app.llm.client import LLMClient
from app.models.bom import BOM
from app.models.wiring import WiringDiagram, Connection, PinAssignment
from app.models.part import Part


WIRE_COLORS = {
    "power": "#ff4444",
    "ground": "#333333",
    "i2c_sda": "#4488ff",
    "i2c_scl": "#44bbff",
    "spi_mosi": "#ff8844",
    "spi_miso": "#ffbb44",
    "spi_sck": "#ff6644",
    "spi_cs": "#ffaa44",
    "uart_tx": "#44ff88",
    "uart_rx": "#88ff44",
    "gpio": "#aa88ff",
    "analog": "#ff44aa",
    "data": "#44ffaa",
}

SYSTEM_PROMPT = """You are a hardware wiring assistant. Given a bill of materials with a main board and components, assign GPIO pins for each connection.

Rules:
- Use real pin names for the board (e.g., GPIO21 for ESP32, GP0 for Pico)
- I2C devices share SDA/SCL bus (ESP32: GPIO21/GPIO22, Pico: GP4/GP5)
- SPI devices share MOSI/MISO/SCK, each gets unique CS pin
- UART devices need TX/RX pairs
- Don't assign the same GPIO to multiple functions
- Power (VIN/3V3/5V) and GND connections are separate from GPIO

Return a JSON object with:
{
  "connections": [
    {"from_part": "board_name", "from_pin": "GPIO21", "to_part": "sensor_name", "to_pin": "SDA", "signal_type": "i2c_sda"},
    ...
  ],
  "pin_assignments": [
    {"board_pin": "GPIO21", "connected_to": "BME280", "function": "I2C SDA"},
    ...
  ],
  "buses": [
    {"type": "i2c", "devices": ["BME280", "SSD1306"]},
    ...
  ]
}

Include power and ground connections for every component."""


class WiringGenerator:
    def __init__(self, llm: LLMClient):
        self.llm = llm

    async def run(self, bom: BOM, parts: dict[str, Part] | None = None) -> WiringDiagram:
        """Generate wiring diagram from BOM."""
        component_desc = self._build_component_description(bom, parts)

        result = await self.llm.generate_structured(
            system=SYSTEM_PROMPT,
            prompt=f"Generate wiring for this build:\n\nBoard: {bom.board.name} ({bom.board.part_mpn})\n\nComponents:\n{component_desc}",
        )

        connections = [Connection(
            from_part=c["from_part"],
            from_pin=c["from_pin"],
            to_part=c["to_part"],
            to_pin=c["to_pin"],
            wire_color=WIRE_COLORS.get(c.get("signal_type", "gpio"), "#aa88ff"),
            signal_type=c.get("signal_type", ""),
        ) for c in result.get("connections", [])]

        pin_assignments = [PinAssignment(
            board_pin=p["board_pin"],
            connected_to=p["connected_to"],
            function=p["function"],
        ) for p in result.get("pin_assignments", [])]

        buses = result.get("buses", [])

        svg = self._render_svg(bom, connections)

        return WiringDiagram(
            svg_content=svg,
            connections=connections,
            pin_assignments=pin_assignments,
            buses=buses,
        )

    def _build_component_description(self, bom: BOM, parts: dict[str, Part] | None) -> str:
        lines = []
        for entry in bom.components + bom.power:
            part = parts.get(entry.part_mpn) if parts else None
            if part and part.electrical:
                iface = part.electrical.interface
                if isinstance(iface, list):
                    iface = ", ".join(iface)
                lines.append(f"- {entry.name} ({entry.part_mpn}): interface={iface}")
            else:
                lines.append(f"- {entry.name} ({entry.part_mpn})")
        return "\n".join(lines)

    def _render_svg(self, bom: BOM, connections: list[Connection]) -> str:
        """Generate a simple SVG wiring diagram."""
        components = [bom.board] + bom.components + bom.power
        n = len(components)

        # Layout: board on left, components stacked on right
        width = 800
        row_height = 60
        height = max(400, (n + 1) * row_height + 40)
        board_x, board_y = 100, height // 2

        svg_parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
            f'style="background:#1a1a2e;font-family:monospace">',
        ]

        # Draw board
        svg_parts.append(
            f'<rect x="{board_x - 60}" y="{board_y - 40}" width="120" height="80" '
            f'rx="8" fill="#2d3748" stroke="#4a90d9" stroke-width="2"/>'
        )
        svg_parts.append(
            f'<text x="{board_x}" y="{board_y + 5}" text-anchor="middle" '
            f'fill="#e2e8f0" font-size="11">{bom.board.name}</text>'
        )

        # Draw components
        comp_x = 600
        comp_positions = {}
        for i, comp in enumerate(bom.components + bom.power):
            cy = 40 + i * row_height
            comp_positions[comp.name] = (comp_x, cy)
            comp_positions[comp.part_mpn] = (comp_x, cy)
            svg_parts.append(
                f'<rect x="{comp_x - 70}" y="{cy - 20}" width="140" height="40" '
                f'rx="6" fill="#2d3748" stroke="#68d391" stroke-width="1.5"/>'
            )
            svg_parts.append(
                f'<text x="{comp_x}" y="{cy + 4}" text-anchor="middle" '
                f'fill="#e2e8f0" font-size="10">{comp.name}</text>'
            )

        # Draw wires
        for conn in connections:
            to_key = conn.to_part
            if to_key in comp_positions:
                cx, cy = comp_positions[to_key]
                color = conn.wire_color
                mid_x = (board_x + 60 + comp_x - 70) // 2
                svg_parts.append(
                    f'<path d="M {board_x + 60} {board_y} C {mid_x} {board_y}, {mid_x} {cy}, {comp_x - 70} {cy}" '
                    f'fill="none" stroke="{color}" stroke-width="1.5" opacity="0.8"/>'
                )
                svg_parts.append(
                    f'<text x="{board_x + 65}" y="{board_y - 3}" fill="{color}" font-size="8">{conn.from_pin}</text>'
                )
                svg_parts.append(
                    f'<text x="{comp_x - 75}" y="{cy - 3}" fill="{color}" font-size="8" text-anchor="end">{conn.to_pin}</text>'
                )

        # Legend
        svg_parts.append(f'<text x="10" y="{height - 10}" fill="#718096" font-size="9">Generated by Buildor</text>')

        svg_parts.append('</svg>')
        return "\n".join(svg_parts)
