"""Impact reports follow saved business bindings, never display or historical guesses."""
from uuid import UUID

import pytest
from pydantic import TypeAdapter, ValidationError

from opendirector.application.creation.creation_canvas import current_generation_inputs, prompt_projection
from opendirector.application.creation.creation_impact import build_generation_dependencies
from opendirector.domain.creation.commands import Query
from opendirector.domain.creation.generation import InputSnapshot, Job, ResultVersion, freeze_input_snapshot
from opendirector.domain.creation.models import ModelSnapshot
from opendirector.domain.creation.project import ProjectSnapshot
from test_creation_contracts import asset, asset_ref, entity, model, PROJECT, uid

pytestmark = pytest.mark.cpu


def impact_model(public=None):
    public = public or model()
    return ModelSnapshot(modelConfigId=public.id, inputRules=public.inputRules,
        **{key: getattr(public, key) for key in
           ('kind', 'modelId', 'url', 'protocol', 'connectionType', 'proxyMode', 'videoAdapter')})


def graph(count=4, links=((0, 1), (1, 2))):
    """Four adopted image specs: A -> B -> C, with independent D."""
    data = dict(project=dict(id=PROJECT, name='Impact'), generationSpecs=[
        entity(100+i, kind='image', purpose='generation', modelConfigId=uid(20), prompt=f'Shot {i}')
        for i in range(count)], canvasItems=[
        entity(200+i, kind='image', binding=dict(role='generation', objectRef=dict(id=uid(100+i))))
        for i in range(count)], assets=[], jobs=[], results=[], references=[])
    for i in range(count):
        source = next((source for source, target in links if target == i), None)
        if source is not None:
            data['references'].append(entity(600+i, binding='follow_current',
                targetSpecId=uid(100+i), source=dict(id=uid(200+source))))
        state = ProjectSnapshot.model_validate(data)
        spec, refs = current_generation_inputs(state, state.generationSpecs[i], impact_model().inputRules)
        frozen = InputSnapshot(spec=spec, model=impact_model(), references=refs)
        output = asset(300+i, 'image')
        job = Job(**entity(400+i, inputSnapshot=frozen, inputFingerprint=frozen.fingerprint(),
            execution=dict(kind='image', size='2K'), status='succeeded', recovery='done',
            phase='complete', asset=asset_ref(output)))
        result = ResultVersion(**entity(500+i, specId=spec.id, jobId=job.id,
            asset=job.asset, inputFingerprint=job.inputFingerprint))
        data['assets'].append(output)
        data['jobs'].append(job)
        data['results'].append(result)
        data['generationSpecs'][i]['currentResultId'] = result.id
    return ProjectSnapshot.model_validate(data)


def resolved(state):
    return {s.id: current_generation_inputs(state, s, impact_model().inputRules)[1]
            for s in state.generationSpecs}


def replace(state, collection, index, **updates):
    data = state.model_dump()
    data[collection] = list(data[collection])
    data[collection][index].update(updates)
    return ProjectSnapshot.model_validate(data)


def test_dependency_edges_use_active_business_bindings():
    state = graph()
    edges = build_generation_dependencies(state, resolved(state))
    assert [(e.sourceSpecId, e.targetSpecId, e.referenceId, e.inputConfirmed) for e in edges] == [
        (uid(100), uid(101), uid(601), True), (uid(101), uid(102), uid(602), True)]
    moved = replace(state, 'canvasItems', 3, position=dict(x=-999, y=-999))
    assert build_generation_dependencies(moved, resolved(moved)) == edges
    inactive = replace(state, 'references', 1, active=False)
    assert len(build_generation_dependencies(inactive, resolved(inactive))) == 1


def test_structure_control_reference_is_reported_as_an_effective_input():
    from test_fasth3_inputs import control_model
    public = control_model()
    current_model = impact_model(public)
    source = asset(300, 'video')
    state = ProjectSnapshot(project=dict(id=PROJECT, name='Control'), assets=[source],
        generationSpecs=[entity(100, kind='video', purpose='generation', modelConfigId=public.id,
            parameters=dict(videoMode='control'))],
        canvasItems=[entity(200, kind='video', binding=dict(role='material', objectRef=asset_ref(source)))],
        references=[entity(600, binding='follow_current', targetSpecId=uid(100),
            source=dict(id=uid(200)), role='control')])
    value = report(state, roots=(uid(100),), models={public.id: current_model})
    edge, = value.dependencies
    assert (edge.role, edge.sourceItemId, edge.assetId, edge.inputConfirmed) == ('control', uid(200), source.id, True)
    assert edge.sourceSpecId is None
    assert value.items[0].reuseState == 'no_result'


def adopt_single_result(state, current_model):
    output = state.assets[-1]
    spec, refs = current_generation_inputs(state, state.generationSpecs[0], current_model.inputRules)
    frozen = freeze_input_snapshot(spec, current_model, refs)
    options = {'video': dict(durationSeconds=5.0), 'image': dict(size='2K'), 'text': {}}
    job = Job(**entity(400, inputSnapshot=frozen, inputFingerprint=frozen.fingerprint(),
        execution=dict(kind=spec.kind, **options[spec.kind]),
        asset=asset_ref(output), status='succeeded', recovery='done'))
    result = ResultVersion(**entity(500, specId=spec.id, jobId=job.id, asset=job.asset, inputFingerprint=job.inputFingerprint))
    return state.model_copy(update=dict(jobs=(job,), results=(result,),
        generationSpecs=(spec.model_copy(update={'currentResultId': result.id}),)))


def test_native_h3_guide_uses_ordered_source_frames_and_an_active_video():
    fields = dict(modelId='FastH3-Omni', connectionType='self_hosted', videoAdapter='fasth3')
    capabilities = model('video', **fields).inputRules.videoCapabilities.model_dump()
    public = model('video', **fields, videoCapabilities={**capabilities, 'timelineGuides': True})
    assert public.inputRules.videoCapabilities.timelineGuides
    current_model = impact_model(public)
    source, guide, output = (asset(i, 'video') for i in (300, 301, 302))
    params = dict(videoMode='reference', durationSeconds=5.0,
                  h3Segment=dict(guideReferenceId=uid(601), sourceFrames=[0, 21]))
    state = ProjectSnapshot(project=dict(id=PROJECT, name='Segment'), assets=[source, guide, output],
        generationSpecs=[entity(100, kind='video', purpose='generation', modelConfigId=public.id,
            prompt='<Video 1> A dance', parameters=params)],
        canvasItems=[entity(200+i, kind='video', binding=dict(role='material', objectRef=asset_ref(value)))
                     for i, value in enumerate((source, guide))],
        references=[entity(600+i, binding='follow_current', order=i, targetSpecId=uid(100), source=dict(id=uid(200+i)))
                    for i in range(2)])
    state = adopt_single_result(state, current_model)
    options = dict(roots=(uid(100),), models={public.id: current_model})
    initial = report(state, **options)
    assert initial.items[0].reuseState == 'reusable'
    restored = replace(state, 'generationSpecs', 0, promptContent=[dict(type='text', text='<Video 1> A dance')])
    assert report(restored, **options).items[0].reuseState == 'reusable'
    assert [(d.sourceItemId, d.assetId, d.inputConfirmed) for d in initial.dependencies] == [
        (uid(200), source.id, True), (uid(201), guide.id, True)]
    changed = replace(state, 'generationSpecs', 0, revision=2, parameters={
        **params, 'h3Segment': dict(guideReferenceId=uid(601), sourceFrames=[21, 0])})
    item = report(changed, **options).items[0]
    assert (item.inputState, item.reuseState, item.reasons[0].fieldPaths) == ('changed', 'stale', ('spec.parameters',))
    assert changed.jobs[0].inputSnapshot.spec.parameters.h3Segment.sourceFrames == (0, 21)
    inactive = replace(state, 'references', 1, active=False)
    item = report(inactive, **options).items[0]
    assert (item.inputState, item.reuseState, item.reasons[0].code) == ('unresolved', 'unknown', 'input_unresolved')


@pytest.mark.parametrize('binding', ['follow_current', 'pinned'])
def test_keyframe_time_changes_the_adopted_input_without_rewriting_it(binding):
    public = model('video', modelId='Pika-H3', connectionType='self_hosted', videoAdapter='fasth3')
    current_model = impact_model(public)
    costume, pose, output = asset(300, 'image'), asset(301, 'image'), asset(302, 'video')
    state = ProjectSnapshot(project=dict(id=PROJECT, name='Keyframes'), assets=[costume, pose, output],
        generationSpecs=[entity(100, kind='video', purpose='generation', modelConfigId=public.id,
            prompt='A dance', parameters=dict(videoMode='reference', durationSeconds=5.0))],
        canvasItems=[entity(200+i, kind='image', binding=dict(role='material', objectRef=asset_ref(value)))
                     for i, value in enumerate((costume, pose))],
        references=[entity(600, binding='follow_current', targetSpecId=uid(100), source=dict(id=uid(200))),
            entity(601, binding=binding, targetSpecId=uid(100), role='keyframe', frameTimeMs=1250, order=1,
                source=dict(id=uid(201)) if binding == 'follow_current' else asset_ref(pose))])
    state = adopt_single_result(state, current_model)
    spec = state.generationSpecs[0]
    before = state.model_dump_json()
    value = report(state, roots=(spec.id,), models={public.id: current_model})
    assert (value.items[0].inputState, value.items[0].reuseState) == ('equal', 'reusable')
    assert [edge.role for edge in value.dependencies] == (
        ['reference', 'keyframe'] if binding == 'follow_current' else ['reference'])
    if binding == 'follow_current':
        edge = value.dependencies[1]
        assert (edge.sourceItemId, edge.assetId, edge.inputConfirmed) == (uid(201), pose.id, True)
        assert edge.sourceSpecId is None
    changed = replace(state, 'references', 1, frameTimeMs=2500, revision=2)
    item = report(changed, roots=(spec.id,), models={public.id: current_model}).items[0]
    assert (item.inputState, item.reuseState) == ('changed', 'stale')
    assert item.reasons[0].fieldPaths == ('references',)
    assert changed.jobs[0].inputSnapshot.references[1].frameTimeMs == 1250
    assert state.model_dump_json() == before


def test_pinned_hidden_override_and_subject_bindings():
    state = graph()
    hidden = replace(state, 'canvasItems', 1, visible=False)
    assert build_generation_dependencies(hidden, resolved(hidden)) == build_generation_dependencies(state, resolved(state))
    pinned = replace(state, 'references', 1, binding='pinned', source=asset_ref(state.assets[1]).model_dump(),
        sourceVersion=dict(objectType='canvas_item', id=uid(201), revision=1))
    assert [e.targetSpecId for e in build_generation_dependencies(pinned, resolved(pinned))] == [uid(101)]
    # An explicit override wins even when it is the same bytes as a generated result.
    data = state.model_dump()
    override = asset(310, 'image').model_copy(update={'provenance': state.assets[0].provenance.model_copy(
        update={'source': 'imported', 'importedFrom': 'generated'})})
    data['assets'] = [*state.assets, override]
    data['canvasItems'][1]['binding']['materialOverride'] = asset_ref(override).model_dump()
    overridden = ProjectSnapshot.model_validate(data)
    edge = build_generation_dependencies(overridden, resolved(overridden))[1]
    assert edge.sourceSpecId is None and edge.assetId == override.id
    data = state.model_dump()
    data['editorDocuments'] = [entity(700, kind='subject', data=dict(main=asset_ref(state.assets[0]),
        auxiliaries=[asset_ref(state.assets[3])]))]
    data['canvasItems'] = [*state.canvasItems, entity(701, kind='subject',
        binding=dict(role='editor', objectRef=dict(id=uid(700), kind='subject')))]
    data['references'][1]['source']['id'] = uid(701)
    subject = ProjectSnapshot.model_validate(data)
    edges = [e for e in build_generation_dependencies(subject, resolved(subject)) if e.targetSpecId == uid(102)]
    assert {(e.assetId, e.sourceItemId, e.sourceSpecId) for e in edges} == {
        (uid(300), uid(701), None), (uid(303), uid(701), None)}


def test_historical_usage_does_not_create_live_dependencies():
    state = replace(graph(), 'references', 1, source=dict(id=uid(203)))
    assert state.jobs[2].inputSnapshot.references[0].sourceVersion.id == uid(201)
    edges = build_generation_dependencies(state, resolved(state))
    assert edges[1].sourceSpecId == uid(103)
    inputs = resolved(state)
    inputs[uid(102)] = None
    uncertain = build_generation_dependencies(state, inputs)[1]
    assert uncertain.sourceSpecId == uid(103) and not uncertain.inputConfirmed
    assert uncertain.assetId is None


def query(**fields):
    return TypeAdapter(Query).validate_python(dict(type='generation.impact', queryId=uid(900),
        projectId=PROJECT, rootSpecIds=[uid(101)], **fields))


def test_impact_query_is_registered_without_changing_ordinary_queries():
    parsed = query()
    assert parsed.rootSpecIds == (uid(101),) and parsed.maxNodes == 2000
    ordinary = TypeAdapter(Query).validate_python(dict(type='project.get', queryId=uid(900), projectId=PROJECT))
    assert ordinary.type == 'project.get'


def test_dependency_budget_rejects_partial_reports():
    from opendirector.domain.creation.validation import ContractError
    state = graph()
    # Construct a trusted in-memory stress fixture without a huge persisted document.
    state = state.model_copy(update={'references': tuple(
        state.references[0].model_copy(update={'id': uid(10000+i), 'order': i}) for i in range(20001))})
    with pytest.raises(ContractError) as error:
        build_generation_dependencies(state, {uid(101): None})
    assert error.value.issue.code == 'impact_scope_exceeded'


def test_report_rejects_unknown_states_and_reason_codes():
    from opendirector.domain.creation.impact import GenerationImpactItem, ImpactReason
    with pytest.raises(ValidationError):
        GenerationImpactItem(specId=uid(100), specRevision=1, inputState='equal',
            reuseState='auto_retry', relation='root')
    with pytest.raises(ValidationError):
        ImpactReason(code='auto_submit')


@pytest.mark.parametrize('updates', [
    {'rootSpecIds': []}, {'rootSpecIds': [uid(101), uid(101)]}, {'rootSpecIds': ['invalid']},
    {'rootSpecIds': [UUID(int=i+1000) for i in range(101)]},
    {'maxNodes': 0}, {'maxNodes': 10001}, {'maxNodes': True}, {'maxNodes': '5'}, {'unexpected': True},
])
def test_impact_query_rejects_unbounded_or_ambiguous_inputs(updates):
    data = dict(type='generation.impact', queryId=uid(900), projectId=PROJECT, rootSpecIds=[uid(101)])
    with pytest.raises(ValidationError):
        TypeAdapter(Query).validate_python(data | updates)


def report(state=None, *, models=None, missing=(), available=None, roots=(uid(101),), max_nodes=2000):
    from opendirector.application.creation.creation_impact import analyze_generation_impact
    return analyze_generation_impact(state or graph(), root_spec_ids=roots,
        models={uid(20): impact_model()} if models is None else models,
        asset_available=available or (lambda key: key not in missing), max_nodes=max_nodes)


def by_spec(value):
    return {item.specId: item for item in value.items}


def new_result(state, index, *, adopt=True, number=1000):
    """Build an accepted result from real inputs, independently of the analyzer."""
    from opendirector.domain.creation.generation import execution_spec
    spec, refs = current_generation_inputs(state, state.generationSpecs[index], impact_model().inputRules)
    frozen = InputSnapshot(spec=execution_spec(spec, refs, impact_model().inputRules).model_copy(
        update={'currentResultId': None}), model=impact_model(), references=refs)
    output = asset(number, 'image')
    job = Job(**entity(number+1, inputSnapshot=frozen, inputFingerprint=frozen.fingerprint(),
        execution=dict(kind='image', size='2K'), status='succeeded', recovery='done', phase='complete',
        asset=asset_ref(output)))
    result = ResultVersion(**entity(number+2, specId=spec.id, jobId=job.id,
        asset=job.asset, inputFingerprint=job.inputFingerprint))
    data = state.model_dump()
    data.update(assets=[*state.assets, output], jobs=[*state.jobs, job], results=[*state.results, result])
    if adopt:
        data['generationSpecs'][index]['currentResultId'] = result.id
    return ProjectSnapshot.model_validate(data)


def test_unchanged_adopted_results_are_reusable():
    calls = []
    value = report(available=lambda key: calls.append(key) or True)
    assert [item.reuseState for item in value.items] == ['reusable'] * 4
    assert [item.relation for item in value.items] == ['independent', 'root', 'downstream', 'independent']
    assert all(item.inputState == 'equal' and item.baselineInputFingerprint == item.currentInputFingerprint for item in value.items)
    assert [item.baselineJobId for item in value.items] == [uid(400+i) for i in range(4)]
    assert sorted(calls) == [uid(300+i) for i in range(4)]  # shared inputs checked once


def test_preset_instructions_are_compared_without_rewriting_accepted_evidence(monkeypatch):
    from dataclasses import replace as replace_preset
    from opendirector.domain.media import image_presets
    state = graph(count=1, links=())
    spec = state.generationSpecs[0].model_copy(update={
        'parameters': state.generationSpecs[0].parameters.model_copy(update={'preset': 'four-view'})})
    frozen = state.jobs[0].inputSnapshot.model_copy(update={
        'spec': spec.model_copy(update={'currentResultId': None}),
        'presetPrompt': image_presets.FOUR_VIEW_TEXT})
    data = state.model_dump()
    data['generationSpecs'] = [spec]
    data['jobs'] = [state.jobs[0].model_copy(update={'inputSnapshot': frozen, 'inputFingerprint': frozen.fingerprint()})]
    data['results'] = [state.results[0].model_copy(update={'inputFingerprint': frozen.fingerprint()})]
    state = ProjectSnapshot.model_validate(data)
    before = state.model_dump_json()
    value = report(state, roots=(spec.id,))
    assert (value.items[0].inputState, value.items[0].reuseState) == ('equal', 'reusable')

    monkeypatch.setitem(image_presets.PRESETS, 'four-view', replace_preset(
        image_presets.PRESETS['four-view'], text_prompts=('Revised preset instructions',)))
    changed = report(state, roots=(spec.id,)).items[0]
    assert (changed.inputState, changed.reuseState) == ('changed', 'stale')
    assert changed.reasons[0].fieldPaths == ('presetPrompt',)
    assert state.model_dump_json() == before


@pytest.mark.parametrize('text,parts', [
    ('Shot 1', ['Shot 1']), ('猫\n  镜头 ', ['猫', '\n  镜头 ']), ('', []),
])
@pytest.mark.parametrize('structured_first', [False, True])
def test_plain_prompt_reuse_keeps_both_snapshot_fingerprints(text, parts, structured_first):
    content = [dict(type='text', text=part) for part in parts]
    state = replace(graph(), 'generationSpecs', 1, prompt=text, promptContent=content if structured_first else None)
    state = new_result(state, 1)
    state = replace(state, 'generationSpecs', 1, promptContent=None if structured_first else content)
    before = state.model_dump_json()
    item = report(state).items[1]
    assert (item.inputState, item.reuseState, item.reasons) == ('equal', 'reusable', ())
    assert item.baselineInputFingerprint == state.jobs[-1].inputFingerprint
    assert item.currentInputFingerprint == new_result(state, 1, number=1100).jobs[-1].inputFingerprint
    assert item.currentInputFingerprint != item.baselineInputFingerprint
    assert state.model_dump_json() == before


def test_plain_prompt_equivalence_does_not_mask_other_input_changes():
    state = replace(graph(), 'generationSpecs', 1, promptContent=[dict(type='text', text='Shot 1')],
                    parameters=dict(size='1024x1024'))
    item = report(state).items[1]
    assert item.reuseState == 'stale'
    assert item.reasons[0].fieldPaths == ('spec.parameters',)


def test_equivalent_prompt_still_requires_the_adopted_file():
    state = replace(graph(), 'generationSpecs', 1, promptContent=[dict(type='text', text='Shot 1')])
    item = report(state, missing=(uid(301),)).items[1]
    assert (item.inputState, item.reuseState) == ('equal', 'unavailable')
    assert item.reasons[0].code == 'output_unavailable'


def test_excess_prompt_parts_are_not_folded_into_plain_text():
    from opendirector.domain.rule_facts import REFERENCE_CONTENT_PARTS
    content = [dict(type='text', text='Shot 1')] + [dict(type='text', text='')] * REFERENCE_CONTENT_PARTS
    state = replace(graph(), 'generationSpecs', 1, promptContent=content)
    assert report(state).items[1].reuseState == 'stale'


@pytest.mark.parametrize('content,expected', [([], 'reusable'), ([dict(type='text', text='')], 'stale')])
def test_empty_prompt_preserves_the_preset_separator(content, expected):
    state = ProjectSnapshot(project=dict(id=PROJECT, name='Preset'), assets=[asset(300, 'image')],
        generationSpecs=[entity(100, kind='image', purpose='generation', modelConfigId=uid(20),
                               parameters=dict(preset='four-view'))])
    state = adopt_single_result(state, impact_model())
    changed = replace(state, 'generationSpecs', 0, promptContent=content)
    assert report(changed, roots=(uid(100),)).items[0].reuseState == expected


@pytest.mark.parametrize('content', [
    [dict(type='text', text='Shot 1 ')],
    [dict(type='reference', referenceId=uid(601))],
    [dict(type='text', text='Shot 1'), dict(type='reference', referenceId=uid(601))],
])
def test_matching_prompt_string_cannot_hide_content_changes(content):
    state = replace(graph(), 'generationSpecs', 1, promptContent=content)
    items = report(state).items
    assert (items[1].inputState, items[1].reuseState) == ('changed', 'stale')
    assert items[1].reasons[0].fieldPaths == ('spec.promptContent',)
    assert items[2].reuseState == 'pending_upstream'


def test_prompt_reference_position_matters_even_when_rendered_text_matches():
    token = dict(type='reference', referenceId=uid(601))
    label = dict(type='text', text='@A')
    state = replace(graph(), 'canvasItems', 0, title='A')
    state = replace(state, 'generationSpecs', 1, prompt='@A@A', promptContent=[token, label])
    state = new_result(state, 1)
    moved = replace(state, 'generationSpecs', 1, promptContent=[label, token])
    for snapshot in (state, moved):
        data = snapshot.model_dump()
        assert prompt_projection(data, data['generationSpecs'][1]) == '@A@A'
    assert report(state).items[1].reuseState == 'reusable'
    item = report(moved).items[1]
    assert item.reuseState == 'stale' and item.reasons[0].fieldPaths == ('spec.promptContent',)
    plain = replace(state, 'generationSpecs', 1, promptContent=None)
    assert report(plain).items[1].reuseState == 'stale'


@pytest.mark.parametrize('kind', ['text', 'video'])
def test_plain_prompt_forms_remain_distinct_when_adapter_adds_reference_labels(kind):
    public = (model('agent') if kind == 'text' else
              model('video', modelId='FastH3-Omni', connectionType='self_hosted', videoAdapter='fasth3'))
    current = impact_model(public)
    source = asset(300, 'image')
    state = ProjectSnapshot(project=dict(id=PROJECT, name='Labels'), assets=[source, asset(301, kind)],
        generationSpecs=[entity(100, kind=kind, purpose='generation', modelConfigId=public.id, prompt='A',
            parameters=dict(videoMode='reference') if kind == 'video' else {})],
        canvasItems=[entity(200, kind='image', binding=dict(role='material', objectRef=asset_ref(source)))],
        references=[entity(600, binding='follow_current', targetSpecId=uid(100), source=dict(id=uid(200)))])
    state = adopt_single_result(state, current)
    changed = replace(state, 'generationSpecs', 0, promptContent=[dict(type='text', text='A')])
    item, = report(changed, roots=(uid(100),), models={public.id: current}).items
    assert item.reuseState == 'stale' and item.reasons[0].fieldPaths == ('spec.promptContent',)


def prepared_prompt_inputs(state, current, store=None):
    from types import SimpleNamespace
    from opendirector.application.creation.creation_generation import CreationGeneration
    from opendirector.integrations.reference_inputs import generation_references
    runner = SimpleNamespace(projects=SimpleNamespace(snapshot=lambda pid: state))
    task = CreationGeneration.task(runner, adopt_single_result(state, current).jobs[0])
    return generation_references(store, task, current.model_dump())


@pytest.mark.parametrize('at_limit', [False, True])
def test_plain_prompt_part_budget_includes_the_image_preset(at_limit):
    from opendirector.domain.rule_facts import REFERENCE_CONTENT_PARTS
    current = impact_model()
    state = ProjectSnapshot(project=dict(id=PROJECT, name='Preset'), assets=[asset(300, 'image')],
        generationSpecs=[entity(100, kind='image', purpose='generation', modelConfigId=uid(20),
                               prompt='A', parameters=dict(preset='four-view'))])
    state = adopt_single_result(state, current)
    count = REFERENCE_CONTENT_PARTS if at_limit else REFERENCE_CONTENT_PARTS - 1
    content = [dict(type='text', text='A')] + [dict(type='text', text='')] * (count - 1)
    restored = replace(state, 'generationSpecs', 0, promptContent=content)
    if at_limit:
        with pytest.raises(ValidationError) as error:
            prepared_prompt_inputs(restored, current)
        assert error.value.errors()[0]['type'] == 'too_long'
    else:
        assert prepared_prompt_inputs(restored, current) == prepared_prompt_inputs(state, current)
    item, = report(restored, roots=(uid(100),)).items
    assert item.reuseState == ('stale' if at_limit else 'reusable')


@pytest.mark.parametrize('roles,prompt,equal', [
    (['reference'], '<Picture 1> A', True),
    (['reference'], '<Picture 2> A', False),
    (['first_frame', 'last_frame'], 'A', True),
    (['keyframe'], 'A', True),
    (['keyframe', 'reference'], 'A', False),
    (['keyframe', 'reference'], '<Picture 1> A', True),
])
def test_fasth3_plain_prompt_reuse_matches_prepared_images(roles, prompt, equal):
    from hashlib import sha256
    from types import SimpleNamespace
    from opendirector.application.creation.creation_generation import media_record
    from test_tool_tasks import png
    dual = 'first_frame' in roles
    public = model('video', modelId='FastH3-Omni', connectionType='self_hosted',
                   videoAdapter='fasth3_dual' if dual else 'fasth3')
    current = impact_model(public)
    data = png((256, 256))
    image = asset(300, 'image')
    image = image.model_copy(update=dict(fingerprint='sha256:' + sha256(data).hexdigest(),
        metadata=image.metadata.model_copy(update=dict(width=256, height=256, size=len(data)))))
    state = ProjectSnapshot(project=dict(id=PROJECT, name='Labels'), assets=[image, asset(301, 'video')],
        generationSpecs=[entity(100, kind='video', purpose='generation', modelConfigId=public.id,
            prompt=prompt, parameters=dict(videoMode='first_frame' if dual else 'reference'))],
        canvasItems=[entity(200, kind='image', binding=dict(role='material', objectRef=asset_ref(image)))],
        references=[entity(600+i, binding='follow_current', order=i, role=role, targetSpecId=uid(100),
            source=dict(id=uid(200)), **({'frameTimeMs': 0} if role == 'keyframe' else {}))
            for i, role in enumerate(roles)])
    state = adopt_single_result(state, current)
    restored = replace(state, 'generationSpecs', 0, promptContent=[dict(type='text', text=prompt)])
    store = SimpleNamespace(asset=lambda owner, key: (data, media_record(image)))
    assert (prepared_prompt_inputs(state, current, store) == prepared_prompt_inputs(restored, current, store)) is equal
    item, = report(restored, roots=(uid(100),), models={public.id: current}).items
    assert item.reuseState == ('reusable' if equal else 'stale')


@pytest.mark.parametrize('mode,prompt,expected', [
    ('control', 'A', 'reusable'), ('continuation', 'A', 'reusable'),
    ('reference', '<Video 1> <Audio 2>', 'reusable'),
    ('reference', '<Video 1> <Audio 1>', 'stale'),
])
def test_fasth3_plain_prompt_accounts_for_video_roles_and_soundtracks(mode, prompt, expected):
    public = model('video', modelId='FastH3-Omni', connectionType='self_hosted', videoAdapter='fasth3')
    current = impact_model(public)
    video = asset(300, 'video')
    video = video.model_copy(update=dict(metadata=video.metadata.model_copy(update=dict(hasAudio=True))))
    sources = [video, asset(301, 'audio')] if mode == 'reference' else [video]
    state = ProjectSnapshot(project=dict(id=PROJECT, name='Video'), assets=[*sources, asset(302, 'video')],
        generationSpecs=[entity(100, kind='video', purpose='generation', modelConfigId=public.id,
            prompt=prompt, parameters=dict(videoMode=mode))],
        canvasItems=[entity(200+i, kind=value.kind, binding=dict(role='material', objectRef=asset_ref(value)))
                     for i, value in enumerate(sources)],
        references=[entity(600+i, binding='follow_current', order=i, role=mode, targetSpecId=uid(100),
            source=dict(id=uid(200+i))) for i in range(len(sources))])
    state = adopt_single_result(state, current)
    restored = replace(state, 'generationSpecs', 0, promptContent=[dict(type='text', text=prompt)])
    item, = report(restored, roots=(uid(100),), models={public.id: current}).items
    assert item.reuseState == expected


def test_pending_upstream_is_not_current_input_mismatch():
    state = replace(graph(), 'generationSpecs', 1, prompt='Changed B', revision=2)
    items = report(state).items
    assert [(i.inputState, i.reuseState) for i in items] == [
        ('equal', 'reusable'), ('changed', 'stale'), ('equal', 'pending_upstream'), ('equal', 'reusable')]
    assert items[1].reasons[0].fieldPaths == ('spec.prompt',)
    assert any(r.code == 'upstream_pending' and r.objectId == uid(101) and r.referenceId == uid(602) for r in items[2].reasons)


def test_adoption_changes_direct_consumer_inputs():
    state = graph(5, ((0, 1), (1, 2), (2, 4)))
    state = new_result(replace(state, 'generationSpecs', 1, prompt='B2', revision=2), 1)
    items = report(state).items
    assert [(i.inputState, i.reuseState) for i in items] == [
        ('equal', 'reusable'), ('equal', 'reusable'), ('changed', 'stale'),
        ('equal', 'reusable'), ('equal', 'pending_upstream')]


@pytest.mark.parametrize('state_name', ['stale', 'unknown'])
@pytest.mark.parametrize('reverse', [False, True])
def test_upstream_reuse_evidence_reaches_the_entire_chain(state_name, reverse):
    state = graph(5, ((0, 1), (1, 2), (2, 3)))
    if state_name == 'stale':
        state = replace(state, 'generationSpecs', 0, prompt='A changed', revision=2)
    else:
        state = replace(state, 'jobs', 0, adapterParameters={'guide': 'unregistered'})
    if reverse:
        state = state.model_copy(update={'generationSpecs': tuple(reversed(state.generationSpecs))})
    before = state.model_dump_json()
    items = {item.specId: item for item in report(state, roots=(uid(100),)).items}
    expected = 'pending_upstream' if state_name == 'stale' else 'unknown'
    reason = 'upstream_pending' if state_name == 'stale' else 'dependency_unresolved'
    assert items[uid(100)].reuseState == state_name
    for index in (1, 2, 3):
        item = items[uid(100 + index)]
        assert (item.inputState, item.reuseState, item.relation) == ('equal', expected, 'downstream')
        assert item.upstreamSpecIds == (uid(99 + index),)
        assert [(r.code, r.objectId) for r in item.reasons] == [(reason, uid(99 + index))]
    assert (items[uid(104)].reuseState, items[uid(104)].relation) == ('reusable', 'independent')
    assert state.model_dump_json() == before


def test_candidate_and_pinned_reference_do_not_invalidate():
    state = graph()
    candidate = new_result(state, 1, adopt=False)
    assert all(i.reuseState == 'reusable' for i in report(candidate).items)
    pinned = replace(state, 'references', 1, binding='pinned', source=asset_ref(state.assets[1]).model_dump(),
        sourceVersion=dict(objectType='canvas_item', id=uid(201), revision=1))
    pinned = new_result(pinned, 2)  # Adopt C generated from a fixed reference.
    adopted = new_result(pinned, 1, number=1100)
    item = report(adopted).items[2]
    assert (item.inputState, item.reuseState, item.relation) == ('equal', 'reusable', 'independent')


def test_display_changes_do_not_change_effective_inputs():
    state = replace(graph(), 'canvasItems', 1, position=dict(x=99, y=20), visible=False, revision=2)
    state = replace(state, 'assets', 1, name='A renamed file', revision=2)
    assert all(i.inputState == 'equal' and i.reuseState == 'reusable' for i in report(state).items)


@pytest.mark.parametrize('change,path', [
    ('model', 'model'), ('rules', 'model'), ('connection', 'model'), ('parameters', 'spec.parameters'),
    ('identity', 'references'), ('source_identity', 'references'), ('order', 'references'), ('role', 'references'),
])
def test_model_parameters_order_and_identity_changes_are_detected(change, path):
    state = graph()
    models = {uid(20): impact_model()}
    if change == 'model':
        models[uid(20)] = models[uid(20)].model_copy(update={'modelId': 'another-model'})
    elif change == 'rules':
        models[uid(20)] = models[uid(20)].model_copy(update={'inputRules': models[uid(20)].inputRules.model_copy(update={'maxImages': 1})})
    elif change == 'connection':
        models[uid(20)] = models[uid(20)].model_copy(update={'url': 'https://other.example/v1'})
    elif change == 'parameters':
        state = replace(state, 'generationSpecs', 1, parameters=dict(size='1024x1024'))
    elif change == 'identity':
        data = state.model_dump()
        twin = state.assets[0].model_copy(update={'id': uid(999), 'path': f'assets/{uid(999)}'})
        data['assets'] = [*state.assets, twin]
        data['canvasItems'][0]['binding'] = dict(role='material', objectRef=asset_ref(twin))
        state = ProjectSnapshot.model_validate(data)
    elif change == 'source_identity':
        data = state.model_dump()
        data['canvasItems'] = [*state.canvasItems, entity(999, kind='image', binding=dict(role='material', objectRef=asset_ref(state.assets[0])))]
        data['references'][0]['source']['id'] = uid(999)
        state = ProjectSnapshot.model_validate(data)
    elif change == 'role':
        state = replace(state, 'references', 0, role='first_frame')
    else:
        data = state.model_dump()
        data['references'] = [*state.references, entity(699, binding='follow_current', targetSpecId=uid(101), source=dict(id=uid(203)), order=1)]
        state = new_result(ProjectSnapshot.model_validate(data), 1)
        data = state.model_dump()
        data['references'][0]['order'], data['references'][2]['order'] = 1, 0
        state = ProjectSnapshot.model_validate(data)
    item = report(state, models=models).items[1]
    assert item.inputState == 'changed' and item.reuseState == 'stale'
    assert path in next(r.fieldPaths for r in item.reasons if r.code == 'inputs_changed')


def test_missing_output_and_unrecorded_inputs_are_not_reusable():
    state = graph()
    missing = report(state, missing=(uid(303),)).items[3]
    assert missing.reuseState == 'unavailable' and missing.reasons[0].code == 'output_unavailable'
    unresolved = report(state, models={}).items[1]
    assert (unresolved.inputState, unresolved.reuseState) == ('unresolved', 'unknown')
    assert unresolved.reasons[0].code == 'model_unresolved'
    incomplete = replace(state, 'jobs', 1, adapterParameters={'guide_frames': [0, 8], 'adapter': 'external'})
    assert report(incomplete).items[1].reuseState == 'unknown'
    assert 'execution_basis_incomplete' in [r.code for r in report(incomplete).items[1].reasons]
    # Defensive analyzer checks also reject inconsistent in-memory adopted links.
    broken = state.model_copy(update={'results': tuple(r for r in state.results if r.id != uid(501))})
    assert report(broken).items[1].reuseState == 'unknown'
    missing_input = report(state, missing=(uid(300),)).items[1]
    assert missing_input.reuseState == 'unknown' and missing_input.inputState == 'unresolved'
    assert 'input_unresolved' in [r.code for r in missing_input.reasons]
    empty = replace(state, 'generationSpecs', 1, currentResultId=None)
    assert report(empty).items[1].reuseState == 'no_result'


def test_active_and_unknown_jobs_do_not_create_retry_actions():
    state = graph()
    active = state.jobs[1].model_copy(update={'id': uid(901), 'status': 'running', 'phase': 'poll',
        'recovery': 'remote', 'externalTaskId': 'original-task', 'asset': None, 'resumeAllowed': True})
    unknown = active.model_copy(update={'id': uid(902), 'status': 'interrupted', 'recovery': 'review',
        'resumeAllowed': False, 'externalTaskId': None})
    state = state.model_copy(update={'jobs': (*state.jobs, active, unknown)})
    before = state.model_dump_json()
    item = report(state).items[1]
    assert item.reuseState == 'reusable' and item.activeJobIds == (uid(901), uid(902))
    assert state.model_dump_json() == before
    assert not {'action', 'submit', 'resume', 'retry'} & set(item.model_dump())


@pytest.mark.parametrize('source_role', ['generation', 'material'])
def test_timeline_consumers_are_reported_without_mutation(source_role):
    state = graph()
    resources = [dict(asset=asset_ref(state.assets[i]), title=f'Clip {i}') for i in (1, 2, 3)]
    data = state.model_dump()
    source_id = uid(201)
    if source_role == 'material':
        source_id = uid(810)
        data['canvasItems'] = [*state.canvasItems, entity(810, kind='image',
            binding=dict(role='material', objectRef=asset_ref(state.assets[1])))]
    data['editorDocuments'] = [entity(800, kind='timeline', revision=3,
        inputConnections=[dict(id=uid(801), sourceId=source_id, slotId='b', asset=asset_ref(state.assets[1]))],
        data=dict(fps=24, width=128, height=128, tracks=[dict(id='v', kind='visual', title='Shots', clips=[
            dict(id=key, resource=res, inPoint=0, outPoint=1) for key, res in zip(('b', 'c', 'd'), resources)])]))]
    state = new_result(ProjectSnapshot.model_validate(data), 1)  # timeline retains B1
    before = state.model_dump_json()
    value = report(state)
    association = 'asset_and_source' if source_role == 'generation' else 'asset'
    assert [(c.clipId, c.association, c.assetId, c.specIds, c.revision, c.sourceItemId)
            for c in value.timelineConsumers] == [
        ('b', association, uid(301), (uid(101),), 3, source_id),
        ('c', 'asset', uid(302), (uid(102),), 3, None)]
    # Retained material provenance does not introduce another generation edge.
    assert [(e.sourceSpecId, e.targetSpecId) for e in value.dependencies] == [
        (uid(100), uid(101)), (uid(101), uid(102))]
    assert state.model_dump_json() == before


def test_timeline_candidate_usage_preserves_the_adopted_reuse_baseline():
    state = new_result(graph(), 1, adopt=False)
    data = state.model_dump()
    data['editorDocuments'] = [entity(800, kind='timeline', data=dict(
        fps=24, width=128, height=128, tracks=[dict(id='v', kind='visual', title='Shots', clips=[dict(
            id='candidate', resource=dict(asset=asset_ref(state.assets[-1]), title='Candidate'),
            inPoint=0, outPoint=1)])]))]
    state = ProjectSnapshot.model_validate(data)
    before = state.model_dump_json()
    value = report(state)
    consumer, = value.timelineConsumers
    assert (consumer.assetId, consumer.specIds, consumer.association) == (uid(1000), (uid(101),), 'asset')
    assert (value.items[1].currentResultId, value.items[1].baselineJobId) == (uid(501), uid(401))
    assert all(item.reuseState == 'reusable' for item in value.items)
    assert state.model_dump_json() == before


def test_timeline_override_keeps_source_association_without_following_generation():
    state = graph()
    override = asset(310, 'image').model_copy(update={
        'provenance': state.assets[0].provenance.model_copy(update={'source': 'imported', 'importedFrom': 'generated'})})
    data = state.model_dump()
    data['assets'] = [*state.assets, override]
    data['canvasItems'][1]['binding']['materialOverride'] = asset_ref(override).model_dump()
    data['editorDocuments'] = [entity(800, kind='timeline',
        inputConnections=[dict(id=uid(801), sourceId=uid(201), slotId='override', asset=asset_ref(override))],
        data=dict(fps=24, width=128, height=128, tracks=[dict(id='v', kind='visual', title='Shots', clips=[dict(
            id='override', resource=dict(asset=asset_ref(override), title='Imported override'), inPoint=0, outPoint=1)])]))]
    state = ProjectSnapshot.model_validate(data)
    before = state.model_dump_json()
    value = report(state)
    consumer, = value.timelineConsumers
    assert (consumer.clipId, consumer.association, consumer.sourceItemId, consumer.assetId, consumer.specIds) == (
        'override', 'source', uid(201), override.id, (uid(101),))
    edge = next(edge for edge in value.dependencies if edge.targetSpecId == uid(102))
    assert (edge.sourceSpecId, edge.sourceItemId, edge.assetId) == (None, uid(201), override.id)
    assert value.items[2].relation == 'independent'
    assert state.model_dump_json() == before
    disconnected = replace(state, 'editorDocuments', 0, inputConnections=[])
    assert report(disconnected).timelineConsumers == ()


def test_snapshot_normalization_matches_generation_acceptance(tmp_path):
    from generation_helpers import new_project, command
    from test_creation_generation_service import Provider
    from opendirector.application.creation.creation_generation import CreationGeneration
    from opendirector.infrastructure.model_configs import ModelConfigs
    project = new_project(tmp_path)
    configs = ModelConfigs(tmp_path)
    config = configs.save('video', 'http://127.0.0.1:12345/v1', 'standard-video-fixture', '',
        connection_type='self_hosted', protocol='vllm_omni', auth_mode='none', video_adapter='standard',
        video_capabilities={'outputs': [{'resolution': '480P', 'width': 832, 'height': 480, 'durations': [5]}],
            'defaultResolution': '480P', 'defaultDuration': 5, 'dimensionStep': 2})
    runner = CreationGeneration(project[0], configs, Provider())
    request = command(project, config, parameters={'videoMode': 'reference', 'resolution': '480P'})
    receipt = runner.prepare(request, session=project[2])
    assert receipt.status == 'accepted'
    state = project[0].snapshot(project[1])
    spec, job = state.generationSpecs[-1], state.jobs[-1]
    current, refs = current_generation_inputs(state, spec, job.inputSnapshot.model.inputRules)
    frozen = freeze_input_snapshot(current, job.inputSnapshot.model, refs)
    assert frozen == job.inputSnapshot and frozen.fingerprint() == job.inputFingerprint
    assert spec.parameters.videoMode == 'reference' and frozen.spec.parameters.videoMode == 'first_frame'


def test_many_references_follow_current_acceptance_rules():
    from opendirector.domain.creation.generation import validate_generation
    state = graph()
    data = state.model_dump()
    source = asset(9000, 'text')
    data['assets'] = [*state.assets, source]
    data['canvasItems'][0].update(kind='text', binding=dict(role='material', objectRef=asset_ref(source)))
    data['references'] = [entity(10000+i, binding='follow_current', targetSpecId=uid(101),
        source=dict(id=uid(200)), order=i) for i in range(65)]
    state = ProjectSnapshot.model_validate(data)
    effective, references = current_generation_inputs(state, state.generationSpecs[1], impact_model().inputRules)
    validate_generation(effective, model(), references, submitting=True)
    state = new_result(state, 1)
    assert len(state.jobs[-1].inputSnapshot.references) == 65
    item = report(state).items[1]
    assert (item.inputState, item.reuseState) == ('equal', 'reusable')


@pytest.mark.parametrize('parameters', [
    {'seconds': '5', 'duration': 5, 'num_frames': 124, 'fps': 24, 'seed': 123},
    {'duration': 5, 'generate_audio': True, 'audio': 'native', 'operation': 'text', 'route': '/text2video/fixture'},
])
def test_ordinary_adapter_settings_do_not_invent_missing_guide_requirements(parameters):
    from opendirector.domain.creation.generation import VideoGenerationSpec
    public = model('video')
    frozen_model = ModelSnapshot(modelConfigId=public.id, inputRules=public.inputRules,
        **{key: getattr(public, key) for key in ('kind', 'modelId', 'url', 'protocol', 'connectionType', 'videoAdapter')})
    frozen = InputSnapshot(spec=VideoGenerationSpec(**entity(100, kind='video', purpose='generation', modelConfigId=public.id)), model=frozen_model)
    output = asset(300, 'video')
    job = Job(**entity(400, inputSnapshot=frozen, inputFingerprint=frozen.fingerprint(),
        execution=dict(kind='video'), asset=asset_ref(output), status='succeeded', recovery='done',
        adapterParameters=parameters))
    result = ResultVersion(**entity(500, specId=uid(100), jobId=job.id, asset=job.asset, inputFingerprint=job.inputFingerprint))
    state = ProjectSnapshot(project=dict(id=PROJECT, name='Video'), assets=[output], jobs=[job], results=[result],
        generationSpecs=[frozen.spec.model_copy(update={'currentResultId': result.id})])
    assert report(state, models={public.id: frozen_model}, roots=(uid(100),)).items[0].reuseState == 'reusable'


def test_context_only_is_not_a_propagation_edge_but_retains_shared_fingerprint_semantics():
    from opendirector.domain.creation.generation import VideoGenerationSpec
    state = graph()
    public = model('video')
    video_model = ModelSnapshot(modelConfigId=uid(21), inputRules=public.inputRules,
        **{key: getattr(public, key) for key in ('kind', 'modelId', 'url', 'protocol', 'connectionType', 'videoAdapter')})
    data = state.model_dump()
    data['generationSpecs'] = list(data['generationSpecs'])
    data['generationSpecs'][2] = VideoGenerationSpec(**entity(102, kind='video', purpose='generation', modelConfigId=uid(21)))
    data['canvasItems'][2]['kind'] = 'video'
    data['jobs'] = [j for j in state.jobs if j.id != uid(402)]
    data['results'] = [r for r in state.results if r.id != uid(502)]
    state = ProjectSnapshot.model_validate(data)
    spec, refs = current_generation_inputs(state, state.generationSpecs[2], video_model.inputRules)
    assert refs[0].transmission == 'context_only'
    frozen = InputSnapshot(spec=spec, model=video_model, references=refs)
    output = asset(350, 'video')
    job = Job(**entity(450, inputSnapshot=frozen, inputFingerprint=frozen.fingerprint(), execution=dict(kind='video'),
        status='succeeded', recovery='done', asset=asset_ref(output)))
    result = ResultVersion(**entity(550, specId=spec.id, jobId=job.id, asset=job.asset, inputFingerprint=job.inputFingerprint))
    data = state.model_dump()
    data.update(assets=[*state.assets, output], jobs=[*state.jobs, job], results=[*state.results, result])
    data['generationSpecs'][2]['currentResultId'] = result.id
    state = ProjectSnapshot.model_validate(data)
    models = {uid(20): impact_model(), uid(21): video_model}
    changed = replace(state, 'generationSpecs', 1, prompt='B changed')
    value = report(changed, models=models)
    assert value.items[2].reuseState == 'reusable'
    assert not any(e.targetSpecId == uid(102) for e in value.dependencies)
    adopted = new_result(changed, 1)
    item = report(adopted, models=models).items[2]
    assert (item.inputState, item.reuseState) == ('changed', 'stale')
    assert item.reasons[0].fieldPaths == ('references',)


@pytest.mark.parametrize('reverse', [False, True])
def test_unknown_upstream_overrides_pending_independently_of_reference_order(reverse):
    state = graph()
    data = state.model_dump()
    data['references'] = [*state.references, entity(650, binding='follow_current',
        targetSpecId=uid(102), source=dict(id=uid(203)), order=1)]
    state = new_result(ProjectSnapshot.model_validate(data), 2)
    state = replace(state, 'generationSpecs', 1, prompt='B changed')
    # D's adopted inputs still match, but its execution evidence is incomplete.
    state = replace(state, 'jobs', 3, adapterParameters={'guide': 'unregistered'})
    if reverse:
        state = state.model_copy(update={'references': tuple(reversed(state.references))})
    item = report(state).items[2]
    assert item.inputState == 'equal'
    assert item.reuseState == 'unknown'
    assert any(reason.code == 'dependency_unresolved' and reason.objectId == uid(103) for reason in item.reasons)


def test_timeline_text_overlay_retains_generated_source_without_replacing_text():
    from opendirector.domain.creation.generation import TextGenerationSpec
    from test_creation_timeline_text import data as timeline_data
    public = model('agent')
    text_model = ModelSnapshot(modelConfigId=public.id, inputRules=public.inputRules,
        **{key: getattr(public, key) for key in ('kind', 'modelId', 'url', 'protocol', 'connectionType', 'videoAdapter')})
    spec = TextGenerationSpec(**entity(100, kind='text', purpose='generation', modelConfigId=public.id))
    frozen = freeze_input_snapshot(spec, text_model, ())
    output, font = asset(350, 'text'), asset(351, 'file')
    job = Job(**entity(450, inputSnapshot=frozen, inputFingerprint=frozen.fingerprint(), execution=dict(kind='text'),
        status='succeeded', recovery='done', asset=asset_ref(output)))
    result = ResultVersion(**entity(550, specId=spec.id, jobId=job.id, asset=job.asset, inputFingerprint=job.inputFingerprint))
    timeline = timeline_data()
    timeline['fonts'][0]['asset'] = asset_ref(font)
    timeline['overlays'][0].update(sourceAsset=asset_ref(output), text='Edited retained title')
    state = ProjectSnapshot(project=dict(id=PROJECT, name='Text impact'), assets=[output, font], jobs=[job], results=[result],
        generationSpecs=[spec.model_copy(update={'currentResultId': result.id})],
        editorDocuments=[entity(800, kind='timeline', revision=3, data=timeline)])
    before = state.model_dump_json()
    consumers = report(state, roots=(spec.id,), models={public.id: text_model}).timelineConsumers
    assert len(consumers) == 1
    consumer = consumers[0]
    assert (consumer.kind, consumer.overlayId, consumer.assetId, consumer.specIds, consumer.association) == (
        'text_overlay', 'a', output.id, (spec.id,), 'asset')
    assert consumer.editorDocumentId == uid(800) and consumer.revision == 3
    assert state.model_dump_json() == before


@pytest.mark.parametrize('status,recovery,cancellation', [
    ('failed', 'download', 'not_requested'), ('failed', 'local', 'not_requested'),
    ('cancelled', 'remote', 'unknown'), ('cancelled', 'remote', 'requested'),
])
def test_recoverable_jobs_keep_their_original_identity(status, recovery, cancellation):
    state = graph()
    original = state.jobs[1].model_copy(update=dict(id=uid(901), status=status, recovery=recovery,
        asset=None, resumeAllowed=True, cancelRequested=cancellation != 'not_requested',
        remoteCancellation=cancellation, externalTaskId='accepted-original-job'))
    terminal = original.model_copy(update=dict(id=uid(902), recovery='retry', resumeAllowed=False,
        remoteCancellation='confirmed' if cancellation != 'not_requested' else cancellation))
    state = state.model_copy(update={'jobs': (*state.jobs, original, terminal)})
    item = report(state).items[1]
    assert item.activeJobIds == (original.id,)
    assert item.reuseState == 'reusable'


@pytest.mark.parametrize('evidence', ['timeline', 'jobs', 'combined'])
def test_report_evidence_overflow_is_explicit_including_pending_job_ids(evidence):
    from opendirector.domain.creation.validation import ContractError
    state = graph(count=1, links=())
    data = state.model_dump()
    if evidence in {'jobs', 'combined'}:
        count = 10001 if evidence == 'combined' else 20001
        original = state.jobs[0]
        data['jobs'] = [original, *(original.model_copy(update=dict(id=UUID(int=10000+i), status='running',
            recovery='remote', externalTaskId=f'accepted-{i}', asset=None)) for i in range(count))]
    if evidence in {'timeline', 'combined'}:
        count = 10000 if evidence == 'combined' else 20001
        resource = dict(asset=asset_ref(state.assets[0]), title='Retained output')
        data['editorDocuments'] = [entity(800, kind='timeline', data=dict(fps=24, width=16, height=16,
            tracks=[dict(id='v', kind='visual', title='Shots', clips=[dict(id=str(i), resource=resource,
                inPoint=0, outPoint=1) for i in range(count)])]))]
    state = ProjectSnapshot.model_validate(data)
    with pytest.raises(ContractError) as error:
        report(state, roots=(uid(100),), max_nodes=1)
    assert error.value.issue.code == 'impact_scope_exceeded'
