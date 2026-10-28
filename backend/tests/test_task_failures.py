"""A task code failure must not stop the participant's attempt."""

from dataclasses import replace

from task_contest import events, family, open_contest

from app.tasks import FAMILIES


def _broken_generation(*_arguments):
    raise RuntimeError('генерация сломана')


def test_participant_gets_another_family_when_generation_fails(tmp_path, monkeypatch):
    monkeypatch.setitem(
        FAMILIES, 'geo_probability', replace(FAMILIES['geo_probability'], generate=_broken_generation)
    )
    application, client, participant, attempt_id = open_contest(
        tmp_path, [family('geo_probability'), family('geo_transform')]
    )
    with client:
        returned = []
        for step in range(8):
            path = '/api/v1/participant/tasks/current' if step == 0 else '/api/v1/participant/tasks/next'
            opened = (
                client.get(path, headers=participant) if step == 0 else client.post(path, headers=participant)
            )
            assert opened.status_code == 200, opened.text
            task = opened.json()['task']
            returned.append(task['family'])
            client.post(f'/api/v1/participant/tasks/{task["id"]}/skip', headers=participant)

    assert returned == ['geo_transform'] * 8
    failures = events(application, attempt_id, 'task_generation_failed')
    assert failures
    assert {failure['family'] for failure in failures} == {'geo_probability'}
    assert failures[0]['error'].startswith('RuntimeError: генерация сломана\n')


def test_all_failing_families_produce_an_explained_error(tmp_path, monkeypatch):
    monkeypatch.setitem(
        FAMILIES, 'geo_probability', replace(FAMILIES['geo_probability'], generate=_broken_generation)
    )
    application, client, participant, attempt_id = open_contest(tmp_path, [family('geo_probability')])
    with client:
        opened = client.get('/api/v1/participant/tasks/current', headers=participant)

    assert opened.status_code == 503
    assert opened.json()['detail']['code'] == 'TASK_GENERATION_FAILED'
    assert len(events(application, attempt_id, 'task_generation_failed')) == 1


def test_failed_check_is_reported_and_task_can_be_skipped(tmp_path, monkeypatch):
    def broken_check(_answer, private):
        return private['no such key']

    monkeypatch.setitem(
        FAMILIES, 'geo_probability', replace(FAMILIES['geo_probability'], evaluate=broken_check)
    )
    application, client, participant, attempt_id = open_contest(tmp_path, [family('geo_probability')])
    with client:
        task = client.get('/api/v1/participant/tasks/current', headers=participant).json()['task']
        answered = client.post(
            f'/api/v1/participant/tasks/{task["id"]}/answer', headers=participant, json={'answer': '1/2'}
        )
        skipped = client.post(f'/api/v1/participant/tasks/{task["id"]}/skip', headers=participant)
        following = client.post('/api/v1/participant/tasks/next', headers=participant)

    assert answered.status_code == 422
    assert answered.json()['detail']['code'] == 'TASK_CODE_FAILED'
    assert '/skip' in answered.json()['detail']['message']
    assert skipped.status_code == 200
    assert following.json()['task']['ordinal'] == 2
    (failure,) = events(application, attempt_id, 'task_code_failed')
    assert failure['action'] == 'answer'
    assert failure['error'].startswith("KeyError: 'no such key'\n")


def test_failed_move_leaves_task_unchanged_and_allows_next_action(tmp_path, monkeypatch):
    original = FAMILIES['machine_reach']

    def sometimes_broken(payload, public, private):
        if payload['op_id'] == 'boom':
            raise RuntimeError('операция сломана')
        return original.actions['apply_op'](payload, public, private)

    monkeypatch.setitem(
        FAMILIES,
        'machine_reach',
        replace(original, actions={**original.actions, 'apply_op': sometimes_broken}),
    )
    configured = {**family('machine_reach'), 'sub_kinds': ['lamps_gf2']}
    application, client, participant, attempt_id = open_contest(tmp_path, [configured])
    with client:
        task = client.get('/api/v1/participant/tasks/current', headers=participant).json()['task']
        url = f'/api/v1/participant/tasks/{task["id"]}/interactions'
        broken = client.post(
            url,
            headers=participant,
            json={'action_type': 'apply_op', 'op_id': 'boom', 'client_action_id': 'a1'},
        )
        current = client.get('/api/v1/participant/tasks/current', headers=participant).json()['task']
        moved = client.post(
            url,
            headers=participant,
            json={
                'action_type': 'apply_op',
                'op_id': task['public_state']['ops'][0]['id'],
                'client_action_id': 'a2',
            },
        )

    assert broken.status_code == 422
    assert broken.json()['detail']['code'] == 'TASK_CODE_FAILED'
    assert current['public_state'] == task['public_state']
    assert moved.status_code == 200
    assert moved.json()['task']['public_state']['steps_taken'] == 1
    (failure,) = events(application, attempt_id, 'task_code_failed')
    assert (failure['action'], failure['error'].splitlines()[0]) == (
        'apply_op',
        'RuntimeError: операция сломана',
    )
