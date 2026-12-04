"""Produce a reproducible trained candidate and a separate evaluation request."""

import json
from pathlib import Path

from platform_market_maker.engine import Config, train

root = Path(".local")
root.mkdir(exist_ok=True)
artifact = train(Config(), episodes=400)
(root / "artifact.json").write_text(json.dumps(artifact, indent=2) + "\n")
(root / "evaluation-request.json").write_text(
    json.dumps(
        {
            "action": "evaluate",
            "artifact": artifact,
            "evaluation_seeds": list(range(500000, 500020)),
        },
        indent=2,
    )
    + "\n"
)
print(
    "Trained .local/artifact.json; evaluate .local/evaluation-request.json with the installed CLI"
)
