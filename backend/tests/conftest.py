import os
from pathlib import Path

DB_PATH = Path('/tmp/promzakaz_test.db')
if DB_PATH.exists():
    DB_PATH.unlink()

os.environ['DATABASE_URL'] = f'sqlite:///{DB_PATH}'
os.environ['TOKEN_SECRET'] = 'test-secret'

from fastapi.testclient import TestClient  # noqa: E402
import pytest  # noqa: E402

from app.main import app  # noqa: E402
from app.seed import seed_database  # noqa: E402


@pytest.fixture(scope='session', autouse=True)
def seeded_database():
    seed_database(reset=True)
    yield
    if DB_PATH.exists():
        DB_PATH.unlink()


@pytest.fixture(scope='session')
def client(seeded_database):
    return TestClient(app)


@pytest.fixture(scope='session')
def manager_headers(client):
    response = client.post('/api/auth/login', json={'login': 'manager', 'password': 'demo'})
    assert response.status_code == 200
    token = response.json()['access_token']
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture(scope='session')
def master_headers(client):
    response = client.post('/api/auth/login', json={'login': 'master', 'password': 'demo'})
    assert response.status_code == 200
    token = response.json()['access_token']
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture(scope='session')
def admin_headers(client):
    response = client.post('/api/auth/login', json={'login': 'admin', 'password': 'demo'})
    assert response.status_code == 200
    token = response.json()['access_token']
    return {'Authorization': f'Bearer {token}'}
