# Ready Workers

A CSV import service tests one startup decision: consume a batch immediately, or briefly hold the same queue for local flag rules. The outcome is **complete, correct output committed by the original deadline**. Python SDK [issue #197](https://github.com/Flagsmith/flagsmith-python-client/issues/197) and [readiness PR #280](https://github.com/Flagsmith/flagsmith-python-client/pull/280) motivate the comparison.

## Watch the two real dashboards

The recorded 2:30 silent MP4 and screenshots of both dashboards are available in the project workspace. [Judge checklist and separate video script](JUDGE-DEMO.md)

After startup, open **http://127.0.0.1:8094/** in a browser on the host. The importer accepts a file or the sample, displays the assigned arm and verified output, and queries the application ledger for current aggregates. **Flagsmith results** opens the upstream v2.295.2 frontend on port 8075 at this experiment’s generated path. The uploaded sample and assignment were verified through Chromium. Both services bind only to loopback. An isolated cloud browser has a different localhost.

### Fixed 180-episode follow-up

| Scenario | Immediate correct | Hold correct | Median batch latency, immediate / hold |
|---|---:|---:|---:|
| Initial 200 ms outage, then recovery (primary scenario) | 0/29 | 31/31 | 24 / 259 ms |
| Healthy control | 33/33 | 27/27 | 126 / 131 ms |
| Document unavailable, remote healthy control | 31/31 | 29/29 | 242 / 540 ms |

The native results page showed **180 enrolled**, control **64/93 (68.8%)** and hold **87/87 (100%)**. It displayed **+45.3% relative lift**, a **95% credible interval of +25.3% to +65.3%**, and **>99%** chance to be best. The absolute difference was 31.2 percentage points. The native interval describes the pooled three-scenario workload. It does not estimate an effect for production traffic. The recovery scenario alone had zero control successes; all success differences arose there. In the document-unavailable control, both arms made four transmitted identity calls per batch, and holding added about 298 ms to median latency.

The follow-up used a fresh database, one predeclared 60-cycle run, and identical workloads. The first input came through the browser file uploader. Every output and replay was checked. All 180 identities and 151 success events matched the native results. Flagsmith's stated inference floor is 50 identities per arm and five conversions per arm for an occurrence metric. Earlier 36-run evidence is retained below. A separate walkthrough import after the fixed run appears in the live dashboard recording. The recorded native snapshot is the 180-episode refresh. [Protocol](CAMPAIGN.md) · [Ledger and native payload](evidence/180/) · [Upstream inference requirements](https://docs.flagsmith.com/experimentation/statistics)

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

## Earlier 36-episode outcome

| Controlled dependency profile | Immediate correct | Hold correct | Median completion/termination ms, A / B | Remote identity attempts, A / B |
|---|---:|---:|---:|---:|
| Healthy | 8/8 | 4/4 | 156 / 135 | 0 / 0 |
| Document unavailable, remote healthy | 8/8 | 4/4 | 233 / 553 | 32 / 16 |
| Both paths initially unavailable, then recover | 0/7 | 5/5 | 27 / 267 | 7 / 2 |

Counts are per arm and profile; totals reflect unequal random enrollment. In recovery, seven immediate-arm attempts were rejected locally before network transmission. Both hold-arm remote attempts reached the backend. In document-unavailable runs, every batch used four transmitted identity evaluations, and waiting added latency. The short recovery latency in A measures early termination with incomplete output.

The 36 HTTP replays produced the original receipts. Native results reconciled to 36 exposed identities and 29 success events, with exact matches on event identity and assigned variant. All seven unsuccessful batches were incomplete. Overall counts were 16/23 (A) and 13/13 (B). Native inference was null. This small scripted run demonstrates a profile-dependent trade-off; production reliability and overall benefit are inconclusive. The time profiles, queue limits and workloads were fixed in advance. No external dependency was subjected to degradation.

[Fixed protocol](PROTOCOL.md) · [Per-episode evidence](evidence/ledger.json) · [Native output](evidence/native.json) · [HTTP receipts](evidence/receipts.ndjson) · [Flagsmith Experimentation](https://docs.flagsmith.com/experimentation) · [Self-hosting](https://docs.flagsmith.com/experimentation/self-hosting) · [Toggle Wars resources](https://www.wemakedevs.org/hackathons/flagsmith/resources)


## Source-based interactive startup

For a persistent local dashboard, install the direct-run prerequisites above, plus Node and npm for the upstream frontend build. Use the Python runtime containing the app requirements. To reproduce the browser campaign, install Playwright and its Chromium runtime there too. An existing Chromium can be selected with CHROME_PATH. Ports 55445, 8075 and 8094 must be free.

```sh
FLAGSMITH_SOURCE=/absolute/path/to/flagsmith APP_PYTHON="$PWD/.venv/bin/python" sh serve-ui.sh
```

The launcher builds the official frontend with npm ci and bundledjango, collects its assets, provisions a separate local environment for the frontend’s own flags, starts both dashboards and prints their addresses. It keeps state in .lab unless LAB_DIR points elsewhere. Pass --campaign on a fresh lab to run the 180-episode verification through the uploader and HTTP ingress. Leave the launcher running while using your browser. Ctrl-C stops the processes. Keep private.env and keys local.
