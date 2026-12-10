import json
from pathlib import Path

from cvmodel.role_summaries import ROLE_SUMMARY


def test_every_position_has_a_short_summary():
    catalog = json.loads((Path(__file__).parents[1] / "artifacts" / "role_catalog.json").read_text(encoding="utf-8"))
    for role in catalog:
        text = ROLE_SUMMARY.get(role, "")
        assert text, f"no summary for {role}"
        assert len(text) <= 160 and not text.lower().startswith("we are")
