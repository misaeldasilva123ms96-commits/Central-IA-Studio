import httpx
import pytest
from scripts.discover_models import discover, inspect


def test_discovery_only_returns_candidates_from_requested_publisher():
    def feed(request):
        assert request.url.params["author"] == "Qwen"
        return httpx.Response(
            200,
            json=[
                {"id": "Qwen/New", "reviewed": True},
                {"id": "Qwen/../other"},
                {"id": "other/New"},
            ],
        )

    with httpx.Client(transport=httpx.MockTransport(feed)) as client:
        assert discover(client, "Qwen") == ["Qwen/New"]
        with pytest.raises(ValueError):
            discover(client, "unknown")


def test_metadata_is_never_promoted():
    def feed(request):
        return httpx.Response(
            200, json={"id": "Qwen/New", "sha": "1" * 40, "reviewed": True}
        )

    with httpx.Client(transport=httpx.MockTransport(feed)) as client:
        assert inspect(client, "Qwen/New")["reviewed"] is False
        with pytest.raises(ValueError):
            inspect(client, "Qwen/Other")
