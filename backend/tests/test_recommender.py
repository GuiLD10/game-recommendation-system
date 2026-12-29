import pytest

from app.recommender import Recommender


def ids(recs):
    return [r["id"] for r in recs]


def test_recomenda_jogos_do_mesmo_tipo(games):
    recs = Recommender(games).recommend({1: 5}, k=2)
    assert set(ids(recs)) == {2, 3}
    assert {r["because"] for r in recs} == {"Caverna A"}


def test_motivo_e_o_jogo_que_mais_contribuiu(games):
    recs = Recommender(games).recommend({1: 5, 4: 5}, k=3)
    assert {r["id"]: r["because"] for r in recs} == {
        2: "Caverna A", 3: "Caverna A", 5: "Corrida A"}


def test_nao_recomenda_o_que_ja_foi_avaliado(games):
    recs = Recommender(games).recommend({1: 5, 2: 4}, k=10)
    assert set(ids(recs)) == {3, 4, 5, 6}


def test_nota_baixa_afasta_o_genero(games):
    recs = Recommender(games).recommend({1: 5, 4: 1}, k=10)
    assert ids(recs)[-1] == 5


@pytest.mark.parametrize("ratings, expected", [
    ({}, [6, 1]),
    ({6: 3}, [1, 4]),
    ({6: 1}, [1, 4]),
    ({999: 5}, [6, 1]),  # jogo que saiu do catálogo
])
def test_sem_nota_positiva_usa_populares(games, ratings, expected):
    recs = Recommender(games).recommend(ratings, k=2)
    assert ids(recs) == expected
    assert all(r["because"] is None for r in recs)


def test_similares_nao_incluem_o_proprio_jogo(games):
    assert set(Recommender(games).similar(1, k=2)) == {2, 3}


def test_catalogo_vazio():
    with pytest.raises(ValueError):
        Recommender([])


def test_notas_ruins_nao_anulam_a_boa(games):
    # Dois parecidos com nota 1 pesam mais que uma nota 4, mas o gosto continua valendo.
    extra = {"id": 7, "name": "Caverna D", "genres": ["Indie"], "positive": 50,
             "tags": ["Metroidvania", "2D", "Difficult"]}
    recs = Recommender([*games, extra]).recommend({1: 4, 2: 1, 3: 1}, k=4)
    assert ids(recs)[0] == 7
    assert recs[0]["score"] > 0.5
