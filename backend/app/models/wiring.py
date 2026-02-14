from pydantic import BaseModel


class Connection(BaseModel):
    from_part: str
    from_pin: str
    to_part: str
    to_pin: str
    wire_color: str = "gray"
    signal_type: str = ""  # "i2c_sda", "spi_mosi", "power", "ground", etc.


class PinAssignment(BaseModel):
    board_pin: str
    connected_to: str  # part name
    function: str


class WiringDiagram(BaseModel):
    svg_content: str = ""
    connections: list[Connection] = []
    pin_assignments: list[PinAssignment] = []
    buses: list[dict] = []  # [{type: "i2c", devices: [...]}]
