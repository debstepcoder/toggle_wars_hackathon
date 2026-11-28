"""Executed by manage.py shell inside the disposable local Flagsmith database."""
import os
from django.db import transaction
from core.dataclasses import AuthorData
from environments.models import Environment, EnvironmentAPIKey
from experimentation.dataclasses import RolloutSpec
from experimentation.models import Experiment, ExperimentMetric, Metric, WarehouseConnection
from experimentation.services import apply_experiment_rollout, transition_experiment_status
from features.models import Feature
from features.feature_types import MULTIVARIATE
from features.multivariate.models import MultivariateFeatureOption
from features.value_types import STRING
from organisations.models import Organisation
from projects.models import Project
from users.models import FFAdminUser, OrganisationRole

mode = os.environ["REVIEW_MODE"]
with transaction.atomic():
    org, _ = Organisation.objects.get_or_create(name="Ready Workers")
    user = FFAdminUser.objects.filter(email="judge@example.invalid").first()
    if user is None:
        user = FFAdminUser.objects.create_user("judge@example.invalid", os.environ["LOCAL_ADMIN_PASSWORD"])
        user.add_organisation(org, role=OrganisationRole.ADMIN)
    project, _ = Project.objects.get_or_create(organisation=org, name="CSV imports")
    env, _ = Environment.objects.get_or_create(project=project, name=mode)
    WarehouseConnection.objects.get_or_create(environment=env, defaults=dict(
        name="Local experiment events", warehouse_type="postgres", status="connected",
        config={"source": "flagsmith_database"}))
    feature, _ = Feature.objects.get_or_create(project=project, name="worker_admission",
        defaults=dict(type=MULTIVARIATE, initial_value="A", default_enabled=True))
    option, _ = MultivariateFeatureOption.objects.get_or_create(feature=feature, key="hold",
        defaults=dict(type=STRING, string_value="B", default_percentage_allocation=50))
    exp, fresh = Experiment.objects.get_or_create(environment=env, feature=feature,
        defaults=dict(name="Ready Workers", hypothesis="Bounded readiness waiting may change correct imports by deadline."))
    if fresh:
        for event, direction, expected in [("batch_correct","up","increase")]:
            metric = Metric.objects.create(environment=env, name=event, direction=direction,
                aggregation="occurrence", definition={"version": 1, "event": event})
            ExperimentMetric.objects.create(experiment=exp, metric=metric, expected_direction=expected)
        apply_experiment_rollout(exp, RolloutSpec(enabled=True, rollout_percentage=100,
            feature_state_value="A", value_type="string", variants=[{"id":option.id,"weight":50}],
            author=AuthorData(user=user)))
        transition_experiment_status(exp, "running", user)
    Feature.objects.get_or_create(project=project,name="import_format",defaults={"initial_value":"cents","default_enabled":True})
    server_key,_=EnvironmentAPIKey.objects.get_or_create(environment=env,name="Local import worker")
print("WORKER_KEY="+server_key.key)
print("REVIEW_KEY=" + env.api_key)

print(f"RESULT_PATH=/project/{project.id}/environment/{env.api_key}/experiments/{exp.id}")
ui_env,_=Environment.objects.get_or_create(project=project,name="Dashboard settings")
print("UI_KEY="+ui_env.api_key)
