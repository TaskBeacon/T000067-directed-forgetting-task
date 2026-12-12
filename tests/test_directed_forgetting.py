import hashlib
from pathlib import Path

import pytest

from src.utils import generate_study_plans, generate_test_plans, load, score_recognition, summarize_test

POOL = Path(__file__).resolve().parents[1] / "assets/stimuli.csv"


@pytest.mark.parametrize("count,expected", [
    (6, "2460bcae9de7cdfa1c44e4ccfb2598f230acc5804dd0c0fd47763b3f29b60c44"),
    (30, "f735a6495dbc5076cfdf4e6fd5f13744479902f23c8e471d3fb1df0d4ee63166"),
])
def test_linkage_and_order(count, expected):
    study = generate_study_plans(POOL, per_cue=count, base_seed=67067)
    test = generate_test_plans(POOL, studied=study, foils=count*2, base_seed=67067)
    assert all(p.to_dict()["correct_key"] == "" for p in study)
    assert len(test) == len({p.item["word"] for p in test}) == count*4
    assert {p.item["item_id"] for p in study} == {p.item["item_id"] for p in test if p.to_dict()["correct_key"] == "f"}
    assert hashlib.sha256("|".join(p.item["item_id"] for p in study + test).encode()).hexdigest() == expected


def test_broken_pool_and_study_rejected(tmp_path):
    path = tmp_path / "pool.csv"
    for before, after in [("S002","S001"), ("remember","forget"), ("chair","apple"), ("target","distractor")]:
        path.write_text(POOL.read_text("utf8").replace(before,after,1),encoding="utf8")
        with pytest.raises(ValueError):
            load(path)
    study = generate_study_plans(POOL, per_cue=6, base_seed=67067)
    with pytest.raises(ValueError):
        generate_test_plans(POOL, studied=study + study[:1], foils=12, base_seed=67067)


@pytest.mark.parametrize("old,key,label", [
    (True, "f", "hit"), (True, "j", "miss"), (False, "f", "false_alarm"),
    (False, "j", "correct_rejection"), (False, None, "timeout"),
])
def test_outcomes(old, key, label):
    row = score_recognition(old, key, 0.3)
    assert row["outcome"] == label
    assert row["timed_out"] == (key is None)
    assert row["response_rt"] == (0.3 if key else None)


def test_rates_exclude_omissions_and_study():
    rows = [dict(phase="study", outcome="remember")]
    for cue, key in [("remember","f"), ("remember",None), ("forget","j"), ("",None)]:
        rows.append(dict(phase="recognition", is_old=bool(cue), memory_cue=cue,
                         **score_recognition(bool(cue), key, 0.3)))
    result = summarize_test(rows)
    assert result["directed_forgetting_effect"] == 1
    assert result["timeouts"] == 2 and result["false_alarm_rate"] is None
    assert summarize_test(rows[2:])["directed_forgetting_effect"] is None
