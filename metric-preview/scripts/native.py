import json, os
from dataclasses import asdict
from django.utils import timezone
from experimentation.models import Experiment, Metric, SDKExperimentationEvent
from experimentation.services import compute_results_summary

exp = Experiment.objects.get(environment__name="Simulation",name="Metric Preview")
expected = json.loads(os.environ["EXPECTED_COUNTS"])
summary = compute_results_summary(exp,window_start=exp.started_at,window_end=timezone.now())
assert len(summary.metrics)==2 and set(expected)=={"control","preview"}
names = {}
for metric in summary.metrics:
    event = Metric.objects.get(pk=metric.metric_id).name
    names[metric.metric_id] = event
    assert set(metric.variants)==set(expected)
    for arm,stats in metric.variants.items():
        assert (stats.n, stats.sum)==(expected[arm]["n"],expected[arm][event]), (arm,event,stats)
events = SDKExperimentationEvent.objects.filter(environment_key=exp.environment.api_key)
for name in ("aov_correct","aov_wrong","revenue_correct","revenue_wrong"):
    assert events.filter(event=name).values("identifier").distinct().count()==sum(v[name] for v in expected.values())
print(json.dumps({"traffic":"scripted only","ledger":expected,"metric_names":names,"native":asdict(summary)},default=str))
