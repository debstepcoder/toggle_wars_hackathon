**Track 01 feature branch:** [Ready Workers — both dashboards, silent video and verified experiment](ready-workers/README.md).

# Ship or Wait

Does uncertainty-aware wording change what reviewers do with an inconclusive A/B test? Review two result cards and choose **Ship variant**, **Keep control**, or **Wait**. Your decision writes an experiment event. It cannot roll out a production flag.

## Run locally

Requires Docker Compose v2, Python 3 and a POSIX shell. From a fresh clone:

```sh
sh start.sh Simulation
```

Open **http://localhost:8080**. Reload the first card to see the same assignment. Choose a decision, review the stronger result, then check the receipt. The signed cookie identifies this browser for 31 days. Clearing it creates another reviewer. Use a fresh simulation stack for automated reconciliation. A manual visit counts as an exposure.

Open **http://localhost:8000** for the Flagsmith dashboard. Sign in as `judge@example.invalid` using the locally generated ADMIN_PASSWORD in .env.Simulation. Select Review decisions → Simulation → Ship or Wait. Refresh results after buffered events arrive. Keep the generated environment files private. The app uses the environment SDK key only. PostgreSQL stores native events, and a private SQLite volume stores first choices.

For voluntary human reviews, first stop the simulation stack with `docker compose -p shipwait-simulation --env-file .env.Simulation stop`, then run `sh start.sh Human` and open port 8082. Each mode has its own project volumes, environment, flag and experiment. The simulation driver targets only port 8080.

## What changes

Flagsmith assigns enabled `review_copy` at 100% enrollment, 50% default A and 50% variant B. A leads with a winner. B describes whether the evidence supports rollout. Both see identical numbers and choices. The Python SDK resolves and exposes the running experiment with `get_experiment_flag` and sends `track_event` under the same pseudonym.

The first answer per reviewer and case wins, including when a form is replayed. The events are `{inconclusive,conclusive}_{ship,keep,wait}`. Primary **inconclusive_ship** is lower-is-better. Guardrail **conclusive_ship** should not decline. Both use occurrence per enrolled identity. Wait and Keep control are answered non-conversions. Unanswered reviews stay in native denominators. Read answer coverage and answered-only rates from SQLite separately. SDK events are buffered, so reconcile after draining and before interpreting a result. An abrupt process exit can lose buffered events.

## Where the numbers came from

The first case reconstructs the organizer’s Overlap demonstration (75/247 vs 89/255). The second is an explicitly synthetic strong variant-win case (90/300 vs 135/300). Both use the actual pinned Flagsmith statistics implementation. Their inputs and rounded outputs live in cases.json. They are stimuli for the outer experiment. Neither case measures whether the review wording works.

[Issue #9133](https://github.com/Flagsmith/flagsmith/issues/9133) describes historical winner-first behavior. The [documented rollout threshold](https://docs.flagsmith.com/experimentation/analyse-an-experiment) is 95%. The [organizer’s worked example](https://www.wemakedevs.org/blogs/how-to-run-a-real-ab-test-with-flagsmith-experimentation) reported 84% and an interval spanning zero. Its traffic was generated. A 14.9% relative improvement and a 4.5 percentage point absolute difference describe observed magnitude. The −14.1% to +44.0% relative-lift interval describes uncertainty.

## Reproduce checks

Run on a freshly provisioned Simulation stack before opening the review page:

```sh
curl -fsSLo /tmp/flagsmith-stats.py https://raw.githubusercontent.com/Flagsmith/flagsmith/9f128730e6d88591a51d381c1dc8c1a81449a288/api/experimentation/stats.py
python3 scripts/verify_cases.py /tmp/flagsmith-stats.py
python3 scripts/journeys.py > /tmp/expected.json
sleep 15
docker compose -p shipwait-simulation --env-file .env.Simulation exec -T -e EXPECTED_COUNTS="$(cat /tmp/expected.json)" flagsmith python manage.py shell < scripts/results.py
```

The driver uses fresh cookie jars and cycles decisions independently of wording. It checks both journeys, reloads, and duplicate submissions. Reconciliation compares native warehouse aggregates with expected distinct identities and first ship decisions in each arm. The [workflow runs](https://github.com/debstepcoder/toggle_wars_hackathon/actions/workflows/experiment.yml) show check status and logs. Only human traffic can answer the product question. No human effect estimate is available.

[Implementation and measurement plan](docs/plan.md) · [Flagsmith experimentation](https://docs.flagsmith.com/experimentation) · [Setup](https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent) · [Metrics](https://docs.flagsmith.com/experimentation/create-metrics) · [Self-hosted PostgreSQL](https://docs.flagsmith.com/experimentation/self-hosting) · [Platform](https://www.flagsmith.com/feature/experimentation-platform?utm_source=WeMakeDevs&utm_campaign=Experimentation&utm_term=Experimentation&ref=wemakedevs.org) · [Toggle Wars resources](https://www.wemakedevs.org/hackathons/flagsmith/resources)

## Verified local run · November 28, 2026

The HTTP journeys completed against a self-hosted Flagsmith API at source revision `9f128730` and PostgreSQL 16.2. The app retained 48 first decisions across 24 scripted reviewers, despite submitting each form twice. Native enrollment was 12 per arm. Inconclusive ship decisions were 3/12 for A and 5/12 for B. Conclusive ship decisions were 4/12 in each arm. Native inference was null for both metrics. These scripted choices test event delivery and assignment only. The [aggregate evidence](docs/evidence/simulation.json) contains the native output, app ledger and HTTP tallies.

To inspect answer coverage and answered-only rates locally, run `docker compose -p shipwait-simulation --env-file .env.Simulation exec -T review python - < scripts/ledger.py`. The local verification used direct processes because Docker was unavailable. The [public CI attempt](https://github.com/debstepcoder/toggle_wars_hackathon/actions/runs/46139548730) was blocked before execution by a GitHub account billing lock. Docker startup has not been independently exercised here.
