#!/usr/bin/env python3
"""Import reviewed sources, events, persons and links. Dry run unless --apply."""
import argparse
import csv
import io
import json
import tempfile
from pathlib import Path

import schema

EDIT = Path(__file__).resolve().parents[1] / 'data_edit'
TABLES = {
    'sources': ('sources.csv', ('id',)),
    'persons': ('persons.csv', ('id',)),
    'events': ('events.csv', ('id',)),
    'links': ('person_events.csv', ('personId', 'eventId')),
}


def prepare(directory, data):
    """Validate and serialize every change before opening any destination for write."""
    if not isinstance(data, dict):
        raise ValueError('expected an object with table arrays')
    pending = {}
    for name, (filename, keys) in TABLES.items():
        items = data.get(name, [])
        if not isinstance(items, list) or any(not isinstance(r, dict) for r in items):
            raise ValueError(f'{name}: expected a list of objects')
        if not items:
            continue
        with (directory / filename).open(encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f, strict=True)
            fields = reader.fieldnames or []
            rows = list(reader)
        if not set(keys) <= set(fields) or len(fields) != len(set(fields)) or any(None in r for r in rows):
            raise ValueError(f'{filename}: invalid header or row width')
        unknown = {k for item in items for k in item} - set(fields)
        if unknown:
            raise ValueError(f'{filename}: unknown columns {sorted(unknown)}')
        seen = {tuple((r[k] or '').strip() for k in keys) for r in rows}
        defaults = {'enabled': 'TRUE'}
        if name == 'events':
            defaults.update(datePrecision='day', sequence='9999', layer='march', type='行军', importance='3', certainty='medium')
        initial = len(rows)
        for item in items:
            key = tuple(str(item.get(k) or '').strip() for k in keys)
            if not all(key):
                raise ValueError(f'{filename}: missing key {keys}')
            if key in seen:
                continue
            if name == 'sources' and schema.normalize_source_type(item.get('sourceType')) not in schema.VALID_SOURCE_TYPES:
                raise ValueError(f'{filename}: invalid sourceType for {key}')
            row = {field: defaults.get(field, '') for field in fields}
            row.update(item)
            row.update(zip(keys, key))
            if 'enabled' in row:
                schema.is_enabled(str(row['enabled']))
            if name == 'events' and 'displayDate' in fields:
                row['displayDate'] = row.get('displayDate') or row.get('date', '')
            rows.append(row)
            seen.add(key)
        if len(rows) == initial:
            continue
        buf = io.StringIO(newline='')
        writer = csv.DictWriter(buf, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
        pending[filename] = buf.getvalue().encode('utf-8-sig')
        print(f'{name}: +{len(rows) - initial}')
    return pending


def apply_changes(directory, pending):
    if not pending:
        return
    # Stage on the same filesystem so each replacement is atomic.
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        staging = Path(tmp)
        for name, content in pending.items():
            (staging / name).write_bytes(content)
        for name in pending:
            (staging / name).replace(directory / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    pending = prepare(EDIT, json.loads(args.file.read_text(encoding='utf-8-sig')))
    if args.apply:
        apply_changes(EDIT, pending)
    else:
        print('dry-run; pass --apply')


if __name__ == '__main__':
    main()
