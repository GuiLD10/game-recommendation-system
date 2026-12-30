# Sistema de Recomendação de Jogos

[![CI](https://github.com/GuiLD10/game-recommendation-system/actions/workflows/ci.yml/badge.svg)](https://github.com/GuiLD10/game-recommendation-system/actions/workflows/ci.yml)

Site no estilo Letterboxd/MyAnimeList para jogos: o usuário cria um perfil, avalia jogos de 1 a 5 estrelas e recebe recomendações de jogos parecidos com os que gostou.

> **Em desenvolvimento.** O site e a API já funcionam no ambiente local; ainda não há versão publicada.

## Funcionalidades

**Disponíveis**

- Cadastro, login e logout
- Catálogo com busca por nome, filtro por gênero e paginação
- Avaliação de jogos com nota de 1 a 5 e texto, que pode ser editada ou apagada
- Recomendações personalizadas, com o motivo de cada uma
- Jogos parecidos e perfil público
- Site responsivo, com tema claro e escuro conforme o sistema
- Avaliação da qualidade das recomendações com dados reais da Steam

**Planejadas**

- Deploy

## Tecnologias

| Camada | Tecnologia | Situação |
|---|---|---|
| API | FastAPI, SQLAlchemy | Pronta |
| Recomendação | scikit-learn (TF-IDF + KNN) | Pronta |
| Banco | PostgreSQL 17 | Pronto |
| Interface | Next.js 16, React 19, TypeScript, Tailwind CSS 4 | Pronta |
| Testes e CI | Pytest, GitHub Actions | Prontos |
| Infra | Docker Compose | Pronta |

## Como a recomendação funciona

1. Cada jogo vira um vetor TF-IDF com suas tags e gêneros: tags raras pesam mais que as comuns.
2. O perfil do usuário é a soma dos vetores dos jogos avaliados, com peso `nota - 3`. Notas 4 e 5 aproximam jogos parecidos, 1 e 2 afastam e 3 é neutra. As notas baixas somam no máximo metade do peso das altas, para não anularem o gosto da pessoa.
3. O KNN busca os jogos com maior similaridade de cosseno com esse perfil, sem repetir os já avaliados.
4. Cada recomendação informa qual jogo avaliado a motivou. Sem nenhuma nota positiva, a lista traz os jogos mais populares.

## Avaliação do modelo

O script `evaluate.py` usa avaliações reais da Steam. Ele sorteia 2.000 usuários com ao menos 10 avaliações (5 positivas), esconde 20% dos jogos que cada um recomendou, gera 10 recomendações com o restante e confere quantos dos escondidos apareceram. "Recomendo" vira nota 5 e "não recomendo" vira nota 1.

| Método | Precision@10 | Recall@10 | HitRate@10 | Cobertura |
|---|---|---|---|---|
| **KNN (usado no site)** | 1,18% | 3,49% | 10,35% | 34,79% |
| Populares | 1,09% | 3,41% | 9,95% | 0,20% |
| Aleatório | 0,05% | 0,16% | 0,55% | 86,80% |
| KNN só com tags | 1,16% | 3,43% | 10,25% | 34,36% |
| KNN só com gêneros | 0,16% | 0,51% | 1,55% | 53,63% |
| KNN sem notas negativas | 1,21% | 3,66% | 11,00% | 28,06% |

- **Precision:** das 10 recomendações, quantas acertaram. **Recall:** dos jogos escondidos, quantos foram achados. **HitRate:** usuários com ao menos um acerto. **Cobertura:** parte do catálogo que chega a ser recomendada.
- **O KNN acerta cerca de 20 vezes mais que o acaso e empata com os populares**, uma referência difícil de bater, já que muita gente joga os mesmos títulos. A vantagem está na variedade: ele mostra 35% do catálogo, enquanto os populares repetem 20 jogos para quase todos.
- **O sinal vem das tags:** sem os gêneros, o resultado quase não muda; só com eles, despenca.
- **Ignorar as notas negativas** muda pouco os acertos e reduz a variedade.

Os números absolutos são baixos porque só conta como acerto o jogo exato que foi escondido, entre 9.855. Além disso, 2.077 jogos do catálogo não têm avaliações nesse dataset e nunca contam como acerto. Diferenças pequenas entre as linhas podem ser só efeito do sorteio de usuários.

## Como rodar

Siga os passos na ordem. Com o Docker, dá para trocar os passos 4 a 6 por [três comandos](#tudo-com-docker).

Requisitos: Python 3.11 ou mais novo, Node.js 22 ou mais novo, Git e Docker (ou um PostgreSQL próprio).

**1. Instale as dependências**

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate         # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

Os próximos comandos rodam dentro de `backend/`, com o ambiente ativado.

**2. Crie o arquivo `backend/.env`**

Gere uma chave:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

E coloque no arquivo:

```text
SECRET_KEY=a-chave-gerada
```

| Variável | Obrigatória | Padrão |
|---|---|---|
| `SECRET_KEY` | Sim | nenhum |
| `DATABASE_URL` | Não | `postgresql+psycopg://jogos:jogos@localhost:5432/jogos` |
| `COOKIE_SECURE` | Não | `false` (use `true` em produção, com HTTPS) |

**3. Prepare o catálogo**

Baixe o `games.csv` do [Steam Games Dataset](https://huggingface.co/datasets/FronkonGames/steam-games-dataset), salve em `backend/data/` e rode:

```bash
python -m scripts.prepare_data
```

**4. Suba o banco e carregue os jogos**

```bash
docker compose -f ../docker-compose.yml up -d db
python -m scripts.seed_db
```

O `seed_db` pode rodar de novo quando o catálogo mudar: ele atualiza os jogos e remove os que saíram, exceto os que já têm reviews.

Sem Docker, crie um banco no seu PostgreSQL, aponte a `DATABASE_URL` para ele e rode só o segundo comando.

**5. Inicie a API**

```bash
uvicorn app.main:app --reload
```

A documentação interativa fica em <http://localhost:8000/docs>. O modelo é montado quando a API sobe, então reinicie-a se mudar o catálogo.

**6. Inicie o site**

Em outro terminal, a partir da raiz do projeto:

```bash
cd frontend
npm install
npm run dev
```

O site abre em <http://localhost:3000>. Se a API não estiver em `http://localhost:8000`, defina `API_URL` em `frontend/.env.local`. Em produção, ela precisa estar definida no build e na execução.

### Tudo com Docker

Depois dos passos 1 a 3 (o `.env` e o `catalog.json` precisam existir), rode na raiz do projeto:

```bash
docker compose up -d --build --wait
docker compose exec api python -m scripts.seed_db
docker compose restart api
```

O site abre em <http://localhost:3000> e a API em <http://localhost:8000/docs>. A carga do catálogo só é necessária na primeira vez ou quando ele mudar.

- Pare a API e o site locais antes: as portas são as mesmas (3000, 8000 e 5432). Elas só aceitam conexões da própria máquina.
- `docker compose down` desliga tudo e mantém os dados. Com `-v`, **apaga também o banco**.
- Se algo falhar, veja `docker compose logs api` ou `docker compose logs web`.

### Comandos no terminal

**Só o motor de recomendação** (dentro de `backend/`, não precisa do banco):

```bash
python -m scripts.try_recommender "Hollow Knight=5" "Celeste=5"
```

**Avaliação do modelo** (dentro de `backend/`, não precisa do banco): baixe o `recommendations.csv` do [Game Recommendations on Steam](https://www.kaggle.com/datasets/antonkozyriev/game-recommendations-on-steam) (cerca de 2 GB), salve em `backend/data/` e rode:

```bash
python -m scripts.evaluate
```

## Testes

Dentro de `backend/`, com o ambiente ativado:

```bash
python -m pytest
```

Eles cobrem o motor de recomendação, a API, a preparação e a carga do catálogo e o cálculo das métricas de avaliação. Usam um SQLite próprio, então não precisam do Docker nem dos arquivos de dados e não tocam no banco do projeto.

Para rodar no PostgreSQL, defina `TEST_DATABASE_URL` com um banco cujo nome termine em `_test`. **As tabelas desse banco são apagadas a cada teste.**

A cada pull request e a cada push na `main`, o GitHub Actions roda os testes nos dois bancos, o lint e o build do site, e sobe o projeto inteiro com Docker para conferir se o site mostra o catálogo.

## Rotas da API

| Método | Rota | O que faz | Login |
|---|---|---|---|
| POST | `/auth/register` | cria a conta e inicia a sessão | |
| POST | `/auth/login` | inicia a sessão | |
| POST | `/auth/logout` | encerra a sessão | |
| GET | `/me` | usuário logado | Sim |
| GET | `/games?search=&genre=&page=` | catálogo, 24 jogos por página | |
| GET | `/games/{id}` | detalhes, média e reviews | |
| GET | `/games/{id}/similar` | jogos parecidos | |
| PUT | `/games/{id}/review` | cria ou atualiza a review | Sim |
| DELETE | `/games/{id}/review` | apaga a review | Sim |
| GET | `/users/{username}` | perfil público | |
| GET | `/recommendations` | recomendações do usuário | Sim |

A senha é guardada com hash Argon2, e a sessão é um JWT em cookie `httpOnly` válido por 7 dias.

## Como o site funciona

- **Leitura:** as páginas são Server Components que buscam os dados na API e chegam ao navegador por streaming. Busca, gênero e página ficam na URL, então dá para compartilhar o link.
- **Escrita e login:** o navegador chama `/api/...` e o Next.js repassa para o FastAPI. Assim, o cookie `httpOnly` funciona sem CORS.
- **Cache:** catálogo e jogos parecidos ficam em cache por alguns minutos. Reviews, perfis e recomendações são sempre atuais.

## Estrutura

```text
├── .github/workflows/ci.yml # testes, lint, build e Docker
├── docker-compose.yml       # banco, API e site
├── frontend/
│   ├── Dockerfile
│   ├── app/                 # páginas do site
│   ├── components/          # componentes de interface
│   └── lib/                 # acesso à API, tipos e formatação
└── backend/
    ├── Dockerfile
    ├── app/
    │   ├── main.py          # rotas da API
    │   ├── auth.py          # senha e sessão
    │   ├── recommender.py   # motor de recomendação
    │   ├── models.py        # tabelas users, games e reviews
    │   ├── db.py            # conexão com o banco
    │   └── config.py        # variáveis de ambiente
    ├── scripts/
    │   ├── prepare_data.py  # games.csv -> catalog.json
    │   ├── seed_db.py       # catalog.json -> banco
    │   ├── try_recommender.py
    │   └── evaluate.py      # métricas do modelo
    ├── tests/               # testes automatizados
    ├── data/                # arquivos de dados, fora do Git
    └── requirements.txt
```

## Dados e créditos

Catálogo gerado a partir do [Steam Games Dataset](https://huggingface.co/datasets/FronkonGames/steam-games-dataset), de FronkonGames, sob licença CC BY 4.0. Os dados foram filtrados e reduzidos para este projeto.

A avaliação do modelo usa o [Game Recommendations on Steam](https://www.kaggle.com/datasets/antonkozyriev/game-recommendations-on-steam), de Anton Kozyriev. O arquivo não é distribuído neste repositório.

Versão refeita de um projeto acadêmico, sem vínculo com a Valve ou a Steam.
