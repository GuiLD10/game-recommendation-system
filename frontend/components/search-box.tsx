"use client";

import { LoaderCircle, Search } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useEffectEvent, useRef, useTransition } from "react";

const DELAY_MS = 300;

/** Busca enquanto digita. O termo fica na URL: dá para compartilhar e voltar. */
export function SearchBox() {
  const router = useRouter();
  const input = useRef<HTMLInputElement>(null);
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  const [pending, startTransition] = useTransition();

  useEffect(() => () => clearTimeout(timer.current), []);

  function search() {
    clearTimeout(timer.current);
    // Lê a URL só agora, para não desfazer um filtro escolhido durante a espera.
    const params = new URLSearchParams(window.location.search);
    const term = input.current?.value.trim() ?? "";
    if (term === (params.get("search") ?? "")) return;
    if (term) params.set("search", term);
    else params.delete("search");
    params.delete("page");
    startTransition(() => router.replace(params.size ? `/?${params}` : "/", { scroll: false }));
  }

  function showTerm(term: string) {
    // Não mexe no campo enquanto a pessoa digita.
    if (input.current && document.activeElement !== input.current) input.current.value = term;
  }

  return (
    <form
      role="search"
      action="/"
      onSubmit={(e) => {
        e.preventDefault();
        search();
      }}
      className="relative max-w-2xl"
    >
      <Search aria-hidden className="pointer-events-none absolute top-1/2 left-4 size-5 -translate-y-1/2 text-muted" />
      <input
        ref={input}
        type="search"
        name="search"
        aria-label="Buscar jogo pelo nome"
        placeholder="Buscar pelo nome"
        autoComplete="off"
        maxLength={100}
        onChange={() => {
          clearTimeout(timer.current);
          timer.current = setTimeout(search, DELAY_MS);
        }}
        className="field min-h-14 px-12 text-lg"
      />
      {pending && (
        <LoaderCircle aria-hidden className="absolute top-1/2 right-4 -mt-2.5 size-5 animate-spin text-muted" />
      )}
      <Suspense fallback={null}>
        <UrlTerm onChange={showTerm} />
      </Suspense>
    </form>
  );
}

/** Avisa quando a URL muda por fora: voltar, avançar ou clicar no logo. */
function UrlTerm({ onChange }: { onChange: (term: string) => void }) {
  const term = useSearchParams().get("search") ?? "";
  const notify = useEffectEvent(onChange);
  useEffect(() => notify(term), [term]);
  return null;
}
