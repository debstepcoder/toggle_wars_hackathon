"""Verify both displayed snapshots against Flagsmith's pinned statistics module."""
import json
import runpy
import sys
from pathlib import Path

stats = runpy.run_path(sys.argv[1])
for case in json.loads(Path("cases.json").read_text()):
    inputs = [stats["VariantStats"](n, k, k) for n, k in (case["control"], case["variant"])]
    actual = stats["compare_to_control"](*inputs)
    for key, field in [("lift","lift"), ("low","ci_low"), ("high","ci_high"), ("chance","chance_to_win")]:
        assert round(100 * getattr(actual, field), 1) == case[key], (case["id"], key, actual)
    print(case["id"], actual)
