from __future__ import annotations
import csv, random, re
from pathlib import Path
from typing import Any

class TrialPlan(str):

    def __new__(cls, *, phase: str, item: dict[str, str], index: int):
        condition = item['memory_cue'] if phase == 'study' else 'recognition'
        obj = str.__new__(cls, condition)
        obj.phase = phase
        obj.item = dict(item)
        obj.index = int(index)
        return obj

    def to_dict(self) -> dict[str, Any]:
        old = self.item['item_role'] == 'target'
        return {'phase': self.phase, 'condition': str(self), 'condition_id': f"{self.phase}_{self.item['item_id']}", 'trial_index_in_block': self.index, **self.item, 'is_old': old, 'correct_key': '' if self.phase == 'study' else 'f' if old else 'j'}


def load(path: Path):
    with Path(path).open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 120 or len({r.get('item_id') for r in rows}) != 120 or len({r.get('word') for r in rows}) != 120:
        raise ValueError('Expected 120 unique words and IDs')
    for row in rows:
        role = row.get('item_role')
        if not re.fullmatch('[a-z]{5}', row.get('word') or '') or not re.fullmatch('[SN][0-9]{3}', row.get('item_id') or ''):
            raise ValueError('Malformed ID or word')
        target = row['item_id'].startswith('S')
        if role != ('target' if target else 'distractor') or row.get('memory_cue') not in (('remember', 'forget') if target else ('',)):
            raise ValueError('Invalid item role or cue')
    for (cue, n) in (('remember', 30), ('forget', 30), ('', 60)):
        if sum((row['memory_cue'] == cue for row in rows)) != n:
            raise ValueError('Unbalanced cue allocation')
    return rows


def seed(n: int, label: str):
    """Match the browser's 32-bit schedule hash."""
    value = n & 4294967295
    for c in label:
        value = (value ^ ord(c)) * 16777619 & 4294967295
    return value


def generate_study_plans(path: Path, *, per_cue: int, base_seed: int):
    if not isinstance(per_cue, int) or not 1 <= per_cue <= 30:
        raise ValueError('Expected 1 to 30 words per cue')
    rows = load(path)
    chosen = []
    for cue in ('remember', 'forget'):
        chosen.extend([r for r in rows if r['memory_cue'] == cue][:per_cue])
    random.Random(seed(base_seed, 'study')).shuffle(chosen)
    return [TrialPlan(phase='study', item=r, index=i) for (i, r) in enumerate(chosen)]


def generate_test_plans(path: Path, *, studied: list[TrialPlan], foils: int, base_seed: int):
    if not isinstance(foils, int) or not 1 <= foils <= 60:
        raise ValueError('Expected 1 to 60 foils')
    rows = load(path)
    ids = {p.item['item_id'] for p in studied}
    lookup = {r['item_id']: r for r in rows if r['item_role'] == 'target'}
    if not studied or len(ids) != len(studied) or any((p.phase != 'study' or lookup.get(p.item['item_id']) != p.item for p in studied)):
        raise ValueError('Study items must be distinct targets from this pool')
    items = [r for r in rows if r['item_id'] in ids] + [r for r in rows if r['item_role'] == 'distractor'][:foils]
    random.Random(seed(base_seed, 'test')).shuffle(items)
    return [TrialPlan(phase='recognition', item=r, index=i) for (i, r) in enumerate(items)]


def score_recognition(is_old, key, rt):
    if key not in ('f', 'j', None, ''):
        raise ValueError('Unknown recognition response')
    if not key:
        outcome = 'timeout'
    elif is_old:
        outcome = 'hit' if key == 'f' else 'miss'
    else:
        outcome = 'false_alarm' if key == 'f' else 'correct_rejection'
    correct = outcome in ('hit', 'correct_rejection')
    return dict(response_key=key or '', response_rt=rt if key else None, timed_out=not key, correct=correct, response_correct=correct, outcome=outcome)


def summarize_test(rows: list[dict[str, Any]]):
    rec = [r for r in rows if r.get('phase') == 'recognition']
    result = {'timeouts': sum((r['outcome'] == 'timeout' for r in rec))}

    def rate(group, event):
        answered = [r for r in group if r['outcome'] != 'timeout']
        return sum((r['outcome'] == event for r in answered)) / len(answered) if answered else None
    result['false_alarm_rate'] = rate([r for r in rec if not r['is_old']], 'false_alarm')
    for cue in ('remember', 'forget'):
        old = [r for r in rec if r['is_old'] and r['memory_cue'] == cue]
        result[f'{cue}_hit_rate'] = rate(old, 'hit')
    (remember, forget) = (result['remember_hit_rate'], result['forget_hit_rate'])
    result['directed_forgetting_effect'] = remember - forget if remember is not None and forget is not None else None
    return result
