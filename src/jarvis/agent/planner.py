from dataclasses import dataclass

from pydantic import BaseModel, Field


class PlanDraft(BaseModel):
    summary: str = Field(min_length=1, max_length=500)
    steps: list[str] = Field(min_length=1, max_length=12)

    @classmethod
    def validate_steps(cls, steps: list[str]) -> list[str]:
        if any(not step.strip() or len(step) > 500 for step in steps):
            raise ValueError("Plan steps must be non-empty and at most 500 characters")
        return [step.strip() for step in steps]


@dataclass
class ProposedPlan:
    summary: str
    steps: list[str]

class Planner:
    """Validate structured, local-model plans before persisting them."""

    @staticmethod
    def parse_plan(raw: str) -> ProposedPlan:
        draft = PlanDraft.model_validate_json(raw)
        steps = PlanDraft.validate_steps(draft.steps)
        return ProposedPlan(summary=draft.summary.strip(), steps=steps)
