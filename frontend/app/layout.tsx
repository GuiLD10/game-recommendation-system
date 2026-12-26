import type { Metadata } from "next";
import { Bricolage_Grotesque, Figtree } from "next/font/google";
import { Header } from "@/components/header";
import { SITE_NAME } from "@/lib/site";
import "./globals.css";

const figtree = Figtree({ variable: "--font-figtree", subsets: ["latin"] });
const bricolage = Bricolage_Grotesque({ variable: "--font-bricolage", subsets: ["latin"] });

export const metadata: Metadata = {
  title: { default: `${SITE_NAME}: descubra seu próximo jogo`, template: `%s | ${SITE_NAME}` },
  description: "Avalie os jogos que você já jogou e descubra outros parecidos.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="pt-BR" className={`${figtree.variable} ${bricolage.variable}`}>
      <body className="flex min-h-dvh flex-col bg-canvas font-sans text-ink antialiased">
        <a
          href="#conteudo"
          className="btn btn-primary fixed top-2 left-2 z-50 -translate-y-20 focus:translate-y-0"
        >
          Pular para o conteúdo
        </a>
        <Header />
        <main id="conteudo" tabIndex={-1} className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 outline-none sm:px-6 sm:py-12">
          {children}
        </main>
        <footer className="border-t border-line">
          <p className="mx-auto max-w-6xl px-4 py-6 text-sm text-muted sm:px-6">
            Dados do{" "}
            <a className="underline" href="https://huggingface.co/datasets/FronkonGames/steam-games-dataset">
              Steam Games Dataset
            </a>
            , de FronkonGames (CC BY 4.0). Projeto sem vínculo com a Valve.
          </p>
        </footer>
      </body>
    </html>
  );
}
