import type { Metadata } from "next";
import Link from "next/link";
import { Suspense, ViewTransition } from "react";
import { GameGrid, GameGridSkeleton } from "@/components/game-grid";
import { Notice } from "@/components/notice";
import { getRecommendations } from "@/lib/data";

export const metadata: Metadata = { title: "Para você" };

const GOAL = 5; // a partir daqui o perfil já tem variedade suficiente

export default function RecommendationsPage() {
  return (
    <Suspense fallback={<GameGridSkeleton />}>
      <ForYou />
    </Suspense>
  );
}

async function ForYou() {
  const data = await getRecommendations();
  if (!data) {
    return (
      <Notice
        title="Indicações feitas para você"
        text="Entre, dê nota a alguns jogos e veja aqui outros parecidos com os que você gostou."
      >
        <Link href="/register?next=/recommendations" className="btn btn-primary">Criar conta</Link>
        <Link href="/login?next=/recommendations" className="btn btn-quiet">Entrar</Link>
      </Notice>
    );
  }

  const personalized = data.items.some((game) => game.because);
  return (
    <ViewTransition enter="auto" default="none">
      <div className="space-y-8">
        <div className="space-y-3">
          <h1 className="text-4xl sm:text-5xl">Para você</h1>
          <p className="max-w-prose text-lg text-muted">
            {personalized
              ? "Escolhidos pelas suas notas. Cada nova avaliação ajusta a lista."
              : "Por enquanto, os mais populares. Dê 4 ou 5 estrelas a um jogo para a lista ficar com a sua cara."}
          </p>
        </div>
        {data.total_ratings < GOAL && <Progress done={data.total_ratings} />}
        <GameGrid games={data.items} eager={4} />
      </div>
    </ViewTransition>
  );
}

function Progress({ done }: { done: number }) {
  const missing = GOAL - done;
  return (
    <div className="flex flex-wrap items-center justify-between gap-5 rounded-2xl border border-line bg-surface p-5">
      <div className="min-w-56 flex-1 space-y-3">
        <p className="font-medium">
          Avalie mais {missing} {missing === 1 ? "jogo" : "jogos"} para indicações mais certeiras
        </p>
        <div
          role="progressbar"
          aria-label="Jogos avaliados"
          aria-valuemin={0}
          aria-valuemax={GOAL}
          aria-valuenow={done}
          className="flex max-w-sm gap-1.5"
        >
          {Array.from({ length: GOAL }, (_, i) => (
            <span key={i} className={`h-2 flex-1 rounded-full ${i < done ? "bg-star" : "bg-raised"}`} />
          ))}
        </div>
      </div>
      <Link href="/" className="btn btn-primary">Avaliar jogos</Link>
    </div>
  );
}
