import json,os
from dataclasses import asdict
from django.utils import timezone
from experimentation.models import Experiment,SDKExperimentationEvent
from experimentation.services import compute_results_summary
exp=Experiment.objects.get(name="Ready Workers",environment__name="Simulation")
rows=json.loads(os.environ["APP_LEDGER"])["episodes"]
events=SDKExperimentationEvent.objects.filter(environment_key=exp.environment.api_key)
exposures=events.filter(event="$flag_exposure",feature_name="worker_admission")
conversions=events.filter(event="batch_correct")
expected={(r["id"],{"A":"control","B":"hold"}[r["arm"]]) for r in rows}
assert set(exposures.values_list("identifier","value"))==expected
assert set(conversions.values_list("identifier",flat=True))=={r["id"] for r in rows if r["state"]=="correct"}
summary=compute_results_summary(exp,window_start=exp.started_at,window_end=timezone.now())
metric,=summary.metrics
for arm,key in [("A","control"),("B","hold")]:
    members=[r for r in rows if r["arm"]==arm]
    stats=metric.variants[key]
    assert (stats.n,stats.sum)==(len(members),sum(r["state"]=="correct" for r in members))
print(json.dumps({"source_release":"v2.295.2","sdk":"6.7.0","postgres_verified":"16.2","raw_exposures":exposures.count(),"raw_success_events":conversions.count(),"native":asdict(summary)},default=str))
