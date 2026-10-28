"""Shared task block construction and public assistant context."""

import pytest


def test_assistant_sees_task_blocks_without_click_commands():
    from app.ai import build_task_context
    from app.models import TaskInstance
    from app.task_support import blocks

    public = blocks.scene(
        'Нажмите клетку.',
        [blocks.grid([[blocks.cell('●', tone='accent', command='/op press:0:0'), blocks.cell()]])],
        commands=['op'],
    )
    task = TaskInstance(
        id='t',
        attempt_id='a',
        ordinal=1,
        family='unknown_task_family',
        generator_version='v1',
        seed=1,
        difficulty=1,
        public_state=public,
        private_state={'secret': 42},
    )

    context = build_task_context(task, [])

    assert context.payload['visibleState'] == {
        'blocks': [
            {
                'type': 'grid',
                'caption': None,
                'cells': [[{'text': '●', 'tone': 'accent'}, {'text': '', 'tone': 'plain'}]],
            }
        ],
        'commands': ['op'],
    }
    assert 'secret' not in context.canonical_json
    assert '/op press' not in context.canonical_json


def test_block_builders_reject_what_the_client_would_not_draw():
    from app.task_support import blocks

    with pytest.raises(ValueError, match='должна начинаться'):
        blocks.cell('1', command='press 1')
    with pytest.raises(ValueError, match='должна начинаться'):
        blocks.button('Нажать', 'нажми')
    with pytest.raises(ValueError, match='оттенок'):
        blocks.cell('1', tone='red')
    with pytest.raises(ValueError, match='прямоугольником'):
        blocks.grid([[1, 2], [3]])
    with pytest.raises(ValueError, match='столько же значений'):
        blocks.table(['a', 'b'], [[1]])
    with pytest.raises(ValueError, match='команды задачи'):
        blocks.scene('q', [], commands=['fly'])
    assert blocks.button('Готово', 'done') == {'label': 'Готово', 'command': 'done'}
    assert blocks.cell(command=' /op x ')['command'] == '/op x'
