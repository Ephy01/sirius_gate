"""Проверка воспроизводимости генератора на 100 сохранённых вариантах.

Фикстура содержит SHA-256 исходных публичных и закрытых состояний.
Эталоны меняются только при изменении версии генератора.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from app.tasks.zendo.graph import GENERATOR_VERSION, generate_geo_zendo_task

FIXTURE_PATH = Path(__file__).parent / 'fixtures' / 'geo_zendo_golden.json'


def _state_hash(value: object) -> str:
    canonical = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode('utf-8')).hexdigest()


def test_geo_zendo_reproduces_golden_fixture():
    payload = json.loads(FIXTURE_PATH.read_text(encoding='utf-8'))
    assert payload['generator_version'] == GENERATOR_VERSION
    cases = payload['cases']
    assert len(cases) == 100

    for case in cases:
        public, private = generate_geo_zendo_task(seed=case['seed'], difficulty=case['difficulty'])
        variant = f'seed={case["seed"]} difficulty={case["difficulty"]}'
        assert _state_hash(public) == case['public_state_sha256'], f'public_state changed: {variant}'
        assert _state_hash(private) == case['private_state_sha256'], f'private_state changed: {variant}'
