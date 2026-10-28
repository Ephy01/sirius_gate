"""Проверка задачи в песочнице: генерация → действия → ответ.

Песочница не создаёт попытку в базе. Оба состояния передаются обратно строкой
``state``: так JavaScript не округляет большие целые числа внутри закрытого
состояния. Эталон и закрытое состояние доступны только организатору.
"""

from __future__ import annotations

import json
import secrets
from collections.abc import Callable
from typing import Any

from .errors import explain
from .family import MAX_DIFFICULTY, MIN_DIFFICULTY, State, TaskFamily

# Seed отображается числом в браузере; JavaScript точно хранит целые до 2**53.
SEED_BITS = 53


class SandboxError(Exception):
    """Ошибка песочницы; поле ``code`` передаётся клиенту через API."""

    code = 'SANDBOX_FAILED'


class TaskCodeFailed(SandboxError):
    code = 'TASK_CODE_FAILED'


class StateInvalid(SandboxError):
    code = 'SANDBOX_STATE_INVALID'


class ActionNotSupported(SandboxError):
    code = 'TASK_INTERACTION_ACTION_NOT_SUPPORTED'


class LevelNotSupported(SandboxError):
    code = 'TASK_LEVEL_NOT_SUPPORTED'


def _run(step: Callable[[], Any]) -> Any:
    """Выполнить код задачи и объяснить ошибку в диагностической панели."""

    try:
        return step()
    except Exception as error:
        raise TaskCodeFailed(explain(error)) from error


def _state_text(public_state: State, private_state: State) -> str:
    states = {'private_state': private_state, 'public_state': public_state}
    try:
        return json.dumps(states, ensure_ascii=False, indent=2, allow_nan=False)
    except (TypeError, ValueError) as error:
        raise TaskCodeFailed(f'Состояние задачи нельзя записать в JSON: {error}') from error


def _states(text: str) -> tuple[State, State]:
    try:
        state = json.loads(text)
        public_state, private_state = state['public_state'], state['private_state']
    except (ValueError, KeyError, TypeError):
        public_state = private_state = None
    if not isinstance(public_state, dict) or not isinstance(private_state, dict):
        raise StateInvalid('Состояние задачи повреждено. Сгенерируйте вариант заново.')
    return public_state, private_state


def _reference(family: TaskFamily, private_state: State) -> State:
    answer = None
    commands = []
    details = []
    if family.reference_answer is not None:
        answer, commands = _run(lambda: family.reference_answer(private_state))
    if family.debug_details is not None:
        details = _run(lambda: family.debug_details(private_state))
    return {'reference_answer': answer, 'reference_commands': list(commands), 'details': list(details)}


def generate(
    family: TaskFamily, *, difficulty: int = 1, seed: int | None = None, sub_kind: str | None = None
) -> State:
    """Создать вариант. Без seed выбирается случайное значение и возвращается клиенту."""

    if not MIN_DIFFICULTY <= difficulty <= MAX_DIFFICULTY:
        raise LevelNotSupported(f'Уровень сложности задаётся числом от {MIN_DIFFICULTY} до {MAX_DIFFICULTY}.')
    if seed is None:
        seed = secrets.randbits(SEED_BITS)
    context = {}
    if sub_kind:
        context['sub_kinds'] = [sub_kind]
    public_state, private_state = _run(lambda: family.generate(seed, difficulty, context))
    return {
        'family': family.key,
        'generator_version': family.version,
        'seed': seed,
        'difficulty': difficulty,
        'public_state': public_state,
        'state': _state_text(public_state, private_state),
        **_reference(family, private_state),
    }


def interact(
    family: TaskFamily, *, action_type: str, state: str, probe: str | None = None, op_id: str | None = None
) -> State:
    """Применить одно действие к варианту и вернуть его новое состояние."""

    action = family.actions.get(action_type)
    if action is None:
        raise ActionNotSupported('Эта команда не поддерживается текущей задачей.')
    public_state, private_state = _states(state)
    payload = {'client_action_id': secrets.token_hex(8), 'first_action_latency_ms': 0}
    if probe is not None:
        payload['probe'] = probe
    if op_id is not None:
        payload['op_id'] = op_id
    transition = _run(lambda: action(payload, public_state, private_state))
    return {
        'public_state': transition.public_state,
        'state': _state_text(transition.public_state, transition.private_state),
        'accepted': transition.accepted,
        'completed': transition.completed,
        'reason': transition.reason,
        'message': transition.message,
        'evaluation': transition.evaluation_state,
        **_reference(family, transition.private_state),
    }


def answer(family: TaskFamily, *, answer: str, state: str) -> State:
    """Проверить ответ по закрытому состоянию варианта."""

    _public_state, private_state = _states(state)
    evaluation = dict(_run(lambda: family.evaluate(answer, private_state)))
    return {'evaluation': evaluation, 'finalized': evaluation.get('should_finalize') is not False}
