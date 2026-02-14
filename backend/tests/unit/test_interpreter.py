import pytest
from unittest.mock import AsyncMock
from app.pipeline.interpreter import Interpreter
from app.models.device_spec import DeviceSpec


@pytest.fixture
def mock_llm():
    return AsyncMock()


@pytest.mark.asyncio
async def test_interpret_co2_monitor(mock_llm):
    mock_llm.generate_structured.return_value = {
        "name": "Portable CO2 Monitor",
        "description": "A handheld CO2 monitor with display and buzzer alert",
        "category": "handheld",
        "platform_preference": "esp32",
        "requirements": {
            "sensors": [{"type": "co2", "range": "400-5000ppm"}],
            "display": {"type": "oled", "size": "0.96"},
            "connectivity": ["wifi"],
            "power": "battery",
            "ui_elements": ["buzzer", "button"],
        },
        "constraints": {"indoor_outdoor": "indoor"},
    }
    interpreter = Interpreter(mock_llm)
    spec = await interpreter.run("I want a portable CO2 monitor with a display and buzzer")
    assert isinstance(spec, DeviceSpec)
    assert spec.category == "handheld"
    assert len(spec.requirements.sensors) == 1
    assert spec.requirements.sensors[0].type == "co2"
    assert spec.requirements.power == "battery"


@pytest.mark.asyncio
async def test_interpret_weather_station(mock_llm):
    mock_llm.generate_structured.return_value = {
        "name": "Desktop Weather Station",
        "description": "Indoor weather station with temp, humidity, pressure display",
        "category": "desk",
        "platform_preference": "auto",
        "requirements": {
            "sensors": [
                {"type": "temperature"},
                {"type": "humidity"},
                {"type": "pressure"},
            ],
            "display": {"type": "oled", "size": "1.3"},
            "connectivity": ["wifi"],
            "power": "usb",
            "ui_elements": ["button"],
        },
        "constraints": {"indoor_outdoor": "indoor"},
    }
    interpreter = Interpreter(mock_llm)
    spec = await interpreter.run("build me a weather station")
    assert len(spec.requirements.sensors) == 3
    assert spec.category == "desk"
    assert spec.requirements.power == "usb"


@pytest.mark.asyncio
async def test_interpret_smart_doorbell(mock_llm):
    mock_llm.generate_structured.return_value = {
        "name": "Smart Doorbell",
        "description": "WiFi doorbell with motion sensor and notification",
        "category": "wall_mount",
        "platform_preference": "esp32",
        "requirements": {
            "sensors": [{"type": "motion"}],
            "connectivity": ["wifi"],
            "power": "both",
            "ui_elements": ["button", "led", "buzzer"],
        },
        "constraints": {"indoor_outdoor": "outdoor"},
    }
    interpreter = Interpreter(mock_llm)
    spec = await interpreter.run("smart doorbell with motion detection")
    assert spec.category == "wall_mount"
    assert spec.platform_preference == "esp32"


@pytest.mark.asyncio
async def test_interpret_calls_llm_with_schema(mock_llm):
    mock_llm.generate_structured.return_value = {
        "name": "Test",
        "description": "Test device",
    }
    interpreter = Interpreter(mock_llm)
    await interpreter.run("test prompt")
    mock_llm.generate_structured.assert_called_once()
    call_args = mock_llm.generate_structured.call_args
    assert "schema" in call_args.kwargs or len(call_args.args) >= 3
