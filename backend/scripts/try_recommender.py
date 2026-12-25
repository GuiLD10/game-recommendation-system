"""Uso: python -m scripts.try_recommender "Hollow Knight=5" "Celeste=5" "FIFA=1" """
import json
import sys
from pathlib import Path

from app.recommender import Recommender

CATALOG_PATH = Path(__file__).resolve().parent.parent / "data" / "catalog.json"
_SYMBOLS = str.maketrans("", "", "™®©")


def normalize(name: str) -> str:
    """Minúsculas e sem ™/®/©, para "Dark Souls III" achar "DARK SOULS™ III"."""
    return " ".join(name.translate(_SYMBOLS).lower().split())


def parse_ratings(args: list[str], games: list[dict]) -> dict[int, int]:
    ratings = {}
    for arg in args:
        name, sep, rating = arg.rpartition("=")
        if not sep or not rating.strip().isdigit() or not 1 <= int(rating) <= 5:
            print(f"Ignorado (use \"Nome=1..5\"): {arg}")
            continue
        # O catálogo está ordenado por avaliações, então vale o mais conhecido.
        query = normalize(name)
        game = next((g for g in games if query in normalize(g["name"])), None)
        if game is None:
            print(f"Não encontrei: {name}")
            continue
        ratings[game["id"]] = int(rating)
        print(f"Nota {rating} para {game['name']}")
    return ratings


def main() -> None:
    if not CATALOG_PATH.exists():
        raise SystemExit("Catálogo não encontrado. Rode antes: python -m scripts.prepare_data")
    with CATALOG_PATH.open(encoding="utf-8") as f:
        games = json.load(f)
    engine = Recommender(games)

    ratings = parse_ratings(sys.argv[1:], games)
    print()
    for rec in engine.recommend(ratings, k=10):
        print(f"{engine.names[rec['id']]}  (score {rec['score']}, por causa de {rec['because']})")


if __name__ == "__main__":
    main()
