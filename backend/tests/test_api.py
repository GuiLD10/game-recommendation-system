from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from app import main
from app.auth import ALGORITHM, COOKIE
from app.config import settings
from app.db import engine

# ---------- conta ----------


def test_login_e_logout(client, user):
    assert client.get("/me").json() == {"username": "gui"}
    assert client.post("/auth/logout").status_code == 204
    assert client.get("/me").status_code == 401
    assert client.post("/auth/login", json={**user, "password": "errada"}).status_code == 401
    assert client.post("/auth/login", json=user).status_code == 200
    assert client.get("/me").status_code == 200


def test_cookie_de_sessao_e_protegido(client, user):
    cookie = client.post("/auth/login", json=user).headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie


def test_nao_repete_nome_de_usuario(client, user):
    assert client.post("/auth/register", json=user).status_code == 409


@pytest.mark.parametrize("data", [
    {"username": "ab", "password": "senha-de-teste"},
    {"username": "Maiuscula", "password": "senha-de-teste"},
    {"username": "com espaco", "password": "senha-de-teste"},
    {"username": "valido", "password": "curta"},
])
def test_cadastro_invalido(client, data):
    assert client.post("/auth/register", json=data).status_code == 422


@pytest.mark.parametrize("key, valid_for", [
    ("outra-chave-que-nao-e-a-do-servidor", timedelta(days=1)),
    (settings.secret_key, timedelta(seconds=-1)),
], ids=["assinatura falsa", "expirado"])
def test_recusa_token_invalido(client, user, key, valid_for):
    payload = {"sub": "1", "exp": datetime.now(timezone.utc) + valid_for}
    client.cookies.clear()
    client.cookies.set(COOKIE, jwt.encode(payload, key, algorithm=ALGORITHM))
    assert client.get("/me").status_code == 401


@pytest.mark.parametrize("method, path", [
    ("GET", "/me"),
    ("GET", "/recommendations"),
    ("PUT", "/games/1/review"),
    ("DELETE", "/games/1/review"),
])
def test_exige_login(client, method, path):
    body = {"rating": 5} if method == "PUT" else None
    assert client.request(method, path, json=body).status_code == 401


# ---------- jogos ----------


@pytest.mark.parametrize("params, total", [
    ({}, 6),
    ({"search": "corrida"}, 2),
    ({"search": "%"}, 1),  # caractere comum, não curinga do LIKE
    ({"genre": "Indie"}, 6),
    ({"genre": "Ind"}, 0),
    ({"genre": "RPG"}, 0),
    ({"search": "caverna", "genre": "Indie"}, 3),
])
def test_busca_e_filtro(client, params, total):
    assert client.get("/games", params=params).json()["total"] == total


def test_paginacao(client, monkeypatch):
    monkeypatch.setattr(main, "PAGE_SIZE", 4)
    pages = [client.get("/games", params={"page": n}).json()["items"] for n in (1, 2, 3)]
    assert [[g["id"] for g in page] for page in pages] == [[6, 1, 4, 2], [3, 5], []]
    assert client.get("/games", params={"page": 0}).status_code == 422


def test_jogos_parecidos(client):
    assert {g["id"] for g in client.get("/games/1/similar").json()[:2]} == {2, 3}


@pytest.mark.parametrize("path", ["/games/999", "/games/999/similar", "/users/ninguem"])
def test_nao_encontrado(client, path):
    assert client.get(path).status_code == 404


def test_catalogo_vazio_responde_503(empty_db):
    with TestClient(main.app) as client:
        assert client.get("/games").json()["total"] == 0
        assert client.get("/games/1/similar").status_code == 503


# ---------- reviews, perfil e recomendações ----------


def test_avaliar_muda_as_recomendacoes(client, user):
    before = client.get("/recommendations").json()
    assert before["total_ratings"] == 0
    assert before["items"][0]["because"] is None

    assert client.put("/games/1/review", json={"rating": 5}).status_code == 200

    after = client.get("/recommendations").json()
    assert after["total_ratings"] == 1
    assert {g["id"] for g in after["items"][:2]} == {2, 3}
    assert after["items"][0]["because"] == "Caverna A"


def test_avaliar_de_novo_atualiza_a_nota(client, user):
    client.put("/games/1/review", json={"rating": 5, "text": "antes"})
    client.put("/games/1/review", json={"rating": 2, "text": "depois"})
    game = client.get("/games/1").json()
    assert (game["count"], game["average"]) == (1, 2.0)
    assert game["reviews"] == [{"username": "gui", "rating": 2, "text": "depois"}]


def test_envio_simultaneo_atualiza_em_vez_de_falhar(client, user, monkeypatch):
    client.put("/games/1/review", json={"rating": 5})
    find_review, calls = main.find_review, []

    def misses_first_time(*args):
        calls.append(args)
        return None if len(calls) == 1 else find_review(*args)

    # Como se o outro envio tivesse gravado logo depois da primeira consulta.
    monkeypatch.setattr(main, "find_review", misses_first_time)
    assert client.put("/games/1/review", json={"rating": 3}).status_code == 200
    game = client.get("/games/1").json()
    assert (game["count"], game["average"]) == (1, 3.0)


def test_media_e_dono_da_review(client, user):
    client.put("/games/1/review", json={"rating": 5})
    client.post("/auth/register", json={**user, "username": "ana"})
    client.put("/games/1/review", json={"rating": 2})
    assert client.get("/games/1").json()["average"] == 3.5

    client.delete("/games/1/review")  # apaga só a da ana
    assert [r["username"] for r in client.get("/games/1").json()["reviews"]] == ["gui"]


def test_apagar_review(client, user):
    client.put("/games/1/review", json={"rating": 5})
    assert client.delete("/games/1/review").status_code == 204
    assert client.delete("/games/1/review").status_code == 204  # repetir não é erro
    game = client.get("/games/1").json()
    assert (game["count"], game["average"], game["reviews"]) == (0, None, [])


@pytest.mark.parametrize("game_id, body, status", [
    (1, {"rating": 0}, 422),
    (1, {"rating": 6}, 422),
    (1, {"rating": 5, "text": "a" * 2001}, 422),
    (999, {"rating": 5}, 404),
])
def test_review_invalida(client, user, game_id, body, status):
    assert client.put(f"/games/{game_id}/review", json=body).status_code == status


def test_perfil_publico(client, user):
    client.put("/games/1/review", json={"rating": 4, "text": "bom"})
    client.post("/auth/logout")
    profile = client.get("/users/gui").json()
    assert set(profile) == {"username", "reviews"}  # nada de senha ou id
    [review] = profile["reviews"]
    assert (review["game"]["name"], review["rating"], review["text"]) == ("Caverna A", 4, "bom")


@pytest.mark.skipif(engine.dialect.name == "sqlite", reason="o SQLite aceita esses valores")
def test_valor_recusado_pelo_postgres_responde_422(client, user):
    assert client.get("/games/99999999999").status_code == 422
    body = {"rating": 5, "text": "a\0b"}
    assert client.put("/games/1/review", json=body).status_code == 422


def test_texto_que_nao_existe_em_utf8_responde_422(client, user):
    headers = {"Content-Type": "application/json"}
    for method, path, body in [
        ("PUT", "/games/1/review", rb'{"rating": 5, "text": "\ud800"}'),
        ("POST", "/auth/register", rb'{"username": "ana", "password": "\ud800-senha-de-teste"}'),
        ("POST", "/auth/register", rb'{"username": "\ud800", "password": "senha-de-teste"}'),
        ("POST", "/auth/login", rb'{"username": "gui", "password": "\ud800"}'),
    ]:
        assert client.request(method, path, content=body, headers=headers).status_code == 422


def test_erro_de_validacao_nao_devolve_a_senha(client):
    res = client.post("/auth/register", json={"username": "ana", "password": "curta"})
    assert res.status_code == 422
    assert res.json()["detail"][0]["loc"] == ["body", "password"]
    assert "curta" not in res.text
