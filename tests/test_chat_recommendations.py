from types import SimpleNamespace
import pytest

from backend.chat_recommendations import recommend

MIB = 1024**2


def candidate(name, hits, speed, size=500):
    measure = SimpleNamespace(
        suite="fixture",
        hardware="CPU",
        context=2048,
        samples=108,
        hits=hits,
        peak_mib=size + 340,
        tokens_per_second=speed,
    )
    return SimpleNamespace(
        id=name,
        benchmarks=[measure],
        size=size * MIB,
        min_engine="0.9.2",
        ram_mib=2048,
        capabilities=["chat"],
    )


def recommend_for(candidates, **kw):
    args = dict(
        hardware=dict(
            cpu_physical=2,
            ram_total=8 * 1024 * MIB,
            instructions=["avx2", "fma", "bmi2", "f16c"],
            gpus=[dict(shared_bytes=8 * 1024 * MIB)],
        ),
        available=4 * 1024 * MIB,
        disk=10 * 1024 * MIB,
        current="0.9.2",
        purpose="chat",
    )
    return recommend(candidates, **(args | kw))


def test_preferences_use_comparable_evidence():
    fast = candidate("fast", 27, 24)
    accurate = candidate("accurate", 30, 15)
    result = recommend_for([fast, accurate])
    assert result["choices"]["speed"] == "fast"
    assert result["choices"]["quality"] == "accurate"
    assert result["choices"]["balanced"] in ("fast", "accurate")
    accurate.benchmarks[0].suite = "other"
    assert not recommend_for([fast, accurate])["choices"]


@pytest.mark.parametrize(
    "options",
    [
        dict(available=2700 * MIB),
        dict(disk=499 * MIB),
        dict(current="0.9.1"),
        dict(purpose="vision"),
        dict(hardware={}),
    ],
)
def test_no_unsafe_choices(options):
    assert not recommend_for([candidate("demo", 30, 15)], **options)["choices"]


def test_unmeasured_candidate_not_ranked():
    model = candidate("unknown", 30, 15)
    model.benchmarks.clear()
    assert not recommend_for([model])["choices"]
