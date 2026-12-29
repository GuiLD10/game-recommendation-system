import pandas as pd
import pytest

from scripts import evaluate as ev


def reviews(*rows):
    return pd.DataFrame(rows, columns=["user_id", "app_id", "is_recommended"])


@pytest.fixture
def many_reviews():
    """Usuário 1 é elegível; ao 2 faltam avaliações e ao 3 faltam positivas."""
    return reviews(
        *[(1, gid, gid <= 10) for gid in range(1, 13)],
        *[(2, gid, True) for gid in range(1, ev.MIN_REVIEWS)],
        *[(3, gid, gid < ev.MIN_POSITIVES) for gid in range(1, 13)],
    )


def test_leitura_descarta_jogos_fora_do_catalogo(tmp_path, monkeypatch):
    monkeypatch.setattr(ev, "CHUNK_SIZE", 2)  # força a leitura em mais de uma parte
    path = tmp_path / "recommendations.csv"
    path.write_text("app_id,helpful,is_recommended,user_id\n"
                    "1,0,true,7\n99,0,true,7\n2,0,false,8\n", encoding="utf-8")
    df = ev.load_reviews(path, {1, 2})
    assert df[["app_id", "user_id", "is_recommended"]].values.tolist() == [
        [1, 7, True], [2, 8, False]]
    assert df.index.is_unique  # split() remove os escondidos pelo índice


def test_esconde_20_por_cento_das_positivas_de_quem_e_elegivel(many_reviews):
    train, hidden = ev.split(many_reviews)
    assert set(hidden["user_id"]) == {1}
    assert len(hidden) == 2
    assert hidden["is_recommended"].all()


def test_escondidos_nao_ficam_no_treino(many_reviews):
    train, hidden = ev.split(many_reviews)
    assert not set(train.index) & set(hidden.index)
    assert len(train) + len(hidden) == len(many_reviews)


def test_divisao_e_reproduzivel(many_reviews):
    pd.testing.assert_frame_equal(ev.split(many_reviews)[1], ev.split(many_reviews)[1])


def test_sem_usuarios_elegiveis():
    with pytest.raises(ValueError, match="Nenhum usuário"):
        ev.split(reviews((1, 1, True)))


def test_metricas():
    train = reviews((1, 1, True), (2, 1, False))
    hidden = reviews((1, 2, True), (1, 3, True), (2, 4, True))
    received = []

    def method(ratings):
        received.append(ratings)
        return [2, 5]  # acerta 1 de 2 para o usuário 1 e nada para o 2

    row = ev.evaluate({"M": method}, train, hidden, catalog_size=8).loc["M"]
    assert received == [{1: 5}, {1: 1}]
    assert row.to_dict() == pytest.approx({
        "Precision@10": 0.05, "Recall@10": 0.25, "HitRate@10": 0.5, "Cobertura": 0.25})


def test_nenhum_metodo_recomenda_o_que_ja_foi_avaliado(games):
    train = reviews(*[(9, gid, True) for gid in range(1, 7)])
    for name, method in ev.build_methods(games, train).items():
        assert set(method({1: 5, 4: 1})) == {2, 3, 5, 6}, name


def test_populares_seguem_o_treino(games):
    train = reviews((1, 3, True), (2, 3, True), (3, 2, True), (1, 5, False))
    assert ev.build_methods(games, train)["Populares"]({}) == [3, 2]
