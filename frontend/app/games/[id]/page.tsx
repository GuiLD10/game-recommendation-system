import { ExternalLink } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense, ViewTransition } from "react";
import { GameCover } from "@/components/game-cover";
import { GameGrid, GameGridSkeleton } from "@/components/game-grid";
import { ReviewForm } from "@/components/review-form";
import { Stars } from "@/components/stars";
import { getGame, getProfile, getSimilar, getUsername } from "@/lib/data";
import { decimal, genreLabel, plural } from "@/lib/format";
import type { GameDetails } from "@/lib/types";

type Props = PageProps<"/games/[id]">;

// O catálogo guarda só o começo das descrições longas.
const DESCRIPTION_LIMIT = 1500;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const game = await getGame((await params).id).catch(() => null);
  return game
    ? { title: game.name, description: game.description.slice(0, 160) }
    : { title: "Jogo" };
}

export default function GamePage({ params }: Props) {
  return (
    <Suspense fallback={<GameSkeleton />}>
      <Game params={params} />
    </Suspense>
  );
}

async function Game({ params }: Pick<Props, "params">) {
  const { id } = await params;
  const game = await getGame(id);
  if (!game) notFound();

  return (
    <ViewTransition enter="auto" default="none">
      <div className="space-y-14">
        <GameHeading game={game} />
        <div className="grid gap-12 lg:grid-cols-[1fr_22rem]">
          <section aria-labelledby="sua-avaliacao" className="lg:order-2">
            <div className="rounded-2xl border border-line bg-surface p-5 lg:sticky lg:top-6">
              <h2 id="sua-avaliacao" className="mb-4 text-2xl">Você jogou?</h2>
              <Suspense fallback={<div className="skeleton h-64" />}>
                <OwnReview gameId={game.id} />
              </Suspense>
            </div>
          </section>
          <div className="min-w-0 space-y-12">
            {game.description && (
              <section className="space-y-3">
                <h2 className="text-2xl">Sobre o jogo</h2>
                <p className="max-w-prose leading-relaxed wrap-break-word">
                  {game.description.length < DESCRIPTION_LIMIT
                    ? game.description
                    : game.description.replace(/\s+\S*$/, "…")}
                </p>
              </section>
            )}
            <CommunityReviews game={game} />
          </div>
        </div>
        <section className="space-y-5">
          <h2 className="text-2xl">Jogos parecidos</h2>
          <Suspense fallback={<GameGridSkeleton count={6} />}>
            <SimilarGames id={id} />
          </Suspense>
        </section>
      </div>
    </ViewTransition>
  );
}

function GameHeading({ game }: { game: GameDetails }) {
  return (
    <header className="grid items-center gap-6 md:grid-cols-[minmax(0,26rem)_1fr] md:gap-10">
      <GameCover src={game.image_url} eager />
      <div className="min-w-0 space-y-4">
        <h1 className="text-4xl leading-tight wrap-break-word sm:text-5xl">{game.name}</h1>
        <p className="text-muted">{[game.year, ...game.genres.map(genreLabel)].filter(Boolean).join(" · ")}</p>
        {game.average === null ? (
          <p className="text-muted">Ainda sem notas por aqui</p>
        ) : (
          <p className="flex flex-wrap items-center gap-x-3 gap-y-1">
            <strong className="font-display text-3xl">{decimal(game.average)}</strong>
            <Stars value={Math.round(game.average)} className="size-5" />
            <span className="text-muted">{plural(game.count, "avaliação", "avaliações")}</span>
          </p>
        )}
        <ul aria-label="Tags" className="flex flex-wrap gap-2 text-sm">
          {game.tags.slice(0, 8).map((tag) => (
            <li key={tag} lang="en" className="rounded-md bg-raised px-2.5 py-1">{tag}</li>
          ))}
        </ul>
        <a
          href={`https://store.steampowered.com/app/${game.id}`}
          className="inline-flex min-h-11 items-center gap-2 font-medium underline"
        >
          Ver na Steam <ExternalLink aria-hidden className="size-4" />
        </a>
      </div>
    </header>
  );
}

async function OwnReview({ gameId }: { gameId: number }) {
  const username = await getUsername();
  if (!username) {
    return (
      <div className="space-y-4">
        <p className="text-muted">Entre para dar sua nota e receber indicações parecidas.</p>
        <Link href={`/login?next=/games/${gameId}`} className="btn btn-primary w-full">Entrar para avaliar</Link>
      </div>
    );
  }
  const profile = await getProfile(username);
  const review = profile?.reviews.find((r) => r.game.id === gameId);
  return (
    <ReviewForm
      key={`${username}:${gameId}`} // outro usuário não herda o rascunho
      gameId={gameId}
      review={review && { rating: review.rating, text: review.text }}
    />
  );
}

function CommunityReviews({ game }: { game: GameDetails }) {
  return (
    <section className="space-y-3">
      <h2 className="text-2xl">Avaliações</h2>
      {game.reviews.length === 0 && (
        <p className="text-muted">Ninguém avaliou ainda. A primeira pode ser a sua.</p>
      )}
      <ul className="divide-y divide-line">
        {game.reviews.map((review) => (
          <li key={review.username} className="space-y-2 py-4">
            <div className="flex flex-wrap items-center gap-3">
              <Link href={`/users/${review.username}`} className="font-semibold hover:underline">
                {review.username}
              </Link>
              <Stars value={review.rating} />
            </div>
            {review.text && (
              <p className="max-w-prose whitespace-pre-line wrap-break-word">{review.text}</p>
            )}
          </li>
        ))}
      </ul>
      {game.count > game.reviews.length && (
        <p className="text-sm text-muted">Mostrando as {game.reviews.length} mais recentes.</p>
      )}
    </section>
  );
}

async function SimilarGames({ id }: { id: string }) {
  // Complemento da página: uma falha aqui não derruba o resto.
  const games = await getSimilar(id).catch(() => null);
  return games ? (
    <GameGrid games={games} />
  ) : (
    <p className="text-muted">Não foi possível buscar jogos parecidos agora.</p>
  );
}

function GameSkeleton() {
  return (
    <div role="status">
      <span className="sr-only">Carregando jogo</span>
      <div aria-hidden className="grid items-center gap-6 md:grid-cols-[minmax(0,26rem)_1fr] md:gap-10">
        <div className="skeleton aspect-[460/215]" />
        <div className="space-y-4">
          <div className="skeleton h-12 w-4/5" />
          <div className="skeleton h-5 w-1/2" />
          <div className="skeleton h-5 w-2/3" />
        </div>
      </div>
    </div>
  );
}
