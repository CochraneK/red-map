# -*- coding: utf-8 -*-
"""Data-contract enums shared by the table builder and the publication gate.

`build_json_from_tables.py` writes the published JSON and `check_project.py`
validates the tables.  Keeping the enums in one module means the writer and the
validator can never drift apart (the old code defaulted an unknown
``sourceType`` to ``authoritative`` in both places, which silently upgraded
candidate material into "verified" evidence).
"""
from __future__ import annotations

TRUE_VALUES = {'1', 'true', 'yes', 'y', '是', '启用', 'include', 'included', '保留'}
FALSE_VALUES = {'0', 'false', 'no', 'n', '否', '禁用', 'exclude', 'excluded', '删除'}


def is_enabled(value: str) -> bool:
    token = (value or '').strip().lower()
    if not token or token in TRUE_VALUES:
        return True
    if token in FALSE_VALUES:
        return False
    raise ValueError(f'enabled 值无法识别：{value!r}')


VALID_CERTAINTIES = {"high", "medium", "low"}
VALID_LAYERS = {"march", "spark_march", "theme_stat", "historiography"}
VALID_DATE_PRECISIONS = {"day", "month", "range", "approx"}
VALID_EVENT_TYPES = {"战斗", "行军", "决策", "渡险", "会师", "牺牲", "民生", "史料"}

# Only `authoritative` may support certainty=high.  Everything else is a
# candidate tier (book/memoir/subtitle/oral/public_narrative/game_text/...).
# A blank or misspelled value is an error, never a silent promotion.
VALID_SOURCE_TYPES = {
    "authoritative",
    "book",
    "memoir",
    "gazetteer",
    "ocr_text",
    "subtitle",
    "oral",
    "public_narrative",
    "game_text",
}
AUTHORITATIVE_SOURCE_TYPES = {"authoritative"}


def normalize_source_type(value: str) -> str:
    return (value or "").strip().lower()


def is_authoritative_source(value: str) -> bool:
    return normalize_source_type(value) in AUTHORITATIVE_SOURCE_TYPES
