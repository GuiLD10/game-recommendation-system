import { ChevronLeft, ChevronRight } from "lucide-react";
import Link from "next/link";
import { Suspense } from "react";
import { GameGrid, GameGridSkeleton } from "@/components/game-grid";
import { SearchBox } from "@/components/search-box";
import { getGames } from "@/lib/data";
import { GENRES, plural } from "@/lib/format";

type SearchParams = PageProps<"/">["searchParams"];
type Filters = { search: string; genre: string; page: number };

const MAX_PAGE = 100_000;

async function readFilters(searchParams: SearchParams): Promise<Filters> {
  const params = await searchParams;
  const first = (key: string) => [params[key]].flat()[0] ?? "";
  const page = Number(first("page"));
  return {
    search: first("search").trim().slice(0, 100),
    genre: Object.hasOwn(GENRES, first("genre")) ? first("genre") : "",
    page: Number.isInteger(page) && page >= 1 && page <= MAX_PAGE ? page : 1,
  };
}

function hrefFor({ search, genre, page }: Filters) {
  const params = new URLSearchParams();
  if (search) params.set("search", search);
  if (genre) params.set("genre", genre);
  if (page > 1) params.set("page", String(page));
  return params.size ? `/?${params}` : "/";
}

export default function Home({ searchParams }: PageProps<"/">) {
  return (
    <div className="space-y-8">
      <section className="space-y-5">
        <h1 className="max-w-3xl text-4xl leading-[1.05] sm:text-6xl">Qual jogo você não conseguiu largar?</h1>
        <p className="max-w-prose text-lg text-muted">
          Dê nota ao que já jogou e receba indicações parecidas, com o motivo de cada uma.
        </p>
        <SearchBox />
      </section>
      <Suspense fallback={<GenreNav filters={{ search: "", genre: "", page: 1 }} />}>
        <CurrentGenreNav searchParams={searchParams} />
      </Suspense>
      <Suspense fallback={<GameGridSkeleton />}>
        <Catalog searchParams={searchParams} />
      </Suspense>
    </div>
  );
}

async function CurrentGenreNav({ searchParams }: { searchParams: SearchParams }) {
  return <GenreNav filters={await readFilters(searchParams)} />;
}

function GenreNav({ filters }: { filters: Filters }) {
  return (
    <nav aria-label="Filtrar por gênero">
      <ul className="-mx-4 flex gap-2 overflow-x-auto px-4 py-1.5 [scrollbar-width:none] sm:mx-0 sm:flex-wrap sm:px-0">
        {[["", "Todos"], ...Object.entries(GENRES)].map(([genre, label]) => (
          <li key={genre}>
            <Link
              href={hrefFor({ ...filters, genre, page: 1 })}
              scroll={false}
              aria-current={genre === filters.genre ? "true" : undefined}
              className="flex min-h-11 items-center rounded-full whitespace-nowrap border border-line px-4 text-sm font-medium transition-colors hover:bg-raised aria-current:border-ink aria-current:bg-ink aria-current:text-canvas"
            >
              {label}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}

async function Catalog({ searchParams }: { searchParams: SearchParams }) {
  const filters = await readFilters(searchParams);
  const { total, page_size, items } = await getGames(filters.search, filters.genre, filters.page);
  const lastPage = Math.max(1, Math.ceil(total / page_size));

  if (items.length === 0) {
    return (
      <div role="status" className="space-y-4 py-6">
        <p className="text-lg">
          {total > 0
            ? "Esta página não existe."
            : filters.search
              ? `Nenhum jogo encontrado para “${filters.search}”.`
              : "Nenhum jogo encontrado."}
        </p>
        <Link href={total > 0 ? hrefFor({ ...filters, page: 1 }) : "/"} className="btn btn-quiet">
          {total > 0 ? "Ir para a primeira página" : "Ver todos os jogos"}
        </Link>
      </div>
    );
  }

  return (
    <section aria-label="Catálogo" className="space-y-5">
      <p role="status" className="text-sm text-muted">
        {plural(total, "jogo", "jogos")}, dos que têm mais avaliações positivas na Steam aos que têm menos
      </p>
      <GameGrid games={items} eager={4} />
      {lastPage > 1 && (
        <nav aria-label="Páginas" className="flex items-center justify-between gap-3 pt-6 sm:justify-center sm:gap-6">
          <PageLink filters={filters} page={filters.page - 1} lastPage={lastPage}>
            <ChevronLeft aria-hidden className="size-4" /> Anterior
          </PageLink>
          <span className="text-sm text-muted tabular-nums">
            {filters.page} de {lastPage}
          </span>
          <PageLink filters={filters} page={filters.page + 1} lastPage={lastPage}>
            Próxima <ChevronRight aria-hidden className="size-4" />
          </PageLink>
        </nav>
      )}
    </section>
  );
}

function PageLink({ filters, page, lastPage, children }: {
  filters: Filters;
  page: number;
  lastPage: number;
  children: React.ReactNode;
}) {
  if (page < 1 || page > lastPage) {
    return <span aria-hidden className="btn invisible">{children}</span>;
  }
  return <Link href={hrefFor({ ...filters, page })} className="btn btn-quiet">{children}</Link>;
}
