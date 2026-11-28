# Metric Preview

Does a worked denominator preview help people choose the formula their business question requires? Use this editor to save two metrics from the same small order ledger. Flagsmith assigns the editor once and measures what participants actually save.

## Run and review

Requires Docker Compose v2, a POSIX shell and Python 3. From the branch root:

```sh
cd metric-preview
sh start.sh Simulation
```

Open **http://localhost:8090** to start a review. Inspect the shoppers’ completed orders, choose a formula and save. Configure revenue per exposed shopper on the second screen. Refreshing preserves progress. Completion acknowledges both saves without scoring either choice. A fresh browser profile creates another anonymous participant. Assignment is random and sticky.

The dashboard is at **http://localhost:8079**. Sign in as `judge@example.invalid` using ADMIN_PASSWORD from the locally generated .env.Simulation file. Open Metric editor → Simulation → Metric Preview and refresh the experiment results. The Simulation environment is for demonstrations and automated checks. To run a separate human study, stop that compose project, then use `sh start.sh Human` and port 8092. Each stack has separate PostgreSQL and ledger volumes, credentials and a single measured experiment.

## Why the denominator matters

The discovery spike sent synthetic purchase events through a real Flagsmith installation. Control recorded $1,200 from 30 orders across 30 exposed shoppers. The comparison arm recorded $540 from nine orders across 34 exposed shoppers. Completed orders averaged **$40 versus $60**. The corresponding identity-weighted Mean values were **$40 versus $15.88**. A second comparison with repeat orders and full purchase coverage produced an order average of $70 and an identity-weighted mean of $50. [Recorded discovery data](evidence/discovery.json)

Flagsmith intentionally aggregates per identity. Its metric form and documentation give average order value as a Mean example. When buyers place different numbers of orders or some people never buy, a merchant asking about the average completed order needs total purchase revenue divided by order count. [Metric form at the tested revision](https://github.com/Flagsmith/flagsmith/blob/9f128730e6d88591a51d381c1dc8c1a81449a288/frontend/web/components/experiments/CreateMetricForm/utils.ts#L54-L56) · [Official metric definitions](https://docs.flagsmith.com/experimentation/create-metrics) · [Aggregation design](https://github.com/Flagsmith/flagsmith/pull/7781)

The editor uses five exposed shoppers. One placed three orders ($30, $60, $90), one placed a $120 order, and three placed none. Order-weighted average is $300/4 = **$75**. Native-style Mean averages the five personal means ($60, $120, $0, $0, $0) = **$36**. Revenue per exposed shopper is $300/5 = **$60**. These worked values describe the training example only.

## Experiment and counting rules

The server resolves `metric_preview` through the first-party Python SDK. Enrollment is 100% at editor entry, with a 50/50 split between default A and variant B. The server records the enrolled variant’s exposure through the local Flagsmith events endpoint and requires acknowledgement before serving a new participant’s editor. Both arms receive identical tasks, sample, labels, option order and save behavior. B additionally shows each calculation beside its formula.

The signed browser cookie contains a random participant ID, with no sign-in. First save per participant and task is immutable. SQLite enforces uniqueness and task order under a write transaction. The server independently scores the selected formula. The same transaction stores the event in a durable queue. Subsequent requests retry pending events with their original timestamps. To drain it manually use `docker compose -p metric-preview-simulation --env-file .env.Simulation exec review flask --app app:create_app retry-events`. An ambiguous delivery acknowledgement can cause a retransmission. Both native metrics use distinct-identity occurrence.

| Outcome | Native event | Desired direction |
|---|---|---|
| Correct first save for completed order value | aov_correct | Higher |
| Correct first save for revenue per exposed shopper | revenue_correct | Should not decrease |

Wrong first saves emit aov_wrong or revenue_wrong. Missing saves, including participants who never reach task two, stay in the exposed denominator for both metrics. Each arm’s ledger separately reports correct, wrong and missing. A replay cannot turn a wrong first save into a success. Report exposure counts and coverage next to differences in rates. Scripted traffic validates attribution. Only an independently collected human study can estimate an effect on metric selection.

## Verify

Use a fresh Simulation stack before opening its editor. The standalone HTTP check requires the Python dependencies in requirements.txt. Browser checks additionally require Playwright and its Chromium runtime. They are optional development dependencies.

```sh
python3 -m unittest -v
python3 scripts/journeys.py
# Optional: python3 -m playwright install chromium
# python3 scripts/browser_check.py
docker compose -p metric-preview-simulation --env-file .env.Simulation exec -T review python - < scripts/ledger.py > /tmp/metric-ledger.json
docker compose -p metric-preview-simulation --env-file .env.Simulation exec -T -e EXPECTED_COUNTS="$(cat /tmp/metric-ledger.json)" flagsmith python manage.py shell < scripts/native.py
```

The final command compares native cohort sizes and both correct-save numerators with the application ledger and checks distinct received wrong-save events. To inspect the recorded local run, see [verification evidence](evidence/verification.json).

[Implementation plan](PLAN.md) · [Flagsmith experimentation](https://docs.flagsmith.com/experimentation) · [Self-hosting with PostgreSQL](https://docs.flagsmith.com/experimentation/self-hosting) · [Toggle Wars resources](https://www.wemakedevs.org/hackathons/flagsmith/resources)

Verified locally on November 28, 2026 using Flagsmith API 2.68.0 at revision 9f128730e6d88591a51d381c1dc8c1a81449a288, PostgreSQL 16.2 and Python SDK 6.7.0. Chromium 158.0.8127.0 completed both tasks in both arms and checked for horizontal overflow at 390 and 1280 pixels. Native inference was null for both metrics. The verified runtime used direct processes; Docker Compose startup was not exercised in this workspace. Compose uses the upstream latest image, so its version may differ.
