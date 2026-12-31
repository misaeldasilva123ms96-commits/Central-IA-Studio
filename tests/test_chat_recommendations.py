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


def test_filtered_recommendation_excludes_large_candidate_and_does_not_raise_budget():
    small = candidate("small", 19, 11)
    large = candidate("large", 45, 32, 1100)
    assert recommend_for([small, large])["choices"]["quality"] == "large"
    filtered = recommend_for([small, large], max_size_gib=1)
    assert set(filtered["choices"].values()) == {"small"}
    assert [item["id"] for item in filtered["entries"]] == ["small"]
    assert not recommend_for([large], max_size_gib=50, available=500*MIB)["choices"]


def test_compatibility_separates_evidence_from_hardware():
    demo = candidate("demo", 30, 15)
    other = candidate("other", 20, 12)
    unknown = candidate("unknown", 0, 8)
    unknown.benchmarks.clear()
    heavy = candidate("heavy", 100, 55, 9000)
    result = recommend_for([demo, other, unknown, heavy])
    assert [e["compatibility"] for e in result["entries"]] == [
        "recommended", "compatible", "experimental", "not_recommended"]
    assert result["entries"][-1]["reasons"]
    assert result["choices"]["balanced"] == "demo"
    assert not recommend_for([unknown], available=100*MIB)["choices"]


def test_unknown_instruction_support_does_not_promote_candidate():
    result = recommend_for([candidate("demo", 20, 30)], hardware=dict(
        cpu_physical=4, ram_total=16*1024*MIB))
    assert result["entries"][0]["compatibility"] == "experimental"
    assert result["choices"] == {}
