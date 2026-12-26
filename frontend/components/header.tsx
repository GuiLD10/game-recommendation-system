import { CircleUser, Star } from "lucide-react";
import Link from "next/link";
import { Suspense } from "react";
import { LogoutButton } from "@/components/logout-button";
import { getUsername } from "@/lib/data";
import { SITE_NAME } from "@/lib/site";

export function Header() {
  return (
    <header className="border-b border-line bg-surface">
      <nav aria-label="Principal" className="mx-auto flex min-h-16 max-w-6xl items-center gap-2 px-4 sm:gap-4 sm:px-6">
        <Link href="/" className="flex min-h-11 items-center gap-2 font-display text-xl font-bold tracking-tight whitespace-nowrap">
          <Star aria-hidden className="size-5 fill-star text-star" />
          {SITE_NAME}
        </Link>
        <Link href="/recommendations" className="flex min-h-11 items-center px-2 font-medium whitespace-nowrap hover:underline">
          Para você
        </Link>
        <div className="ml-auto flex min-w-0 items-center gap-2">
          <Suspense fallback={<span className="skeleton h-9 w-20" />}>
            <Account />
          </Suspense>
        </div>
      </nav>
    </header>
  );
}

async function Account() {
  // Se a API falhar, a página mostra o erro; o cabeçalho continua de pé.
  const username = await getUsername().catch(() => null);
  if (username) {
    return (
      <>
        <Link href={`/users/${username}`} className="flex min-h-11 min-w-0 items-center px-2 font-medium hover:underline">
          <CircleUser aria-hidden className="size-6 sm:hidden" />
          <span className="truncate max-sm:sr-only">{username}</span>
        </Link>
        <LogoutButton />
      </>
    );
  }
  return (
    <>
      <Link href="/login" className="btn btn-quiet">Entrar</Link>
      <Link href="/register" className="btn btn-primary max-sm:hidden">Criar conta</Link>
    </>
  );
}
