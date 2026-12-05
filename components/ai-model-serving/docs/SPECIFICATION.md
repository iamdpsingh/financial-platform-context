# AI Model Serving: local v0.1 contract

Manifests support linear regression and binary logistic models with named, bounded numeric features, explicit preprocessing, finite weights, provenance and a training-data digest. Content-addressed JSON artifacts are immutable and checksum-verified on every load. Arbitrary model code and pickle artifacts are not accepted.

Routes have monotonically increasing revisions. Deployment requires the expected revision; compatible canaries use a deterministic hash of request_id. Rollback appends a route revision. A prediction request contains request_id, rows, optional version and timeout_ms. An existing request ID with identical rows/version returns its original saved response across route changes; different content conflicts. Successful receipts and metrics commit atomically. Raw feature requests are not persisted, but saved outputs can still be sensitive.

MODEL_ROOT selects private local state. CLI init creates a 0600 bearer-token file without printing the token. register --file stores a manifest; deploy --name signal --version v1 --expected-revision 0 selects it. serve binds 127.0.0.1:8073. Authenticated POST /v1/predict/{name}, GET /v1/models/{name} and GET /metrics expose inference/read-only state. /health is public and checks process/database availability. Administration remains local CLI only. HTTP bodies are bounded and errors redacted. Static bearer auth is not integration with component 75.

Deadlines are cooperative checks around rows and commit, with bounded SQLite lock waits; they are not hard real-time preemption. Only the documented CPU model families are supported. The training example really fits synthetic data; it demonstrates reproducibility, not predictive financial quality. No GPU, arbitrary model format, production deployment or automated quality approval is provided.

## Design reference

[Primary reference](https://scikit-learn.org/stable/model_persistence.html). This implementation uses only the subset described above; it does not claim full protocol or production-platform compliance.


## v0.2 tree validation correction — 2026-12-05

Tree ensembles require equal nonempty arrays, finite values, integer in-range child/feature indices, complete leaf pairs, a single reachable root and no cycles/shared children/unreachable nodes. Each tree is bounded to 4,096 nodes, within the existing artifact-size limit. Validation runs on registration and reload; traversal also has a node-count bound so malformed graphs cannot loop indefinitely. Invalid legacy v0.2 tree artifacts must be replaced with a new valid version.
