/** Gêneros do filtro: valor usado pela Steam e nome exibido. */
export const GENRES: Record<string, string> = {
  Action: "Ação",
  Adventure: "Aventura",
  RPG: "RPG",
  Strategy: "Estratégia",
  Simulation: "Simulação",
  Casual: "Casual",
  Indie: "Indie",
  Racing: "Corrida",
  Sports: "Esportes",
  "Massively Multiplayer": "MMO",
  "Free To Play": "Gratuitos",
};

export const genreLabel = (genre: string) => GENRES[genre] ?? genre;

export const plural = (n: number, one: string, many: string) =>
  `${n.toLocaleString("pt-BR")} ${n === 1 ? one : many}`;

export const decimal = (n: number) =>
  n.toLocaleString("pt-BR", { minimumFractionDigits: 1, maximumFractionDigits: 1 });

/** Aceita só caminhos deste site, para o login não redirecionar para fora. */
export function safePath(path: string | null) {
  if (!path) return null;
  const base = "http://local.invalid";
  const url = URL.canParse(path, base) ? new URL(path, base) : null;
  return path.startsWith("/") && url?.origin === base && !url.pathname.startsWith("//")
    ? url.pathname + url.search
    : null;
}

/** Trecho da URL decodificado. Se estiver malformado (ex.: "%"), volta como veio. */
export function decodeParam(param: string) {
  try {
    return decodeURIComponent(param);
  } catch {
    return param;
  }
}
