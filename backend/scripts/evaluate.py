"""Compara o KNN com duas referências simples (populares e aleatório) e com variações dele.

Esconde 20% dos jogos que cada pessoa recomendou, gera 10 recomendações com o
restante e confere quantos dos escondidos apareceram.

Uso (dentro de backend/): python -m scripts.evaluate
"""
import json
from collections.abc import Callable
from itertools import islice
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from app.recommender import NEUTRAL_RATING, Recommender

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
CATALOG_PATH = DATA_DIR / "catalog.json"
REVIEWS_PATH = DATA_DIR / "recommendations.csv"

K = 10
N_USERS = 2_000
MIN_REVIEWS = 10
MIN_POSITIVES = 5
HIDDEN_FRACTION = 0.2
SEED = 42
CHUNK_SIZE = 5_000_000
N_JOBS = 4  # métodos avaliados ao mesmo tempo

DTYPES = {"app_id": "int32", "user_id": "int32", "is_recommended": "bool"}

# Recebe {id do jogo: nota} e devolve os ids recomendados.
Method = Callable[[dict[int, int]], list[int]]


def load_reviews(path: Path, valid_ids: set[int]) -> pd.DataFrame:
    """Lê em partes: o arquivo tem 41 milhões de linhas e nem todas interessam."""
    with pd.read_csv(path, usecols=list(DTYPES), dtype=DTYPES, chunksize=CHUNK_SIZE) as chunks:
        parts = [chunk[chunk["app_id"].isin(valid_ids)] for chunk in chunks]
    return pd.concat(parts, ignore_index=True)


def split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sorteia usuários e esconde parte dos jogos que cada um recomendou."""
    counts = df.groupby("user_id")["is_recommended"].agg(["size", "sum"])
    eligible = counts[(counts["size"] >= MIN_REVIEWS) & (counts["sum"] >= MIN_POSITIVES)].index
    if eligible.empty:
        raise ValueError("Nenhum usuário tem avaliações suficientes.")
    rng = np.random.default_rng(SEED)
    users = rng.choice(eligible, min(N_USERS, len(eligible)), replace=False)
    positives = df[df["user_id"].isin(users) & df["is_recommended"]]
    hidden = positives.groupby("user_id").sample(frac=HIDDEN_FRACTION, random_state=SEED)
    return df.drop(hidden.index), hidden


def build_methods(games: list[dict], train: pd.DataFrame) -> dict[str, Method]:
    engine = Recommender(games)
    only_tags = Recommender([{**g, "genres": []} for g in games])
    only_genres = Recommender([{**g, "tags": []} for g in games])
    # Popularidade medida só no treino, para não vazar a resposta.
    by_popularity = train.loc[train["is_recommended"], "app_id"].value_counts().index.tolist()
    rng = np.random.default_rng(SEED)

    def knn(model: Recommender) -> Method:
        return lambda ratings: [r["id"] for r in model.recommend(ratings, K)]

    def without_negatives(ratings: dict[int, int]) -> list[int]:
        # Nota neutra em vez de remover: o jogo continua fora das recomendações.
        return knn(engine)({gid: max(r, NEUTRAL_RATING) for gid, r in ratings.items()})

    def popular(ratings: dict[int, int]) -> list[int]:
        return list(islice((gid for gid in by_popularity if gid not in ratings), K))

    def random(ratings: dict[int, int]) -> list[int]:
        unseen = [gid for gid in engine.ids if gid not in ratings]
        return rng.choice(unseen, min(K, len(unseen)), replace=False).tolist()

    return {
        "KNN": knn(engine),
        "Populares": popular,
        "Aleatório": random,
        "KNN só com tags": knn(only_tags),
        "KNN só com gêneros": knn(only_genres),
        "KNN sem notas negativas": without_negatives,
    }


def score(method: Method, cases: list[tuple[dict[int, int], set[int]]],
          catalog_size: int) -> list[float]:
    """Médias de um método. Cada caso traz as notas do usuário e os jogos escondidos."""
    results, shown = [], set()
    for ratings, answer in cases:
        ids = method(ratings)
        hits = len(answer & set(ids))
        results.append((hits / K, hits / len(answer), hits > 0))
        shown.update(ids)
    return [*np.mean(results, axis=0), len(shown) / catalog_size]


def evaluate(methods: dict[str, Method], train: pd.DataFrame, hidden: pd.DataFrame,
             catalog_size: int, n_jobs: int = 1) -> pd.DataFrame:
    answers = hidden.groupby("user_id")["app_id"].agg(set)
    history = train[train["user_id"].isin(answers.index)].groupby("user_id")
    # "Recomendo" vira nota 5 e "não recomendo" vira nota 1.
    cases = [({int(gid): 5 if ok else 1
               for gid, ok in zip(rows["app_id"], rows["is_recommended"])}, answers[user_id])
             for user_id, rows in history]

    scores = Parallel(n_jobs=n_jobs)(
        delayed(score)(method, cases, catalog_size) for method in methods.values())
    return pd.DataFrame(scores, index=list(methods), columns=[
        f"Precision@{K}", f"Recall@{K}", f"HitRate@{K}", "Cobertura"])


def main() -> None:
    if not CATALOG_PATH.exists():
        raise SystemExit("Catálogo não encontrado. Rode antes: python -m scripts.prepare_data")
    if not REVIEWS_PATH.exists():
        raise SystemExit(
            f"Arquivo não encontrado: {REVIEWS_PATH}. Baixe o recommendations.csv primeiro.")
    with CATALOG_PATH.open(encoding="utf-8") as f:
        games = json.load(f)

    reviews = load_reviews(REVIEWS_PATH, {g["id"] for g in games})
    print(f"{len(reviews)} avaliações de {reviews['app_id'].nunique()} "
          f"dos {len(games)} jogos do catálogo")
    train, hidden = split(reviews)
    print(f"{hidden['user_id'].nunique()} usuários avaliados, {len(hidden)} jogos escondidos\n")
    table = evaluate(build_methods(games, train), train, hidden, len(games), N_JOBS)
    print(table.round(4).to_string())


if __name__ == "__main__":
    main()
