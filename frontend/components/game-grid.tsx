import Link from "next/link";
import { GameCover } from "@/components/game-cover";
import { genreLabel } from "@/lib/format";
import type { GameCard } from "@/lib/types";

const GRID = "grid grid-cols-2 gap-x-4 gap-y-7 sm:grid-cols-3 lg:grid-cols-4 lg:gap-x-5";

type Props = { games: (GameCard & { because?: string | null })[]; eager?: number };

/** `eager`: quantas capas carregar já, por estarem no topo da página. */
export function GameGrid({ games, eager = 0 }: Props) {
  return (
    <ul className={GRID}>
      {games.map((game, i) => (
        <li key={game.id}>
          <Link href={`/games/${game.id}`} className="group block rounded-xl">
            <GameCover
              src={game.image_url}
              eager={i < eager}
              className="ring-star transition-shadow group-hover:ring-2"
            />
            <p className="mt-2.5 line-clamp-2 leading-snug font-semibold wrap-break-word">{game.name}</p>
            <p className="mt-0.5 text-sm text-muted">
              {[game.year, game.genres[0] && genreLabel(game.genres[0])].filter(Boolean).join(" · ")}
            </p>
            {game.because && (
              <p className="mt-1.5 text-sm">
                Porque você gostou de <strong className="font-semibold">{game.because}</strong>
              </p>
            )}
          </Link>
        </li>
      ))}
    </ul>
  );
}

export function GameGridSkeleton({ count = 12 }: { count?: number }) {
  return (
    <div role="status">
      <span className="sr-only">Carregando jogos</span>
      <div aria-hidden className={GRID}>
        {Array.from({ length: count }, (_, i) => (
          <div key={i}>
            <div className="skeleton aspect-[460/215]" />
            <div className="skeleton mt-3 h-4 w-3/4" />
            <div className="skeleton mt-2 h-3 w-1/2" />
          </div>
        ))}
      </div>
    </div>
  );
}
