import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { Suspense, ViewTransition } from "react";
import { GameCover } from "@/components/game-cover";
import { Stars } from "@/components/stars";
import { getProfile, getUsername } from "@/lib/data";
import { decimal, plural } from "@/lib/format";

type Props = PageProps<"/users/[username]">;

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  return { title: `Perfil de ${decodeURIComponent((await params).username)}` };
}

export default function ProfilePage({ params }: Props) {
  return (
    <Suspense fallback={<ProfileSkeleton />}>
      <UserProfile params={params} />
    </Suspense>
  );
}

async function UserProfile({ params }: Pick<Props, "params">) {
  const [profile, me] = await Promise.all([
    params.then((p) => getProfile(decodeURIComponent(p.username))),
    getUsername().catch(() => null),
  ]);
  if (!profile) notFound();

  const { username, reviews } = profile;
  const average = reviews.reduce((sum, r) => sum + r.rating, 0) / reviews.length;

  return (
    <ViewTransition enter="auto" default="none">
      <div className="space-y-8">
        <header className="space-y-2">
          <h1 className="text-4xl wrap-break-word sm:text-5xl">{username}</h1>
          <p className="text-muted">
            {plural(reviews.length, "jogo avaliado", "jogos avaliados")}
            {reviews.length > 0 && ` · nota média ${decimal(average)}`}
          </p>
        </header>
        {reviews.length === 0 && (
          <div className="space-y-4">
            <p>{me === username ? "Você ainda não avaliou nenhum jogo." : "Nenhuma avaliação por enquanto."}</p>
            {me === username && <Link href="/" className="btn btn-primary">Procurar um jogo</Link>}
          </div>
        )}
        <ul className="divide-y divide-line">
          {reviews.map(({ game, rating, text }) => (
            <li key={game.id} className="flex gap-4 py-5 sm:gap-6">
              <GameCover src={game.image_url} className="w-28 shrink-0 self-start sm:w-48" />
              <div className="min-w-0 space-y-1.5">
                <Link href={`/games/${game.id}`} className="text-lg leading-snug font-semibold hover:underline">
                  {game.name}
                </Link>
                <div><Stars value={rating} /></div>
                {text && <p className="max-w-prose whitespace-pre-line wrap-break-word">{text}</p>}
              </div>
            </li>
          ))}
        </ul>
      </div>
    </ViewTransition>
  );
}

function ProfileSkeleton() {
  return (
    <div role="status" className="space-y-4">
      <span className="sr-only">Carregando perfil</span>
      <div className="skeleton h-12 w-56" />
      <div className="skeleton h-5 w-40" />
      <div className="skeleton h-28" />
      <div className="skeleton h-28" />
    </div>
  );
}
