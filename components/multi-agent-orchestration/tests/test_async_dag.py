"""Tests for async concurrent DAG execution, AST conditional guards, and reasoning adapter."""

import asyncio

import httpx
import pytest

from platform_agents.async_dag import (
    ReasoningAgentConfig,
    evaluate_condition,
    invoke_reasoning_step,
    run_async_dag,
)
from platform_agents.common import ComponentError


def test_async_dag_parallel_branches_and_conditions():
    async def run():
        order = []

        async def fetch_news(outputs):
            await asyncio.sleep(0.01)
            order.append("news")
            return {"score": 0.8}

        async def fetch_prices(outputs):
            await asyncio.sleep(0.01)
            order.append("prices")
            return {"volatility": 0.2}

        def bull_step(outputs):
            return {"signal": "long", "score": outputs["news"]["score"]}

        def bear_step(outputs):
            return {"signal": "short"}

        return await run_async_dag(
            nodes=[
                {"id": "news", "cost": 2},
                {"id": "prices", "cost": 2},
                {
                    "id": "bull",
                    "depends_on": ["news", "prices"],
                    "condition": "news.score > 0.5",
                    "cost": 3,
                },
                {
                    "id": "bear",
                    "depends_on": ["news"],
                    "condition": "news.score < 0.0",
                    "cost": 3,
                },
            ],
            handlers={
                "news": fetch_news,
                "prices": fetch_prices,
                "bull": bull_step,
                "bear": bear_step,
            },
            budget=20,
            max_concurrency=2,
        )

    res = asyncio.run(run())
    assert res["status"] == "succeeded"
    assert res["states"]["bull"] == "succeeded"
    assert res["states"]["bear"] == "skipped"
    assert res["outputs"]["bull"]["signal"] == "long"
    assert res["spent"] == 7  # skipped bear node did not spend budget


def test_reasoning_adapter_mock_and_http_and_guards(monkeypatch):
    monkeypatch.setenv("LLM_KEY", "sk-test-123")

    async def run():
        mock_cfg = ReasoningAgentConfig(provider="mock", mock_response={"action": "hold"})
        m_res = await invoke_reasoning_step(mock_cfg, "Assess risk")
        assert m_res["action"] == "hold"

        def handler(request: httpx.Request) -> httpx.Response:
            assert request.headers["authorization"] == "Bearer sk-test-123"
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": '{"action":"buy"}'}}],
                    "usage": {"total_tokens": 25},
                },
            )

        http_cfg = ReasoningAgentConfig(
            provider="openai_compatible",
            endpoint="https://api.openai.com/v1/chat/completions",
            secret_env="LLM_KEY",
        )
        return await invoke_reasoning_step(
            http_cfg, "Analyze AAPL", transport=httpx.MockTransport(handler)
        )

    res = asyncio.run(run())
    assert '"action":"buy"' in res["raw"]

    assert evaluate_condition("a.x >= 2", {"a": {"x": 3}}) is True
    with pytest.raises(ComponentError):
        evaluate_condition("a.x + 1", {"a": {"x": 1}})
    with pytest.raises(ComponentError):
        asyncio.run(
            run_async_dag(
                nodes=[{"id": "a", "depends_on": ["b"]}, {"id": "b", "depends_on": ["a"]}],
                handlers={"a": lambda o: {}, "b": lambda o: {}},
            )
        )
    with pytest.raises(ValueError):
        ReasoningAgentConfig(provider="openai_compatible", endpoint="http://public.example/v1")
