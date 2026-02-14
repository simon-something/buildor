import json
import pytest
from unittest.mock import AsyncMock, MagicMock
from app.llm.client import LLMClient


@pytest.fixture
def client():
    return LLMClient(api_key="test-key", model="anthropic/claude-sonnet-4-20250514")


class TestParseJson:
    def test_parse_direct_json(self, client):
        result = client._parse_json('{"name": "test"}')
        assert result == {"name": "test"}

    def test_parse_json_in_code_fence(self, client):
        content = '```json\n{"name": "test"}\n```'
        result = client._parse_json(content)
        assert result == {"name": "test"}

    def test_parse_json_with_surrounding_text(self, client):
        content = 'Here is the result: {"name": "test"} Hope this helps!'
        result = client._parse_json(content)
        assert result == {"name": "test"}

    def test_parse_json_with_whitespace(self, client):
        result = client._parse_json('  \n{"name": "test"}\n  ')
        assert result == {"name": "test"}

    def test_parse_invalid_json_raises(self, client):
        with pytest.raises(json.JSONDecodeError):
            client._parse_json("not json at all")


class TestGenerateStructured:
    @pytest.mark.asyncio
    async def test_successful_structured_output(self, client):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": '{"name": "test"}'}}]
        }
        mock_response.raise_for_status = MagicMock()

        client._http = AsyncMock()
        client._http.post = AsyncMock(return_value=mock_response)

        result = await client.generate_structured(
            system="You are a test assistant.",
            prompt="Parse this",
            schema={"type": "object", "properties": {"name": {"type": "string"}}},
        )
        assert result == {"name": "test"}

    @pytest.mark.asyncio
    async def test_retry_on_invalid_json(self, client):
        bad_response = MagicMock()
        bad_response.json.return_value = {
            "choices": [{"message": {"content": "not json"}}]
        }
        bad_response.raise_for_status = MagicMock()

        good_response = MagicMock()
        good_response.json.return_value = {
            "choices": [{"message": {"content": '{"name": "fixed"}'}}]
        }
        good_response.raise_for_status = MagicMock()

        client._http = AsyncMock()
        client._http.post = AsyncMock(side_effect=[bad_response, good_response])

        result = await client.generate_structured(system="sys", prompt="test")
        assert result == {"name": "fixed"}


class TestGenerateText:
    @pytest.mark.asyncio
    async def test_successful_text_output(self, client):
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Hello world"}}]
        }
        mock_response.raise_for_status = MagicMock()

        client._http = AsyncMock()
        client._http.post = AsyncMock(return_value=mock_response)

        result = await client.generate_text(system="sys", prompt="hi")
        assert result == "Hello world"
