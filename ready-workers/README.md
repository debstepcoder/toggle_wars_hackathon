# Ready Workers

A CSV import service tests one startup decision: consume a batch immediately, or briefly hold the same queue for local flag rules. The outcome is **complete, correct output committed by the original deadline**. Python SDK [issue #197](https://github.com/Flagsmith/flagsmith-python-client/issues/197) and [readiness PR #280](https://github.com/Flagsmith/flagsmith-python-client/pull/280) motivate the comparison.

## Demo

From this branch, enter `ready-workers/`. With Docker Compose v2 and Python 3.12:

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python -m unittest -v
sh start.sh
python demo.py --profile healthy
```

The CLI posts a four-row CSV to the local importer, then prints its assigned arm, result, committed output, latency and rule-read counters. Try `--file PATH` with a UTF-8 CSV starting with `id,usd`, up to eight unique IDs, and nonnegative dollar amounts with exactly two decimals. Each invocation starts an independent cold episode. The dashboard is at localhost:8075, under CSV imports → Simulation → Ready Workers. Local login is judge@example.invalid with the generated ADMIN_PASSWORD in .env.sim.

The HTTP entry point is `POST /imports/{uuid}?profile=healthy` on port 8094. Resend the same ID, profile and bytes to retrieve the original receipt. Changed input under an existing ID returns 409. Oversize queues and concurrent admission to the single busy slot return 429 before enrollment. Malformed CSV returns 400. Use one service process with threads, as shipped. This is a local evaluation service for synthetic work.

## Reproduce the experiment

Use a fresh stack for the fixed campaign, before issuing individual demo requests. It takes 36 episodes and does not stop on a favorable outcome. For Compose:

```sh
python demo.py --campaign
docker compose -p ready-workers --env-file .env.sim exec -T importer python - < report.py > ledger.json
docker compose -p ready-workers --env-file .env.sim exec -T -e APP_LEDGER="$(cat ledger.json)" flagsmith python manage.py shell < native.py
```

The verified direct-process alternative requires a checkout of [Flagsmith v2.295.2](https://github.com/Flagsmith/flagsmith/releases/tag/v2.295.2), an API virtualenv created with `uv sync --no-dev --frozen` inside its api directory, PostgreSQL binaries with pg_trgm available, and an app Python environment with requirements.txt installed. Run as a regular user with loopback ports 55445, 8045 and 8094 free:

```sh
FLAGSMITH_SOURCE=/absolute/path/to/flagsmith APP_PYTHON="$PWD/.venv/bin/python" sh verify-direct.sh
```

Set PG_BIN if PostgreSQL binaries are outside the directory reported by pg_config. The script creates a fresh temporary database, prints its evidence directory and stops the processes on exit. It uses the confirmed source commit 5369ece3ff3aefbd021d2496f82a7ce0e9cd04d6. The recorded run used PostgreSQL 16.2, Flagsmith API 2.68.0 and Python SDK 6.7.0. Docker startup was not tested in this workspace.

## What the worker does

Each batch gets a fresh UUID, a server-side SDK assignment on the 50/50 multivariate worker_admission flag and its own cold worker SDK. Both arms use the same import_format flag to convert dollar values to integer cents. A uses the SDK immediately after initialization. If local rules are absent, the SDK can evaluate the identity remotely. B waits for a parsed document for up to 300 ms, then continues along that same path. The test adapter checks the pinned SDK’s local evaluation state after its normal update. It wraps the SDK transport for predictable, bounded local failures. Assignment and event delivery go directly to the real backend. All worker threads stop and join before the slot is reused.

The deadline starts at HTTP ingress; assignment, queue time, dependency calls, worker cleanup and the committed output write all consume the same one-second budget. The app compares the entire ordered output with an independent integer oracle. A complete correct batch by deadline emits batch_correct under the original exposed UUID. Missing, erroneous, partial and late batches remain in the exposed denominator. Telemetry delivery happens after scoring. A durable event queue preserves original timestamps. Retrying the original request or using the Flask flush command retries delivery. Native occurrence is per identity even if an acknowledgement is lost. A replay after process interruption returns an interrupted outcome rather than granting a new deadline. Server downtime before durable enrollment cannot be reconstructed.

## Recorded outcome

| Controlled dependency profile | Immediate correct | Hold correct | Median completion/termination ms, A / B | Remote identity attempts, A / B |
|---|---:|---:|---:|---:|
| Healthy | 8/8 | 4/4 | 156 / 135 | 0 / 0 |
| Document unavailable, remote healthy | 8/8 | 4/4 | 233 / 553 | 32 / 16 |
| Both paths initially unavailable, then recover | 0/7 | 5/5 | 27 / 267 | 7 / 2 |

Counts are per arm and profile; totals reflect unequal random enrollment. In recovery, seven immediate-arm attempts were rejected locally before network transmission. Both hold-arm remote attempts reached the backend. In document-unavailable runs, every batch used four transmitted identity evaluations, and waiting added latency. The short recovery latency in A measures early termination with incomplete output.

The 36 HTTP replays produced the original receipts. Native results reconciled to 36 exposed identities and 29 success events, with exact matches on event identity and assigned variant. All seven unsuccessful batches were incomplete. Overall counts were 16/23 (A) and 13/13 (B). Native inference was null. This small scripted run demonstrates a profile-dependent trade-off; production reliability and overall benefit are inconclusive. The time profiles, queue limits and workloads were fixed in advance. No external dependency was subjected to degradation.

[Fixed protocol](PROTOCOL.md) · [Per-episode evidence](evidence/ledger.json) · [Native output](evidence/native.json) · [HTTP receipts](evidence/receipts.ndjson) · [Flagsmith Experimentation](https://docs.flagsmith.com/experimentation) · [Self-hosting](https://docs.flagsmith.com/experimentation/self-hosting) · [Toggle Wars resources](https://www.wemakedevs.org/hackathons/flagsmith/resources)
