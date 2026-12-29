import pandas as pd
import pytest

from scripts.prepare_data import MIN_REVIEWS, OUTPUT_COLUMNS, prepare


def row(**changes):
    return {
        "AppID": 1, "Name": "Jogo", "Release date": "Feb 24, 2017",
        "About the game": "Descrição", "Header image": "https://exemplo.com/1.jpg",
        "Positive": MIN_REVIEWS, "Negative": 0,
        "Genres": "Action,Indie", "Tags": "2D,Difficult,Metroidvania", **changes,
    }


def test_converte_as_colunas():
    catalog = prepare(pd.DataFrame([row()]))
    assert list(catalog.columns) == OUTPUT_COLUMNS
    game = catalog.iloc[0]
    assert game["year"] == 2017
    assert game["genres"] == ["Action", "Indie"]
    assert game["tags"] == ["2D", "Difficult", "Metroidvania"]


@pytest.mark.parametrize("changes", [
    {"Positive": MIN_REVIEWS - 1},
    {"Tags": "2D,Difficult"},
    {"Tags": "2D,Difficult,NSFW"},
    {"Tags": None},
    {"Genres": "Utilities"},
], ids=["poucas avaliações", "poucas tags", "tag bloqueada", "sem tags", "não é jogo"])
def test_descarta(changes):
    catalog = prepare(pd.DataFrame([row(), row(AppID=2, **changes)]))
    assert list(catalog["id"]) == [1]


def test_remove_repetidos_e_ordena_por_avaliacoes():
    rows = [row(), row(), row(AppID=2, Name="Outro", Positive=MIN_REVIEWS * 2)]
    assert list(prepare(pd.DataFrame(rows))["id"]) == [2, 1]


def test_falha_com_colunas_desalinhadas():
    with pytest.raises(ValueError, match="desalinhadas"):
        prepare(pd.DataFrame([row(**{"Header image": "Action"})]))


def test_mesmo_nome_e_ano_fica_o_mais_avaliado():
    rows = [
        row(Name="Portal 2"),
        row(AppID=2, Name="PORTAL™  2", Positive=MIN_REVIEWS * 2),
        row(AppID=3, Name="Portal 2", **{"Release date": "Jan 1, 2020"}),  # outro jogo
    ]
    assert list(prepare(pd.DataFrame(rows))["id"]) == [2, 3]
