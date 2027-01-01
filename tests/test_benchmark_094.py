from collections import Counter
import pytest

from scripts.evaluate_chat import correct
from scripts.benchmark_094 import cases, score, summarize


def test_fixed_suite_and_expected_answers():
    rows = list(cases())
    assert len(rows) == len({q for _, q, _ in rows}) == 100
    assert rows == list(cases())
    assert Counter(d for d, _, _ in rows) == {
        "programação": 25, "lógica": 20, "português": 15, "agentes": 15,
        "matemática": 10, "documentos": 10, "instruções": 5,
    }
    assert all(correct(expected, expected) for _, _, expected in rows)
    assert not any(correct("", expected) for _, _, expected in rows)


def test_score_requires_real_inputs_and_eligibility():
    rows = [[domain, True] for domain, _, _ in cases()]
    counts = summarize(rows)
    assert score(counts, eligible=False, speed=100, efficiency=100, stability=100) is None
    assert score(counts, eligible=True) is None
    assert score(counts, eligible=True, speed=100, efficiency=100, stability=100) == 100
    assert score(counts, eligible=True, speed=0, efficiency=0, stability=0) == 65
    for invalid in (float('nan'), True, 101, -1):
        with pytest.raises(ValueError):
            score(counts, eligible=True, speed=invalid, efficiency=50, stability=60)
    with pytest.raises(ValueError):
        summarize(rows[:-1])
    with pytest.raises(ValueError):
        summarize(rows[::-1])
