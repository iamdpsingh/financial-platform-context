"""Async concurrent DAG runner with AST-safe conditional branching and pluggable reasoning steps."""

import ast
import asyncio
import operator
import os
import re
from typing import Any, Literal
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ConfigDict, Field, model_validator

from .common import ComponentError

SAFE_OPS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


def evaluate_condition(expr: str, outputs: dict[str, Any]) -> bool:
    """Safely evaluate simple dotted-path comparison expressions (no eval/exec)."""
    tree = ast.parse(expr.strip(), mode="eval")
    node = tree.body
    if not isinstance(node, ast.Compare) or len(node.ops) != 1 or len(node.comparators) != 1:
        raise ComponentError("Condition must be a single binary comparison")
    op_type = type(node.ops[0])
    if op_type not in SAFE_OPS:
        raise ComponentError("Unsupported comparison operator")

    def resolve(n):
        if isinstance(n, ast.Constant):
            return n.value
        parts = []
        cur = n
        while isinstance(cur, ast.Attribute):
            parts.append(cur.attr)
            cur = cur.value
        if isinstance(cur, ast.Name):
            parts.append(cur.id)
        else:
            raise ComponentError("Unsupported expression operand")
        parts.reverse()
        val: Any = outputs
        for key in parts:
            if not isinstance(val, dict) or key not in val:
                raise ComponentError(f"Missing condition field '{key}'")
            val = val[key]
        return val

    return bool(SAFE_OPS[op_type](resolve(node.left), resolve(node.comparators[0])))


class ReasoningAgentConfig(BaseModel):
    """Strict configuration for an LLM-compatible JSON reasoning step or deterministic mock."""

    model_config = ConfigDict(extra="forbid")
    provider: Literal["mock", "openai_compatible"] = "mock"
    endpoint: str = Field(default="https://api.openai.com/v1/chat/completions", max_length=1024)
    model: str = Field(default="gpt-4o-mini", min_length=1, max_length=128)
    secret_env: str | None = Field(default=None, max_length=64)
    timeout_seconds: float = Field(default=10.0, gt=0.0, le=60.0)
    mock_response: dict[str, Any] | None = None

    @model_validator(mode="after")
    def check_url(self):
        if self.provider == "openai_compatible":
            p = urlsplit(self.endpoint)
            if p.scheme not in {"https", "http"} or not p.hostname:
                raise ComponentError("Valid HTTP(S) endpoint required")
            if p.scheme == "http" and p.hostname not in {"127.0.0.1", "::1", "localhost"}:
                raise ComponentError("Plain HTTP LLM endpoint restricted to loopback")
            if p.username or p.password:
                raise ComponentError("Embedded credentials forbidden")
        return self


async def invoke_reasoning_step(
    config: ReasoningAgentConfig,
    prompt: str,
    *,
    transport=None,
) -> dict[str, Any]:
    """Execute a bounded JSON reasoning step via mock or async OpenAI-compatible HTTP endpoint."""
    if config.provider == "mock":
        return dict(config.mock_response or {"decision": "proceed", "prompt_len": len(prompt)})
    headers = {"Content-Type": "application/json"}
    if config.secret_env:
        tok = os.environ.get(config.secret_env, "")
        if not tok:
            raise ComponentError(f"Missing reasoning secret env '{config.secret_env}'")
        headers["Authorization"] = f"Bearer {tok}"
    kwargs: dict[str, Any] = {
        "follow_redirects": False,
        "trust_env": False,
        "timeout": config.timeout_seconds,
    }
    if transport is not None:
        kwargs["transport"] = transport
    async with httpx.AsyncClient(**kwargs) as client:
        resp = await client.post(
            config.endpoint,
            headers=headers,
            json={
                "model": config.model,
                "messages": [{"role": "user", "content": prompt}],
                "response_format": {"type": "json_object"},
            },
        )
        if resp.status_code >= 400:
            raise ComponentError(f"Reasoning endpoint HTTP {resp.status_code}")
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        return {"raw": content, "usage": data.get("usage", {})}


class AsyncNodeSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str = Field(pattern=r"^[a-z][a-z0-9_.-]{0,63}$")
    depends_on: list[str] = Field(default_factory=list)
    condition: str | None = None
    cost: int = Field(default=1, ge=0, le=1000)
    max_retries: int = Field(default=1, ge=0, le=4)


async def run_async_dag(
    nodes: list[dict],
    handlers: dict[str, Any],
    *,
    budget: int = 50,
    max_concurrency: int = 4,
) -> dict[str, Any]:
    """Run an async DAG respecting dependencies, conditional guards, retries, concurrency, and cost budget."""
    specs = [AsyncNodeSpec.model_validate(n) for n in nodes]
    by_id = {s.id: s for s in specs}
    if len(by_id) != len(specs):
        raise ComponentError("Duplicate DAG node IDs")
    for s in specs:
        for dep in s.depends_on:
            if dep not in by_id:
                raise ComponentError(f"Unknown dependency '{dep}'")
        if s.id not in handlers:
            raise ComponentError(f"Missing async handler for node '{s.id}'")

    # Kahn cycle check
    indeg = {s.id: len(s.depends_on) for s in specs}
    children = {s.id: [] for s in specs}
    for s in specs:
        for d in s.depends_on:
            children[d].append(s.id)
    q = [nid for nid, deg in indeg.items() if deg == 0]
    visited = 0
    while q:
        cur = q.pop()
        visited += 1
        for nxt in children[cur]:
            indeg[nxt] -= 1
            if indeg[nxt] == 0:
                q.append(nxt)
    if visited != len(specs):
        raise ComponentError("Cycle detected in async DAG")

    sem = asyncio.Semaphore(max(1, max_concurrency))
    lock = asyncio.Lock()
    outputs: dict[str, Any] = {}
    states: dict[str, str] = {}
    spent = 0

    async def execute_node(spec: AsyncNodeSpec):
        nonlocal spent
        # Wait on all parent tasks
        parent_tasks = [tasks[dep] for dep in spec.depends_on]
        if parent_tasks:
            await asyncio.gather(*parent_tasks)

        if any(states.get(dep) in {"failed", "skipped"} for dep in spec.depends_on):
            states[spec.id] = "skipped"
            return

        if spec.condition and not evaluate_condition(spec.condition, outputs):
            states[spec.id] = "skipped"
            return

        async with lock:
            if spent + spec.cost > budget:
                states[spec.id] = "failed"
                raise ComponentError("Async DAG budget exceeded")
            spent += spec.cost

        async with sem:
            last_exc = None
            for attempt in range(spec.max_retries + 1):
                try:
                    res = handlers[spec.id](outputs)
                    if asyncio.iscoroutine(res):
                        res = await res
                    outputs[spec.id] = res
                    states[spec.id] = "succeeded"
                    return
                except Exception as exc:  # noqa: BLE001 — bounded retry policy per node
                    last_exc = exc
                    if attempt < spec.max_retries:
                        await asyncio.sleep(0.01 * (2**attempt))
            states[spec.id] = "failed"
            raise ComponentError(
                f"Node '{spec.id}' failed: {re.sub(r'token=[^ ]+', '***', str(last_exc))}"
            )

    tasks: dict[str, asyncio.Task] = {}
    for s in specs:
        tasks[s.id] = asyncio.create_task(execute_node(s))
    await asyncio.gather(*tasks.values(), return_exceptions=True)

    overall = (
        "succeeded" if all(st in {"succeeded", "skipped"} for st in states.values()) else "failed"
    )
    return {
        "status": overall,
        "spent": spent,
        "budget": budget,
        "states": states,
        "outputs": outputs,
    }
