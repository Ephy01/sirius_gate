"""Описания встроенных семейств для конструктора контеста и песочницы."""

from __future__ import annotations

from .family import MAX_DIFFICULTY, MIN_DIFFICULTY, FamilyCard, State, TaskFamily, Variant


def describe(family: TaskFamily) -> State:
    """Собрать карточку семейства в том формате, который ожидает интерфейс."""

    card = family.card or FamilyCard(title=family.key)
    variants = []
    for key in family.sub_kinds:
        variant = card.variants.get(key, Variant(key))
        variants.append({'key': key, 'title': variant.title, 'description': variant.description})
    return {
        'key': family.key,
        'title': card.title,
        'description': card.description,
        'version': family.version,
        'listed': card.listed and not family.scripted_only,
        'scripted_only': family.scripted_only,
        'interactive': bool(family.actions),
        'default_weight': card.weight,
        'default_skin': card.skin,
        'min_difficulty': MIN_DIFFICULTY,
        'max_difficulty': MAX_DIFFICULTY,
        'variants': variants,
    }
