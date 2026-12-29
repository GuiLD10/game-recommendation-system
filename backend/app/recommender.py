"""Motor de recomendação baseado em conteúdo (tags e gêneros).

1. Cada jogo vira um vetor TF-IDF: tags raras pesam mais que tags comuns.
2. O perfil do usuário é a soma dos vetores dos jogos avaliados, com peso ``nota - 3``.
   As notas ruins têm um limite, para não anularem as boas.
3. O KNN busca os jogos com maior similaridade de cosseno com esse perfil.
"""
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors

NEUTRAL_RATING = 3
# As notas ruins somam no máximo esta fração do peso das boas. Sem o limite, elas
# anulam o perfil, e a lista vira jogos sem relação com o que a pessoa gostou.
MAX_NEGATIVE_SHARE = 0.5


def tokens(game: dict) -> list[str]:
    """Tags e gêneros sem repetição, cada um como um termo inteiro."""
    return sorted({t.lower() for t in [*game["tags"], *game["genres"]]})


class Recommender:
    def __init__(self, games: list[dict]):
        if not games:
            raise ValueError("O catálogo está vazio.")
        self.ids = [g["id"] for g in games]
        self.names = {g["id"]: g["name"] for g in games}
        self.index = {game_id: i for i, game_id in enumerate(self.ids)}
        self.by_popularity = [
            g["id"] for g in sorted(games, key=lambda g: g["positive"], reverse=True)
        ]
        # analyzer=tokens impede que "Open World" seja quebrado em duas palavras.
        self.matrix = TfidfVectorizer(analyzer=tokens).fit_transform(games)
        self.knn = NearestNeighbors(metric="cosine", algorithm="brute").fit(self.matrix)

    def _nearest(self, vector, k: int, exclude: set[int]) -> list[tuple[int, float]]:
        n = min(k + len(exclude), len(self.ids))
        distances, positions = self.knn.kneighbors(vector, n_neighbors=n)
        found = [
            (self.ids[pos], 1 - float(dist))
            for dist, pos in zip(distances[0], positions[0])
            if self.ids[pos] not in exclude
        ]
        return found[:k]

    def similar(self, game_id: int, k: int = 6) -> list[int]:
        vector = self.matrix[self.index[game_id]]
        return [gid for gid, _ in self._nearest(vector, k, {game_id})]

    def popular(self, k: int, exclude: set[int]) -> list[int]:
        return [gid for gid in self.by_popularity if gid not in exclude][:k]

    def recommend(self, ratings: dict[int, int], k: int = 12) -> list[dict]:
        """ratings = {id do jogo: nota de 1 a 5}"""
        weights = {
            gid: rating - NEUTRAL_RATING
            for gid, rating in ratings.items()
            if gid in self.index
        }
        liked = [gid for gid, w in weights.items() if w > 0]
        seen = set(weights)

        # Sem nenhuma nota positiva não há gosto para seguir: usa os populares.
        if not liked:
            return [{"id": gid, "score": None, "because": None}
                    for gid in self.popular(k, seen)]

        rows = [self.index[gid] for gid in weights]
        w = np.array(list(weights.values()), dtype=float)
        positive, negative = w[w > 0].sum(), -w[w < 0].sum()
        if negative > positive * MAX_NEGATIVE_SHARE:
            w[w < 0] *= positive * MAX_NEGATIVE_SHARE / negative
        profile = csr_matrix(w @ self.matrix[rows])

        return [
            {"id": gid, "score": round(score, 3), "because": self._reason(gid, liked, weights)}
            for gid, score in self._nearest(profile, k, seen)
        ]

    def _reason(self, game_id: int, liked: list[int], weights: dict[int, int]) -> str:
        """Nome do jogo bem avaliado que mais contribuiu para a recomendação."""
        rows = [self.index[gid] for gid in liked]
        similarity = (self.matrix[rows] @ self.matrix[self.index[game_id]].T).toarray().ravel()
        contribution = similarity * np.array([weights[gid] for gid in liked])
        return self.names[liked[int(contribution.argmax())]]
