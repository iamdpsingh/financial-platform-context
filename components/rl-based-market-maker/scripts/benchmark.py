"""Bounded original synthetic workload; no institutional latency claim."""

import json
import time

from platform_market_maker.engine import Config, evaluate, train

start = time.perf_counter()
artifact = train(Config(), episodes=400)
result = evaluate(artifact, list(range(200000, 200020)))
seconds = time.perf_counter() - start
assert seconds < 30, "Declared 40k-step training/evaluation budget exceeded"
assert artifact["training_steps"] == 40000 and result["training_disabled"]
print(
    json.dumps(
        {"training_steps": 40000, "evaluation_seeds": 20, "seconds": seconds, "limit_seconds": 30}
    )
)
