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
