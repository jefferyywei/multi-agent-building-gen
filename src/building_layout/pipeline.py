from __future__ import annotations

from building_layout.agents import component_selector, coordinator, layout, mep, structure, validator
from building_layout.schemas import PipelineResult


def run_pipeline(prompt: str, *, use_llm: bool = False) -> PipelineResult:
    state = coordinator.run(prompt, use_llm=use_llm)
    state = layout.run(state, use_llm=use_llm)
    state = structure.run(state)
    state = mep.run(state)
    state = component_selector.run(state, use_llm=use_llm)
    state = validator.run(state)

    assert state.layout is not None
    assert state.structure is not None
    assert state.mep is not None
    assert state.component_selection is not None
    assert state.validation is not None

    return PipelineResult(
        request=state.request,
        layout=state.layout,
        structure=state.structure,
        mep=state.mep,
        component_selection=state.component_selection,
        validation=state.validation,
    )
