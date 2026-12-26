from fastapi.testclient import TestClient

from backend.app import create_app


def test_desktop_protects_bootstrap_and_reads(tmp_path):
    app = create_app(tmp_path)
    app.state.desktop_session = 'a' * 64
    with TestClient(app) as client:
        for path in ['/api/bootstrap', '/api/chats', '/']:
            assert client.get(path).status_code == 403
        client.cookies.set('central_desktop', 'b' * 64)
        assert client.get('/api/bootstrap').status_code == 403
        client.cookies.set('central_desktop', app.state.desktop_session)
        assert client.get('/api/bootstrap').json()['token']
        assert client.post('/api/chats', json={}).status_code == 403
        assert client.get('/api/bootstrap', headers={'origin':'https://example.org'}).status_code == 403


def test_welcome_is_local_dismissible_and_does_not_replace_settings(tmp_path):
    app = create_app(tmp_path)
    app.state.desktop_session = 'a'*64
    with TestClient(app) as client:
        client.cookies.set('central_desktop', app.state.desktop_session)
        initial = client.get('/api/bootstrap').json()
        assert initial['show_welcome'] is True
        assert client.post('/api/welcome/dismiss').status_code == 403
        response = client.post('/api/welcome/dismiss', headers={'X-Central-Token':initial['token']})
        assert response.status_code == 200
        after = client.get('/api/bootstrap').json()
        assert not after['show_welcome']
        assert after['settings'] == initial['settings']
    old = create_app(tmp_path)
    old.state.desktop_session = 'b'*64
    with TestClient(old) as client:
        client.cookies.set('central_desktop', old.state.desktop_session)
        assert client.get('/api/bootstrap').json()['show_welcome'] is False
