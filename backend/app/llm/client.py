import json
import re
import httpx
import logging

logger = logging.getLogger(__name__)


class LLMClient:
    """Thin wrapper around OpenRouter API for structured and text generation."""

    def __init__(
        self,
        api_key: str,
        model: str = "anthropic/claude-sonnet-4-20250514",
        base_url: str = "https://openrouter.ai/api/v1",
    ):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url
        self._http = httpx.AsyncClient(
            base_url=base_url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            timeout=120.0,
        )

    async def generate_structured(
        self,
        system: str,
        prompt: str,
        schema: dict | None = None,
        max_retries: int = 3,
    ) -> dict:
        """Generate a structured JSON response from the LLM.

        Args:
            system: System message
            prompt: User prompt
            schema: Expected JSON schema (included in system message as guidance)
            max_retries: Number of retry attempts

        Returns:
            Parsed JSON dict
        """
        if schema:
            system += f"\n\nRespond with valid JSON matching this schema:\n{json.dumps(schema, indent=2)}"
        system += "\n\nIMPORTANT: Respond ONLY with valid JSON. No markdown, no code fences, no explanatory text."

        for attempt in range(max_retries):
            try:
                response = await self._http.post(
                    "/chat/completions",
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system},
                            {"role": "user", "content": prompt},
                        ],
                        "temperature": 0.3,
                    },
                )
                response.raise_for_status()
                content = response.json()["choices"][0]["message"]["content"]
                return self._parse_json(content)
            except (json.JSONDecodeError, KeyError) as e:
                logger.warning(f"Attempt {attempt + 1} failed to parse JSON: {e}")
                if attempt == max_retries - 1:
                    raise ValueError(
                        f"Failed to get valid JSON after {max_retries} attempts"
                    ) from e
            except httpx.HTTPStatusError as e:
                logger.warning(f"HTTP error on attempt {attempt + 1}: {e}")
                if attempt == max_retries - 1:
                    raise
        raise ValueError("Unreachable")

    async def generate_text(self, system: str, prompt: str) -> str:
        """Generate a plain text response from the LLM."""
        response = await self._http.post(
            "/chat/completions",
            json={
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.5,
            },
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]

    def _parse_json(self, content: str) -> dict:
        """Parse JSON from LLM response, handling common formatting issues."""
        content = content.strip()
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            pass

        # Try extracting from markdown code fences
        match = re.search(
            r"```(?:json)?\s*\n?(.*?)\n?\s*```", content, re.DOTALL
        )
        if match:
            return json.loads(match.group(1).strip())

        # Try finding first { to last }
        start = content.find("{")
        end = content.rfind("}")
        if start != -1 and end != -1:
            return json.loads(content[start : end + 1])

        raise json.JSONDecodeError("No valid JSON found in response", content, 0)

    async def close(self):
        await self._http.aclose()
