"""Os testes usam SQLite; no CI, TEST_DATABASE_URL aponta para um PostgreSQL."""
import os
from pathlib import Path

import pytest
from sqlalchemy import make_url

SQLITE_PATH = Path(__file__).resolve().parent.parent / "test.db"

# Precisa vir antes de importar a aplicação. Tem prioridade sobre o backend/.env.
os.environ["DATABASE_URL"] = (
    os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{SQLITE_PATH.as_posix()}")
os.environ["SECRET_KEY"] = "chave-usada-somente-nos-testes-123456"
os.environ["COOKIE_SECURE"] = "false"

# Cada teste apaga todas as tabelas: não pode rodar no banco do projeto.
_url = make_url(os.environ["DATABASE_URL"])
if _url.get_backend_name() != "sqlite" and not (_url.database or "").endswith("_test"):
    pytest.exit("O banco em TEST_DATABASE_URL precisa ter um nome terminado em _test", 1)

from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Game  # noqa: E402

GAMES = [
    (1, "Caverna A", ["Metroidvania", "2D", "Difficult"], 900),
    (2, "Caverna B", ["Metroidvania", "2D", "Atmospheric"], 100),
    (3, "Caverna C", ["Metroidvania", "2D", "Exploration"], 90),
    (4, "Corrida A", ["Racing", "Driving", "Multiplayer"], 800),
    (5, "Corrida B", ["Racing", "Driving", "Arcade"], 80),
    (6, "Fazenda 100%", ["Farming Sim", "Relaxing", "Cute"], 1000),
]


@pytest.fixture
def games():
    return [{"id": i, "name": n, "tags": t, "genres": ["Indie"], "positive": p}
            for i, n, t, p in GAMES]


@pytest.fixture
def empty_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


@pytest.fixture
def client(empty_db, games):
    with SessionLocal() as db:
        db.add_all(Game(**g, year=2020, description="", image_url="", negative=0)
                   for g in games)
        db.commit()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def user(client):
    """Conta criada e com a sessão aberta em `client`."""
    data = {"username": "gui", "password": "senha-de-teste"}
    assert client.post("/auth/register", json=data).status_code == 201
    return data
