"""Bounded original synthetic CPU workload; no production latency claim."""

import json
import time

from platform_deep_hedging import Config, evaluate, train

started = time.perf_counter()
model = train(Config(steps=12, hidden=8), epochs=40, batch_size=128)
result = evaluate(model, [4000000, 4000001], count=64)
seconds = time.perf_counter() - started
assert seconds < 30, "Declared neural train/evaluate workload exceeded 30 seconds"
assert model["training_transitions"] == 61440 and result["training_disabled"]
print(
    json.dumps(
        {
            "training_transitions": 61440,
            "evaluation_paths": 128,
            "seconds": seconds,
            "limit_seconds": 30,
        }
    )
)
