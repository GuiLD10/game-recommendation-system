import type { Metadata } from "next";
import Link from "next/link";
import { Notice } from "@/components/notice";

export const metadata: Metadata = { title: "Página não encontrada" };

export default function NotFound() {
  return (
    <Notice title="Não encontramos essa página" text="O endereço pode estar errado, ou o jogo ou perfil não existe.">
      <Link href="/" className="btn btn-primary">Ver o catálogo</Link>
    </Notice>
  );
}
