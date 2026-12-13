from dataclasses import dataclass


@dataclass
class ProposedPlan:
    summary: str
    steps: list[str]

class Planner:
    """Initial deterministic planner placeholder.

    Next milestone: ask the local model for schema-constrained JSON plans,
    then validate every step against registered capabilities.
    """
    def draft(self, request: str) -> ProposedPlan:
        return ProposedPlan(
            summary=f"Plan for: {request}",
            steps=[
                "Clarify the expected outcome and constraints",
                "Identify the required project context and permitted tools",
                "Prepare a proposed action list for user review",
                "Execute only individually approved, allow-listed actions",
                "Verify results and report what changed",
            ],
        )
