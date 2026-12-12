from __future__ import annotations
from typing import Any
from psyflow import StimUnit, next_trial_id, set_trial_context
from .utils import TrialPlan, score_recognition


def ctx(u, tid, b, p, phase, d, keys, stim):
    set_trial_context(u, trial_id=tid, phase=phase, deadline_s=d, valid_keys=keys, block_id=b, condition_id=p['condition_id'], task_factors={**p, 'stage': phase}, stim_id=stim)


def run_trial(win, kb, settings, condition, stim_bank, trigger_runtime, block_id=None, block_idx=None):
    if not isinstance(condition, TrialPlan):
        raise TypeError('Directed forgetting requires TrialPlan')
    p = condition.to_dict()
    tid = next_trial_id()
    b = str(block_id or p['phase'])
    data = {'trial_id': tid, 'block_id': b, 'block_idx': int(block_idx or 0), **p}
    if p['phase'] == 'study':
        f = StimUnit('study_fixation', win, kb, runtime=trigger_runtime).add_stim(stim_bank.get('fixation'))
        ctx(f, tid, b, p, 'study_fixation', float(settings.fixation_duration), [], 'fixation')
        f.show(duration=float(settings.fixation_duration), onset_trigger=settings.triggers.get('fixation')).to_dict(data)
        w = StimUnit('study_word', win, kb, runtime=trigger_runtime).add_stim(stim_bank.rebuild('word', text=p['word']))
        ctx(w, tid, b, p, 'study_word', float(settings.word_duration), [], p['item_id'])
        w.show(duration=float(settings.word_duration), onset_trigger=settings.triggers.get('study_word')).to_dict(data)
        c = StimUnit('memory_cue', win, kb, runtime=trigger_runtime).add_stim(stim_bank.get(f"cue_{p['memory_cue']}"))
        ctx(c, tid, b, p, 'memory_cue', float(settings.cue_duration), [], p['memory_cue'])
        c.show(duration=float(settings.cue_duration), onset_trigger=settings.triggers.get(f"cue_{p['memory_cue']}")).to_dict(data)
        data.update(outcome=p['memory_cue'])
    else:
        keys = ['f', 'j']
        u = StimUnit('recognition_word', win, kb, runtime=trigger_runtime).add_stim(stim_bank.rebuild('word', text=p['word']))
        ctx(u, tid, b, p, 'recognition_word', float(settings.recognition_duration), keys, p['item_id'])
        u.capture_response(keys=keys, correct_keys=[p['correct_key']], duration=float(settings.recognition_duration), onset_trigger=settings.triggers.get('recognition_old' if p['is_old'] else 'recognition_new'), response_trigger={'f': settings.triggers.get('old_response'), 'j': settings.triggers.get('new_response')}, timeout_trigger=settings.triggers.get('recognition_timeout'), terminate_on_response=True).to_dict(data)
        r = u.get_state('response', None)
        data.update(score_recognition(p['is_old'], r, u.get_state('rt', None)))
    return data
