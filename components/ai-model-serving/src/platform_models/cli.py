import argparse
import os
import sqlite3

import uvicorn

from .api import create_app
from .common import canonical, read_json
from .service import Registry, initialize_token
from .serving_v2 import RegistryV2


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "command",
        choices=[
            "init",
            "register",
            "deploy",
            "rollback",
            "describe",
            "predict",
            "metrics",
            "serve",
            "register-v2",
            "deploy-v2",
            "describe-v2",
            "predict-v2",
        ],
    )
    p.add_argument("--file")
    p.add_argument("--name")
    p.add_argument("--version")
    p.add_argument("--canary")
    p.add_argument("--shadow")
    p.add_argument("--percent", type=int, default=0)
    p.add_argument("--expected-revision", type=int, default=0)
    p.add_argument("--port", type=int, default=8073)
    a = p.parse_args()
    try:
        root = os.environ.get("MODEL_ROOT", ".local/models")
        registry = Registry(root)
        registry_v2 = RegistryV2(registry)
        if a.command == "init":
            initialize_token(root)
            result = {"initialized": True}
        elif a.command == "register":
            result = registry.register(read_json(a.file))
        elif a.command == "deploy":
            result = registry.deploy(
                a.name,
                a.version,
                canary=a.canary,
                percent=a.percent,
                expected_revision=a.expected_revision,
            )
        elif a.command == "rollback":
            result = registry.rollback(a.name, a.expected_revision)
        elif a.command == "describe":
            result = registry.describe(a.name)
        elif a.command == "predict":
            result = registry.predict(a.name, read_json(a.file))
        elif a.command == "register-v2":
            result = registry_v2.register_v2(read_json(a.file))
        elif a.command == "deploy-v2":
            result = registry_v2.deploy_v2(a.name, stable=a.version, shadow=a.shadow)
        elif a.command == "describe-v2":
            result = registry_v2.describe_v2(a.name)
        elif a.command == "predict-v2":
            result = registry_v2.predict_v2(a.name, read_json(a.file))
        elif a.command == "metrics":
            result = registry.metrics()
        else:
            uvicorn.run(create_app(root), host="127.0.0.1", port=a.port, access_log=False)
            return
        print(canonical(result))
    except (ValueError, TypeError, KeyError, OSError, sqlite3.Error, RecursionError):
        p.exit(2, '{"error":"Invalid model operation or model service unavailable"}\n')
