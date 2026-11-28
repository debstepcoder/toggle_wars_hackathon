"""Executed by manage.py shell inside the disposable local Flagsmith database."""
import os
from django.db import transaction
from core.dataclasses import AuthorData
from environments.models import Environment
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
    org, _ = Organisation.objects.get_or_create(name="Metric Preview")
    user = FFAdminUser.objects.filter(email="judge@example.invalid").first()
    if user is None:
        user = FFAdminUser.objects.create_user("judge@example.invalid", os.environ["LOCAL_ADMIN_PASSWORD"])
        user.add_organisation(org, role=OrganisationRole.ADMIN)
    project, _ = Project.objects.get_or_create(organisation=org, name="Metric editor")
    env, _ = Environment.objects.get_or_create(project=project, name=mode)
    WarehouseConnection.objects.get_or_create(environment=env, defaults=dict(
        name="Local experiment events", warehouse_type="postgres", status="connected",
        config={"source": "flagsmith_database"}))
    feature, _ = Feature.objects.get_or_create(project=project, name="metric_preview",
        defaults=dict(type=MULTIVARIATE, initial_value="A", default_enabled=True))
    option, _ = MultivariateFeatureOption.objects.get_or_create(feature=feature, key="preview",
        defaults=dict(type=STRING, string_value="B", default_percentage_allocation=50))
    exp, fresh = Experiment.objects.get_or_create(environment=env, feature=feature,
        defaults=dict(name="Metric Preview", hypothesis="A denominator preview helps editors save the requested metric."))
    if fresh:
        for event, direction, expected in [("aov_correct","up","increase"),
                                          ("revenue_correct","up","not_decrease")]:
            metric = Metric.objects.create(environment=env, name=event, direction=direction,
                aggregation="occurrence", definition={"version": 1, "event": event})
            ExperimentMetric.objects.create(experiment=exp, metric=metric, expected_direction=expected)
        apply_experiment_rollout(exp, RolloutSpec(enabled=True, rollout_percentage=100,
            feature_state_value="A", value_type="string", variants=[{"id":option.id,"weight":50}],
            author=AuthorData(user=user)))
        transition_experiment_status(exp, "running", user)
print("REVIEW_KEY=" + env.api_key)
