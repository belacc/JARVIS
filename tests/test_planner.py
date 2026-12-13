import pytest

from jarvis.agent.planner import Planner


def test_planner_parses_structured_json():
    plan = Planner.parse_plan(
        '{"summary":"Review the project","steps":["List files","Read the README"]}'
    )
    assert plan.summary == "Review the project"
    assert plan.steps == ["List files", "Read the README"]


def test_planner_rejects_empty_plan():
    with pytest.raises(ValueError):
        Planner.parse_plan('{"summary":"No steps","steps":[]}')


def test_planner_rejects_blank_step():
    with pytest.raises(ValueError, match="Plan steps must be non-empty"):
        Planner.parse_plan('{"summary":"Bad plan","steps":["  "]}')
