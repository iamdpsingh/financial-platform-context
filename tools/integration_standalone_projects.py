# ruff: noqa: S101 — integration test across standalone Projects 82 -> 83 -> 81
"""Actual cross-project integration verification across standalone Projects 82, 83, and 81."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path


def _run_py(venv_python: Path, code: str, env_vars: dict[str, str] | None = None) -> dict:
    proc = subprocess.run(  # noqa: S603 — fixed workspace venv binary executing repo integration code
        [str(venv_python), "-c", code],
        capture_output=True,
        text=True,
        timeout=60,
        env=env_vars,
    )
    assert proc.returncode == 0, proc.stderr + proc.stdout
    return json.loads(proc.stdout.strip().splitlines()[-1])


def main() -> None:
    workspace = Path(__file__).resolve().parents[2]
    # Current layout puts the standalone projects alongside Fintech - Components.
    # Retain compatibility with the earlier in-workspace checkout arrangement.
    if not (workspace / "self-improving-ai-trading-agent").is_dir():
        workspace = workspace.parent
    py82 = workspace / "advanced-rag-system/.venv/bin/python"
    py83 = workspace / "autonomous-research-ai-system/.venv/bin/python"
    cli81 = workspace / "self-improving-ai-trading-agent/.venv/bin/trading-agent"
    for p in (py82, py83, cli81):
        assert p.exists(), f"Missing installed standalone environment: {p}"

    with tempfile.TemporaryDirectory(prefix="standalone-82-83-81-") as tmp:
        root = Path(tmp)
        rag_root = root / "rag82"
        res_root = root / "res83"
        res_ws = root / "corpus83"
        res_ws.mkdir(parents=True)
        agent_root = root / "agent81"

        # 1. Project 82 (Advanced RAG): ingest provenance doc and query with ACL enforcement
        out82 = _run_py(
            py82,
            (
                "import json; from fastapi.testclient import TestClient; "
                "from advanced_rag_system.api import create_app; "
                "from advanced_rag_system.security import AuthStore; "
                f"root = {str(rag_root)!r}; "
                "tokens = AuthStore(root).initialize(); "
                "c = TestClient(create_app(root)); "
                "admin_h = {'Authorization': 'Bearer ' + tokens['admin']}; "
                "c.post('/v1/documents', headers=admin_h, json={"
                "'doc_id': 'quant-momentum-note', 'collection': 'quant', "
                "'format': 'markdown', 'source_uri': 'https://example.org/notes/momentum', "
                "'published_at': '2026-12-05T00:00:00Z', "
                "'content': 'Cross-sectional drift shows positive excess return of 0.018 per "
                "period over random walk baselines when volatility-scaled.'"
                "}).raise_for_status(); "
                "q = c.post('/v1/query', headers=admin_h, "
                "json={'question': 'momentum excess return drift', 'collection': 'quant', 'top_k': 2}); "
                "q.raise_for_status(); print(json.dumps(q.json()))"
            ),
        )
        assert not out82["abstained"] and out82["citations"], out82
        cite = out82["citations"][0]

        # 2. Project 83 (Autonomous Research): consume Project 82 citation + dataset, verify, export
        out83 = _run_py(
            py83,
            (
                "import json; "
                "from autonomous_research_ai_system import "
                "ResearchBudget, ResearchDatabase, ResearchOrchestrator, "
                "export_hypotheses_for_trading_agent; "
                f"db = ResearchDatabase({str(res_root)!r}); "
                f"orch = ResearchOrchestrator(db, workspace_root={str(res_ws)!r}); "
                f"cite = json.loads({json.dumps(cite)!r}); "
                "job = orch.submit_job("
                "question='Does cross-sectional drift momentum yield positive alpha vs baseline?', "
                "domain='quant_finance', "
                "inline_sources=[{"
                "'title': 'RAG82:' + cite['doc_id'], 'origin': cite['source_uri'], "
                "'content': cite['quote'], 'stance': 'supporting', "
                "'dataset': {'treatment': [0.018 + 0.001*(i%4) for i in range(25)], "
                "'control': [0.002 + 0.001*(i%3) for i in range(25)]}"
                "}], budget=ResearchBudget(require_review=True), actor='integration_83'); "
                "paused = orch.run_job(job.job_id, actor='integration_83'); "
                "assert paused['status'] == 'awaiting_review'; "
                "orch.approve_checkpoint(job.job_id, actor='reviewer_83'); "
                "rep = orch.run_job(job.job_id, actor='integration_83'); "
                "assert rep['verification']['passed'] is True; "
                "exports = export_hypotheses_for_trading_agent(db, job.job_id); "
                "print(json.dumps({'job_id': job.job_id, 'exports': exports}))"
            ),
        )
        exp = out83["exports"][0]
        assert exp["verified_by_audit"] and exp["verdict"] == "supported", out83

        # 3. Project 81 (Self-Improving AI Trading Agent): CLI init -> generate data -> run loop
        for cmd in ([str(cli81), "init", "--root", str(agent_root)],):
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=30)  # noqa: S603
            assert p.returncode == 0, p.stderr + p.stdout

        data_path = root / "data81.json"
        p_gen = subprocess.run(  # noqa: S603
            [
                str(cli81),
                "generate-data",
                "--root",
                str(agent_root),
                "--regime",
                "predictable_momentum",
                "--count",
                "240",
                "--seed",
                "7",
                "--out",
                str(data_path),
            ],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert p_gen.returncode == 0, p_gen.stderr + p_gen.stdout

        dataset_obj = json.loads(data_path.read_text(encoding="utf-8"))
        req_path = root / "loop81.json"
        req_path.write_text(
            json.dumps(
                {
                    "dataset": dataset_obj,
                    "config": {
                        "experiment_id": f"exp_{exp['job_id']}_{exp['hypothesis_id']}",
                        "actor": "integration_83_to_81",
                        "min_sharpe_improvement": 0.0,
                        "min_dsr": 0.0,
                        "seed": 7,
                    },
                }
            ),
            encoding="utf-8",
        )
        p_loop = subprocess.run(  # noqa: S603
            [str(cli81), "run-loop", "--root", str(agent_root), "--file", str(req_path)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert p_loop.returncode == 0, p_loop.stderr + p_loop.stdout
        loop_out = json.loads(p_loop.stdout)
        p_aud = subprocess.run(  # noqa: S603
            [str(cli81), "audit", "--root", str(agent_root)],
            capture_output=True,
            text=True,
            timeout=30,
        )
        assert p_aud.returncode == 0 and json.loads(p_aud.stdout)["valid"] is True

    print(
        "PASS: Real standalone cross-project 82->83->81 workflow verified "
        f"(hypothesis={exp['hypothesis_id']}, winner={loop_out.get('selected_model')}, "
        f"promoted={loop_out.get('promoted')})"
    )


if __name__ == "__main__":
    main()
