"""API do sistema de recomendação de jogos.

Uso (dentro de backend/): uvicorn app.main:app --reload
"""
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy import String, cast, func, select
from sqlalchemy.exc import DataError, IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.auth import COOKIE, current_user, passwords, start_session
from app.db import Base, SessionLocal, engine, get_db
from app.models import Game, Review, User
from app.recommender import Recommender

PAGE_SIZE = 24


def load_recommender() -> Recommender | None:
    with SessionLocal() as db:
        games = [
            {"id": g.id, "name": g.name, "tags": g.tags,
             "genres": g.genres, "positive": g.positive}
            for g in db.scalars(select(Game))
        ]
    return Recommender(games) if games else None


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)
    # O modelo é montado uma vez, na subida. Reinicie a API se mudar o catálogo.
    app.state.recommender = load_recommender()
    yield


app = FastAPI(title="Recomendação de Jogos", lifespan=lifespan)


@app.exception_handler(DataError)
def invalid_data(request: Request, exc: DataError):
    """Valores que o PostgreSQL recusa (id fora do intervalo, caractere nulo no texto)."""
    return JSONResponse({"detail": "Valor inválido"}, status_code=422)


@app.exception_handler(UnicodeEncodeError)
def invalid_text(request: Request, exc: UnicodeEncodeError):
    """Texto que não existe em UTF-8 (ex.: U+D800) e passou pela validação, como no login."""
    return JSONResponse({"detail": "Texto com caractere inválido"}, status_code=422)


@app.exception_handler(RequestValidationError)
def invalid_request(request: Request, exc: RequestValidationError):
    """Igual ao padrão do FastAPI, mas sem devolver o valor enviado.

    Ele pode ser a senha ou um texto que não existe em UTF-8, que quebraria a resposta.
    """
    errors = [{key: error[key] for key in ("type", "loc", "msg")} for error in exc.errors()]
    return JSONResponse({"detail": errors}, status_code=422)


def get_recommender(request: Request) -> Recommender:
    if request.app.state.recommender is None:
        raise HTTPException(503, "Catálogo vazio: rode scripts.seed_db e reinicie a API")
    return request.app.state.recommender


class RegisterIn(BaseModel):
    username: str = Field(pattern=r"^[a-z0-9_]{3,30}$")
    password: str = Field(min_length=8, max_length=128)


class LoginIn(BaseModel):
    username: str
    password: str


class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    text: str = Field("", max_length=2000)


def card(game: Game) -> dict:
    return {"id": game.id, "name": game.name, "year": game.year,
            "image_url": game.image_url, "genres": game.genres}


def cards(db: Session, ids: list[int]) -> dict[int, dict]:
    return {g.id: card(g) for g in db.scalars(select(Game).where(Game.id.in_(ids)))}


def find_game(db: Session, game_id: int) -> Game:
    game = db.get(Game, game_id)
    if game is None:
        raise HTTPException(404, "Jogo não encontrado")
    return game


def find_review(db: Session, user_id: int, game_id: int) -> Review | None:
    return db.scalar(select(Review).filter_by(user_id=user_id, game_id=game_id))


# ---------- conta ----------

@app.post("/auth/register", status_code=201, tags=["conta"])
def register(data: RegisterIn, response: Response, db: Session = Depends(get_db)):
    user = User(username=data.username, password_hash=passwords.hash(data.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        raise HTTPException(409, "Esse nome de usuário já existe")
    start_session(response, user)
    return {"username": user.username}


@app.post("/auth/login", tags=["conta"])
def login(data: LoginIn, response: Response, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == data.username))
    if user is None or not passwords.verify(data.password, user.password_hash):
        raise HTTPException(401, "Usuário ou senha incorretos")
    start_session(response, user)
    return {"username": user.username}


@app.post("/auth/logout", status_code=204, tags=["conta"])
def logout(response: Response):
    response.delete_cookie(COOKIE)


@app.get("/me", tags=["conta"])
def me(user: User = Depends(current_user)):
    return {"username": user.username}


# ---------- jogos ----------

@app.get("/games", tags=["jogos"])
def list_games(search: str = "", genre: str = "", page: int = Query(1, ge=1),
               db: Session = Depends(get_db)):
    query = select(Game)
    if search:
        query = query.where(Game.name.icontains(search, autoescape=True))
    if genre:
        # genres é uma lista em JSON; as aspas evitam casar só um pedaço do nome.
        query = query.where(cast(Game.genres, String).contains(f'"{genre}"', autoescape=True))
    total = db.scalar(select(func.count()).select_from(query.subquery()))
    query = (query.order_by(Game.positive.desc(), Game.id)
             .offset((page - 1) * PAGE_SIZE).limit(PAGE_SIZE))
    return {"total": total, "page_size": PAGE_SIZE,
            "items": [card(g) for g in db.scalars(query)]}


@app.get("/games/{game_id}", tags=["jogos"])
def get_game(game_id: int, db: Session = Depends(get_db)):
    game = find_game(db, game_id)
    average, count = db.execute(
        select(func.avg(Review.rating), func.count()).where(Review.game_id == game_id)
    ).one()
    reviews = db.scalars(
        select(Review).where(Review.game_id == game_id)
        .options(joinedload(Review.user)).order_by(Review.updated_at.desc()).limit(20))
    return {
        **card(game), "description": game.description, "tags": game.tags,
        "average": round(float(average), 1) if count else None, "count": count,
        "reviews": [{"username": r.user.username, "rating": r.rating, "text": r.text}
                    for r in reviews],
    }


@app.get("/games/{game_id}/similar", tags=["jogos"])
def similar_games(game_id: int, db: Session = Depends(get_db),
                  recommender: Recommender = Depends(get_recommender)):
    if game_id not in recommender.index:
        raise HTTPException(404, "Jogo não encontrado")
    ids = recommender.similar(game_id)
    found = cards(db, ids)
    return [found[i] for i in ids if i in found]


@app.put("/games/{game_id}/review", tags=["reviews"])
def save_review(game_id: int, data: ReviewIn, user: User = Depends(current_user),
                db: Session = Depends(get_db)):
    find_game(db, game_id)
    user_id = user.id
    review = find_review(db, user_id, game_id)
    if review is None:
        review = Review(user_id=user_id, game_id=game_id, rating=data.rating, text=data.text)
        db.add(review)
        try:
            db.commit()
            return data
        except IntegrityError:
            # Outro envio simultâneo (ex.: clique duplo) criou a review antes: atualiza.
            db.rollback()
            review = find_review(db, user_id, game_id)
            if review is None:
                raise HTTPException(409, "Não foi possível salvar, tente de novo")
    review.rating, review.text = data.rating, data.text
    db.commit()
    return data


@app.delete("/games/{game_id}/review", status_code=204, tags=["reviews"])
def delete_review(game_id: int, user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    review = find_review(db, user.id, game_id)
    if review is not None:
        db.delete(review)
        db.commit()


# ---------- perfil e recomendações ----------

@app.get("/users/{username}", tags=["perfil"])
def profile(username: str, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        raise HTTPException(404, "Usuário não encontrado")
    reviews = db.scalars(
        select(Review).where(Review.user_id == user.id)
        .options(joinedload(Review.game)).order_by(Review.updated_at.desc()))
    return {"username": user.username,
            "reviews": [{"game": card(r.game), "rating": r.rating, "text": r.text}
                        for r in reviews]}


@app.get("/recommendations", tags=["perfil"])
def recommendations(user: User = Depends(current_user), db: Session = Depends(get_db),
                    recommender: Recommender = Depends(get_recommender)):
    rows = db.execute(select(Review.game_id, Review.rating).where(Review.user_id == user.id))
    ratings = {game_id: rating for game_id, rating in rows}
    recs = recommender.recommend(ratings)
    found = cards(db, [r["id"] for r in recs])
    return {"total_ratings": len(ratings),
            "items": [{**found[r["id"]], "because": r["because"]}
                      for r in recs if r["id"] in found]}
