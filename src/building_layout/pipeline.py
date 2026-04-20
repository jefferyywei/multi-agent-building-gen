from __future__ import annotations

from building_layout.agents import coordinator, layout, mep, structure, validator
from building_layout.schemas import PipelineResult


def run_pipeline(prompt: str) -> PipelineResult:
    state = coordinator.run(prompt)
    state = layout.run(state)
    state = structure.run(state)
    state = mep.run(state)
    state = validator.run(state)

    assert state.layout is not None
    assert state.structure is not None
    assert state.mep is not None
    assert state.validation is not None

    return PipelineResult(
        request=state.request,
        layout=state.layout,
        structure=state.structure,
        mep=state.mep,
        validation=state.validation,
    )

