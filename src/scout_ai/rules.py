"""Shared service requirements, independent of movement and presentation."""

from scout_ai.domain import BaseConfig, PatrolState


def check_base_requirements(patrol: PatrolState, base: BaseConfig) -> None:
    """Raise ValueError if completed bases or inventory forbid this service.

    This checks personal requirements only, not position, readiness or capacity.
    """
    if base.base_id in patrol.completed_bases:
        raise ValueError("The base has already been completed by this patrol.")
    if not base.prerequisites.issubset(patrol.completed_bases):
        raise ValueError("The patrol has not completed the required bases.")
    if not base.required_items.issubset(patrol.inventory):
        raise ValueError("The patrol does not have the required items.")
