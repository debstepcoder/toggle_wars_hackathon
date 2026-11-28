"""Run in the simulation backend shell after driving a fresh stack."""
from dataclasses import asdict
import json
import os
from django.utils import timezone
from experimentation.models import Experiment, Metric
from experimentation.services import compute_results_summary
exp = Experiment.objects.get(environment__name="Simulation", name="Ship or Wait")
summary = compute_results_summary(exp, window_start=exp.started_at, window_end=timezone.now())
print(json.dumps(asdict(summary), default=str))
expected = json.loads(os.environ["EXPECTED_COUNTS"])
for metric in summary.metrics:
    event = Metric.objects.get(pk=metric.metric_id).name
    assert set(metric.variants) == set(expected), metric.variants
    for arm, stats in metric.variants.items():
        assert (stats.n, stats.sum) == (expected[arm]["n"], expected[arm][event]), (arm, event, stats)
assert len(summary.metrics) == 2
print("Reconciled both occurrence metrics and both exposure denominators.")
