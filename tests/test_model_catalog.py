from test_central import client, fake_engine
import base64
import json
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from backend.model_catalog import CatalogCache


@pytest.fixture
def signed(tmp_path):
    key = Ed25519PrivateKey.generate()
    cache = CatalogCache(tmp_path, key.public_key().public_bytes_raw())

    def package(version=1, **changes):
        model = dict(
            id="demo",
            name="Demo",
            publisher="Qwen",
            repository="Qwen/Demo",
            revision="a" * 40,
            filename="demo.gguf",
            size=123,
            sha256="a" * 64,
            license="Apache-2.0",
            architecture="qwen35",
            quantization="Q4_0",
            capabilities=["chat"],
            min_engine="0.9.2",
            ram_mib=3072,
            released="2026-01-01",
            validated="2026-02-01",
            benchmarks=[],
        )
        model.update(changes)
        data = dict(
            schema_version=1,
            kind="central-chat-catalog",
            version=version,
            models=[model],
        )
        raw = json.dumps(data).encode()
        return raw, base64.b64encode(key.sign(raw))

    return cache, package


def test_authenticated_cache(signed):
    cache, package = signed
    raw, sig = package(2)
    assert cache.install(raw, sig).version == 2
    assert cache.install(raw, sig).version == 2
    for bad in [(raw + b" ", sig), (raw, b"!"), package(1), package(2, name="Other")]:
        with pytest.raises(ValueError):
            cache.install(*bad)
    assert (
        cache.read().models[0].url
        == "https://huggingface.co/Qwen/Demo/resolve/" + "a" * 40 + "/demo.gguf"
    )
    assert cache.install(*package(3)).version == 3


@pytest.mark.parametrize(
    "bad",
    [
        {"filename": "../demo.gguf"},
        {"filename": "CON.gguf"},
        {"filename": "demo.exe"},
        {"url": "https://example.org"},
        {"repository": "evil/Demo"},
        {"revision": "main"},
        {"sha256": "x" * 64},
        {"size": True},
        {"size": 0},
        {"validated": "2025-01-01"},
        {"command": "tool"},
        {"capabilities": ["shell"]},
        {"license": ""},
    ],
)
def test_invalid_catalog_preserves_cache(signed, bad):
    cache, package = signed
    cache.install(*package())
    with pytest.raises(ValueError):
        cache.install(*package(2, **bad))
    assert cache.read().version == 1


def test_catalog_network_requires_confirmation(signed):
    import httpx
    from backend.model_catalog import refresh

    cache, package = signed
    raw, sig = package()
    calls = []

    def serve(request):
        calls.append(request.url)
        return httpx.Response(
            200, content=sig if request.url.path.endswith(".sig") else raw
        )

    with httpx.Client(transport=httpx.MockTransport(serve)) as client:
        with pytest.raises(ValueError):
            refresh(cache, client, confirmed=False)
        assert calls == []
        assert refresh(cache, client, confirmed=True).version == 1
        assert len(calls) == 2 and all(
            u.host == "raw.githubusercontent.com" for u in calls
        )
    assert cache.read().version == 1


def test_catalog_redirect_rejected(signed):
    import httpx
    from backend.model_catalog import refresh

    cache, package = signed
    cache.install(*package())
    calls = []

    def redirect(request):
        calls.append(request.url)
        return httpx.Response(302, headers={"Location": "https://example.org"})

    with httpx.Client(
        transport=httpx.MockTransport(redirect), follow_redirects=True
    ) as client:
        with pytest.raises(ValueError):
            refresh(cache, client, confirmed=True)
    assert len(calls) == 1 and cache.read().version == 1


def test_consent_bound_to_exact_model(signed, tmp_path):
    from backend.chat_library import ChatLibrary
    cache, package = signed
    library = ChatLibrary(tmp_path)
    library.catalog = cache
    cache.install(*package())
    with pytest.raises(ValueError):
        library.catalog_component('demo', 'b'*64, '0.9.2')
    with pytest.raises(ValueError):
        library.catalog_component('demo', 'a'*64, '0.9.1')
    c = library.catalog_component('demo', 'a'*64, '0.9.2')
    assert c['filename'] == 'demo.gguf'
    assert c['license'] == 'Apache-2.0'
    cache.install(*package(2, sha256='b'*64))
    with pytest.raises(ValueError):
        library.catalog_component('demo', 'a'*64, '0.9.2')


def test_revoked_key(signed, monkeypatch):
    import hashlib
    from backend import update_bundle
    cache, package = signed
    monkeypatch.setattr(update_bundle, 'REVOKED', (hashlib.sha256(cache.key.public_bytes_raw()).hexdigest(),))
    with pytest.raises(ValueError):
        cache.install(*package())


def test_catalog_install_deduplicates_by_hash(signed, tmp_path):
    from backend.chat_library import ChatLibrary
    import hashlib
    cache, package = signed
    library = ChatLibrary(tmp_path)
    library.catalog = cache
    model = tmp_path / "renamed.gguf"
    model.write_bytes(b"GGUF" + bytes(119))
    digest = hashlib.sha256(model.read_bytes()).hexdigest()
    cache.install(*package(sha256=digest))
    component = library.catalog_component("demo", digest, "0.9.2")
    assert library.install([tmp_path], None, component=component) == dict(
        reused=True, path=str(model)
    )
    assert not library.root.exists()


def test_catalog_api_requires_confirmation(client):
    assert client.get('/api/chat-model/catalog').json() is None
    for action in ['refresh', 'install?model_id=demo&sha256=' + 'a'*64]:
        response = client.post('/api/chat-model/catalog/' + action)
        assert response.status_code in (400, 403)
        assert 'Confirme' in response.text


def test_official_catalog_offline_integrity(tmp_path):
    directory = Path(__file__).resolve().parents[1] / "catalog"
    raw = (directory / "chat.json").read_bytes()
    signature = (directory / "chat.sig").read_bytes()
    cache = CatalogCache(tmp_path)
    cache.install(raw, signature)
    saved = cache.read()
    assert saved.models
    with pytest.raises(ValueError):
        cache.install(raw + b" ", signature)
    assert CatalogCache(tmp_path).read() == saved


@pytest.mark.parametrize("repo", [
    "ibm-granite/granite-4.2-3b-GGUF",
    "openbmb/MiniCPM5-2B-GGUF",
    "LiquidAI/LFM2.5-1.2B-Instruct-GGUF",
    "bartowski/Qwen_Qwen3.5-2B-GGUF",
])
def test_new_sources_are_exact_repositories(signed, repo):
    cache, package = signed
    assert cache.install(*package(repository=repo)).models[0].repository == repo
    for other in (repo+"-other", repo.split("/")[0]+"/Other", repo+"/extra"):
        with pytest.raises(ValueError):
            cache.install(*package(version=2, repository=other))
    assert cache.read().version == 1


def test_candidate_catalog_offline_only(signed):
    cache, _ = signed
    root = Path(__file__).resolve().parents[1] / "catalog"
    raw = (root / "chat-v2.json").read_bytes()
    # A development key signs only this test copy, never the shipped catalog.
    private = Ed25519PrivateKey.generate()
    preview = CatalogCache(cache.path.parent / "preview", private.public_key().public_bytes_raw())
    preview.path.parent.mkdir()
    catalog = preview.install(raw, base64.b64encode(private.sign(raw)))
    assert catalog.version == 2
    assert len(catalog.models) >= 8
    original = json.loads((root / "chat.json").read_bytes())
    assert json.loads(raw)["models"][:len(original["models"])] == original["models"]
    assert all(m.min_engine == "0.9.4" for m in catalog.models[2:])
    with pytest.raises(ValueError):
        CatalogCache(cache.path.parent).install(raw, base64.b64encode(private.sign(raw)))
    with pytest.raises(ValueError):
        preview.install(raw+b" ", base64.b64encode(private.sign(raw)))


@pytest.mark.parametrize("current,expected", [("0.9.3", "chat"), ("0.9.4", "chat-v2"), ("0.10.0", "chat-v2")])
def test_catalog_channel_by_client_version(signed, current, expected):
    import httpx
    from backend.model_catalog import refresh
    cache, package = signed
    raw, sig = package(1 if expected == "chat" else 2)
    paths = []

    def serve(request):
        paths.append(request.url.path.split("/")[-1])
        return httpx.Response(200, content=sig if paths[-1].endswith(".sig") else raw)

    with httpx.Client(transport=httpx.MockTransport(serve)) as client:
        refresh(cache, client, confirmed=True, current=current)
    assert paths == [expected + ".json", expected + ".sig"]


def test_v2_bad_signature_never_downgrades_to_legacy(signed):
    import httpx
    from backend.model_catalog import refresh
    cache, package = signed
    cache.install(*package(1))
    paths = []

    def serve(request):
        paths.append(request.url.path.split("/")[-1])
        return httpx.Response(200, content=package(2)[0] if len(paths)==1 else b"!"*88)

    with httpx.Client(transport=httpx.MockTransport(serve)) as client:
        with pytest.raises(ValueError):
            refresh(cache, client, confirmed=True, current="0.9.4")
    assert paths == ["chat-v2.json", "chat-v2.sig"]
    assert cache.read().version == 1
