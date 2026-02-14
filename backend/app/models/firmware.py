from pydantic import BaseModel
from typing import Literal


class FirmwareFile(BaseModel):
    path: str
    content: str


class Dependency(BaseModel):
    name: str
    version: str = ""


class FirmwareProject(BaseModel):
    platform: Literal["esp32_arduino", "pico_micropython"]
    files: list[FirmwareFile] = []
    dependencies: list[Dependency] = []
    build_instructions: str = ""
