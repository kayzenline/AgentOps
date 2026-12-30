"""Google Cloud Vertex AI Interactions API adapter for LLMPort.

Uses official Application Default Credentials (ADC) with ``enterprise=True`` on
``aiplatform.googleapis.com`` (no API keys required), stateless turns
(``store=False``), and explicit thinking-level configuration. Imports
``google.genai`` lazily so offline/CI environments remain lightweight.
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import Callable
from typing import Any

from app.core.telemetry import traced
from app.llm.port import LLMRequest, LLMResponse

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
DEFAULT_VERTEX_LOCATION = "global"
DEFAULT_THINKING_LEVEL = "low"
ALLOWED_THINKING_LEVELS = frozenset({"minimal", "low", "medium", "high", "xhigh"})
DEPRECATED_MODEL_PREFIXES = ("gemini-1.5", "gemini-2.0", "gemini-2.5", "gemini-4-argon")
FORBIDDEN_API_KEY_ENVS = ("GOOGLE_API_KEY", "GEMINI_API_KEY", "GOOGLE_GENAI_API_KEY")


class GeminiVertexAdapter:
    """Async ``LLMPort`` implementation backed by Vertex AI Gemini Interactions API."""

    def __init__(
        self,
        *,
        model: str | None = None,
        project: str | None = None,
        location: str | None = None,
        thinking_level: str | None = None,
        max_output_tokens: int = 4096,
        timeout_ms: int = 180_000,
        reject_api_key_envs: bool = True,
        client: Any | None = None,
        sync_fn: Callable[[LLMRequest], LLMResponse] | None = None,
    ) -> None:
        resolved_model = model or os.environ.get("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL
        if not resolved_model.startswith("gemini-") or any(
            resolved_model.startswith(prefix) for prefix in DEPRECATED_MODEL_PREFIXES
        ):
            raise ValueError(f"Unsupported or deprecated Gemini model: {resolved_model!r}")

        resolved_thinking = (
            thinking_level or os.environ.get("GEMINI_THINKING_LEVEL") or DEFAULT_THINKING_LEVEL
        )
        if resolved_thinking not in ALLOWED_THINKING_LEVELS:
            raise ValueError(
                f"GEMINI_THINKING_LEVEL must be one of {sorted(ALLOWED_THINKING_LEVELS)}."
            )

        self.model = resolved_model
        self.project = (
            project
            or os.environ.get("VERTEX_PROJECT")
            or os.environ.get("GOOGLE_CLOUD_PROJECT")
            or ""
        )
        self.location = location or os.environ.get("VERTEX_LOCATION") or DEFAULT_VERTEX_LOCATION
        self.thinking_level = resolved_thinking
        self.max_output_tokens = max_output_tokens
        self.timeout_ms = timeout_ms
        self.reject_api_key_envs = reject_api_key_envs
        self.observed_models: set[str] = set()
        self.total_thought_tokens = 0
        self._client = client
        self._sync_fn = sync_fn

    @traced("agentops.llm")
    async def generate(self, request: LLMRequest) -> LLMResponse:
        return await asyncio.to_thread(self._complete_sync, request)

    def _complete_sync(self, request: LLMRequest) -> LLMResponse:
        if self._sync_fn is not None:
            return self._sync_fn(request)

        client = self._get_client()
        system_parts: list[str] = []
        steps_input: list[dict[str, Any]] = []
        for msg in request.messages:
            if msg.role == "system":
                system_parts.append(msg.content)
            elif msg.role == "user":
                steps_input.append(
                    {
                        "type": "user_input",
                        "content": [{"type": "text", "text": msg.content or "{}"}],
                    }
                )
            elif msg.role == "assistant":
                steps_input.append(
                    {
                        "type": "model_output",
                        "content": [{"type": "text", "text": msg.content or "{}"}],
                    }
                )

        gen_config: dict[str, Any] = {
            "thinking_level": self.thinking_level,
            "max_output_tokens": self.max_output_tokens,
            "temperature": request.temperature,
        }
        kwargs: dict[str, Any] = {
            "model": self.model,
            "input": steps_input,
            "generation_config": gen_config,
            "store": False,
            "automatic_continuation": False,
        }
        if system_parts:
            kwargs["system_instruction"] = "\n\n".join(system_parts)
        if request.response_schema is not None:
            fmt: dict[str, Any] = {"type": "text", "mime_type": "application/json"}
            schema = request.response_schema
            if isinstance(schema, dict) and "properties" in schema:
                fmt["schema"] = schema
            kwargs["response_format"] = fmt

        interaction = client.interactions.create(**kwargs)
        content = _extract_output_text(interaction)
        usage = getattr(interaction, "usage", None)
        tokens_in = int(getattr(usage, "total_input_tokens", 0) or 0)
        tokens_out = int(getattr(usage, "total_output_tokens", 0) or 0)
        thought_tokens = int(getattr(usage, "total_thought_tokens", 0) or 0)
        self.total_thought_tokens += thought_tokens
        model_name = str(getattr(interaction, "model", None) or self.model)
        self.observed_models.add(model_name)
        return LLMResponse(
            content=content,
            model=model_name,
            tokens_in=tokens_in,
            tokens_out=tokens_out + thought_tokens,
        )

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        if self.reject_api_key_envs:
            present = [name for name in FORBIDDEN_API_KEY_ENVS if os.environ.get(name)]
            if present:
                raise RuntimeError(
                    "Refusing Vertex AI ADC request while API key env var(s) are set: "
                    + ", ".join(present)
                )
        if not self.project:
            raise RuntimeError("VERTEX_PROJECT or GOOGLE_CLOUD_PROJECT must be set for Vertex AI.")
        try:
            from google import genai
            from google.genai import types as genai_types
        except ImportError as exc:
            raise RuntimeError(
                "google-genai>=3.8 is required for GeminiVertexAdapter "
                "(install with `pip install -e '.[vertex]'`)."
            ) from exc

        self._client = genai.Client(
            enterprise=True,
            project=self.project,
            location=self.location,
            http_options=genai_types.HttpOptions(
                timeout=self.timeout_ms,
                retry_options=genai_types.HttpRetryOptions(attempts=1),
            ),
        )
        return self._client


def _extract_output_text(interaction: Any) -> str:
    output_text = getattr(interaction, "output_text", None)
    if isinstance(output_text, str) and output_text:
        return output_text
    parts: list[str] = []
    for step in getattr(interaction, "steps", None) or []:
        if getattr(step, "type", None) == "model_output":
            for item in getattr(step, "content", None) or []:
                text = getattr(item, "text", None)
                if getattr(item, "type", None) == "text" and isinstance(text, str):
                    parts.append(text)
    return "".join(parts)
