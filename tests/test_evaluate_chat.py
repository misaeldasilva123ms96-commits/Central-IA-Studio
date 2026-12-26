import pytest
from scripts.evaluate_chat import cases, correct


def test_benchmark_coverage():
    items = list(cases())
    assert len(items) >= 100
    assert len({prompt for _, prompt, _ in items}) == len(items)
    assert len({domain for domain, _, _ in items}) >= 12


@pytest.mark.parametrize(
    "answer,expected,ok",
    [
        (" Pães. ", "pães", True),
        ("Não sei", "sim", False),
        ('{"n": 3}', {"n": 3}, True),
        ('{"n": true}', {"n": 1}, False),
        ('{"n":1,"n":3}', {"n": 3}, False),
        ("3.1", "3", False),
        ("O resultado é 3", "3", False),
    ],
)
def test_exact_scoring(answer, expected, ok):
    assert correct(answer, expected) is ok
