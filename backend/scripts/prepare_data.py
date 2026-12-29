"""Transforma o games.csv bruto em um catálogo enxuto: data/catalog.json

Uso (dentro de backend/): python -m scripts.prepare_data
"""
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
RAW_PATH = DATA_DIR / "games.csv"
CATALOG_PATH = DATA_DIR / "catalog.json"

MIN_REVIEWS = 500
MAX_GAMES = 10_000
# Não inclua "Nudity" aqui: jogos conhecidos, como The Witcher 3, usam essa tag.
BLOCKED_TAGS = {"Hentai", "NSFW"}
NON_GAME_GENRES = {"Utilities", "Video Production", "Audio Production",
                   "Design & Illustration", "Software Training"}

COLUMNS = {
    "AppID": "id",
    "Name": "name",
    "Release date": "release_date",
    "About the game": "description",
    "Header image": "image_url",
    "Positive": "positive",
    "Negative": "negative",
    "Genres": "genres",
    "Tags": "tags",
}

OUTPUT_COLUMNS = ["id", "name", "year", "description", "image_url",
                  "positive", "negative", "genres", "tags"]


_SYMBOLS = str.maketrans("", "", "™®©")


def normalize(name: str) -> str:
    """Minúsculas e sem ™/®/©, para "Dark Souls III" achar "DARK SOULS™ III"."""
    return " ".join(name.translate(_SYMBOLS).lower().split())


def split(value) -> list[str]:
    if not isinstance(value, str):
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns=COLUMNS)

    # Se o CSV vier com as colunas deslocadas, é melhor falhar aqui.
    if not df["image_url"].dropna().astype(str).str.startswith("http").mean() > 0.9:
        raise ValueError("Colunas desalinhadas: confira o cabeçalho do CSV.")

    df = df.dropna(subset=["id", "name", "tags"]).drop_duplicates("id").copy()
    df["id"] = df["id"].astype(int)
    df["tags"] = df["tags"].map(split)
    df["genres"] = df["genres"].map(split)
    for col in ("positive", "negative"):
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)
    df["reviews"] = df["positive"] + df["negative"]
    year = df["release_date"].astype(str).str.extract(r"(\d{4})")[0]
    df["year"] = pd.to_numeric(year, errors="coerce").astype("Int64")
    df["description"] = df["description"].fillna("").astype(str).str.slice(0, 1500)
    df["image_url"] = df["image_url"].fillna("")

    keep = (
        (df["reviews"] >= MIN_REVIEWS)
        & df["tags"].map(lambda t: len(t) >= 3 and not BLOCKED_TAGS & set(t))
        & df["genres"].map(lambda g: not NON_GAME_GENRES & set(g))
    )
    df = df[keep].sort_values("reviews", ascending=False)

    # A Steam repete alguns jogos com outro id: fica o mais avaliado. O ano entra na
    # comparação porque jogos diferentes podem ter o mesmo nome.
    repeated = df.assign(key=df["name"].map(normalize)).duplicated(["key", "year"])
    df = df[~repeated].head(MAX_GAMES)
    return df[OUTPUT_COLUMNS].reset_index(drop=True)


def main() -> None:
    if not RAW_PATH.exists():
        raise SystemExit(f"Arquivo não encontrado: {RAW_PATH}. Baixe o games.csv primeiro.")
    raw = pd.read_csv(RAW_PATH, usecols=list(COLUMNS))
    catalog = prepare(raw)
    catalog.to_json(CATALOG_PATH, orient="records", force_ascii=False)
    print(f"{len(raw)} jogos no arquivo, {len(catalog)} no catálogo")


if __name__ == "__main__":
    main()
