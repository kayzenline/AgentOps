import asyncio
from types import SimpleNamespace

import pytest
from app.llm.adapters.gemini_vertex import GeminiVertexAdapter
from app.llm.port import LLMMessage, LLMRequest


def test_gemini_vertex_stateless_turns_and_thought_accounting() -> None:
    calls: list[dict] = []

    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(
            output_text='{"verdict":"UNKNOWN","severity":null,"hypotheses":[]}',
            model="gemini-3.5-flash-lite",
            usage=SimpleNamespace(
                total_input_tokens=120,
                total_output_tokens=15,
                total_thought_tokens=40,
            ),
        )

    client = SimpleNamespace(interactions=SimpleNamespace(create=create))
    adapter = GeminiVertexAdapter(
        model="gemini-3.5-flash-lite",
        project="demo-project",
        thinking_level="medium",
        client=client,
    )
    response = asyncio.run(
        adapter.generate(
            LLMRequest(
                messages=[
                    LLMMessage(role="system", content="System rules."),
                    LLMMessage(role="user", content="Step 1 input."),
                    LLMMessage(role="assistant", content='{"action":"call_tool"}'),
                    LLMMessage(role="user", content='{"result":"ok"}'),
                ],
                temperature=0.0,
                response_schema={"type": "object"},
            )
        )
    )

    assert len(calls) == 1
    req = calls[0]
    assert req["model"] == "gemini-3.5-flash-lite"
    assert req["system_instruction"] == "System rules."
    assert req["store"] is False
    assert req["automatic_continuation"] is False
    assert req["generation_config"]["thinking_level"] == "medium"
    assert req["response_format"] == {"type": "text", "mime_type": "application/json"}
    assert [step["type"] for step in req["input"]] == ["user_input", "model_output", "user_input"]
    assert response.tokens_in == 120
    assert response.tokens_out == 55
    assert adapter.total_thought_tokens == 40
    assert adapter.observed_models == {"gemini-3.5-flash-lite"}


def test_gemini_vertex_passes_explicit_schema_when_properties_present() -> None:
    calls: list[dict] = []

    def create(**kwargs):
        calls.append(kwargs)
        return SimpleNamespace(output_text='{"verdict":"UNKNOWN"}', usage=None)

    client = SimpleNamespace(interactions=SimpleNamespace(create=create))
    schema = {"type": "object", "properties": {"verdict": {"type": "string"}}}
    adapter = GeminiVertexAdapter(model="gemini-3.5-flash", project="demo-project", client=client)
    asyncio.run(
        adapter.generate(
            LLMRequest(messages=[LLMMessage(role="user", content="hi")], response_schema=schema)
        )
    )
    assert calls[0]["response_format"] == {
        "type": "text",
        "mime_type": "application/json",
        "schema": schema,
    }


def test_gemini_vertex_rejects_deprecated_model_and_invalid_thinking() -> None:
    with pytest.raises(ValueError, match="deprecated"):
        GeminiVertexAdapter(model="gemini-2.5-flash", project="demo-project")
    with pytest.raises(ValueError, match="GEMINI_THINKING_LEVEL"):
        GeminiVertexAdapter(model="gemini-3.5-flash", project="demo-project", thinking_level="max")


def test_gemini_vertex_refuses_api_key_envs_when_adc_enforced(monkeypatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "should-not-be-used")
    adapter = GeminiVertexAdapter(model="gemini-3.5-flash-lite", project="demo-project")
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        adapter._get_client()
