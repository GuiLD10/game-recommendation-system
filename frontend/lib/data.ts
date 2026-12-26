import "server-only";

import { cacheLife } from "next/cache";
import { cookies } from "next/headers";
import { cache } from "react";
import type { GameCard, GameDetails, GamePage, Profile, Recommendations } from "@/lib/types";

const API_URL = process.env.API_URL ?? "http://localhost:8000";
const SESSION_COOKIE = "session";

/** Lê da API. Devolve null nos status em `nullOn`; qualquer outra falha vira exceção. */
async function read<T>(path: string, nullOn: number[] = [], session?: string): Promise<T | null> {
  const res = await fetch(`${API_URL}${path}`, {
    headers: session ? { cookie: `${SESSION_COOKIE}=${session}` } : undefined,
    signal: AbortSignal.timeout(10_000),
  });
  if (nullOn.includes(res.status)) return null;
  if (!res.ok) throw new Error(`A API respondeu ${res.status} em ${path}`);
  return res.json();
}

async function readSession() {
  return (await cookies()).get(SESSION_COOKIE)?.value;
}

// ---------- catálogo: igual para todos e raramente muda ----------

export async function getGames(search: string, genre: string, page: number) {
  "use cache";
  cacheLife("minutes");
  const params = new URLSearchParams({ search, genre, page: String(page) });
  return (await read<GamePage>(`/games?${params}`))!;
}

export async function getSimilar(id: string) {
  "use cache";
  cacheLife("minutes");
  return (await read<GameCard[]>(`/games/${encodeURIComponent(id)}/similar`))!;
}

// ---------- muda a cada review: sempre atual, uma chamada por renderização ----------

export const getGame = cache((id: string) =>
  read<GameDetails>(`/games/${encodeURIComponent(id)}`, [404, 422]),
);

export const getProfile = cache((username: string) =>
  read<Profile>(`/users/${encodeURIComponent(username)}`, [404, 422]),
);

// ---------- depende de quem está logado ----------

/** Nome do usuário logado, ou null. */
export const getUsername = cache(async () => {
  const session = await readSession();
  if (!session) return null;
  const me = await read<{ username: string }>("/me", [401], session);
  return me?.username ?? null;
});

/** Recomendações do usuário logado, ou null sem login. */
export async function getRecommendations() {
  const session = await readSession();
  return session ? read<Recommendations>("/recommendations", [401], session) : null;
}
