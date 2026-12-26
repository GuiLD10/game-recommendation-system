"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useId, useState, useTransition } from "react";
import { StarInput } from "@/components/star-input";
import { ApiError, send } from "@/lib/client-api";
import type { Review } from "@/lib/types";

const MAX_TEXT = 2000;

type Message = { text: string; tone: "ok" | "error"; link?: { href: string; label: string } };

export function ReviewForm({ gameId, review }: { gameId: number; review?: Review }) {
  const router = useRouter();
  const textId = useId();
  const [rating, setRating] = useState(review?.rating ?? 0);
  const [text, setText] = useState(review?.text ?? "");
  const [message, setMessage] = useState<Message | null>(null);
  const [pending, startTransition] = useTransition();

  function submit(method: "PUT" | "DELETE", body: Review | undefined, success: Message) {
    setMessage(null);
    startTransition(async () => {
      try {
        await send(method, `/games/${gameId}/review`, body);
      } catch (error) {
        const expired = error instanceof ApiError && error.status === 401;
        setMessage({
          text: (error as Error).message,
          tone: "error",
          link: expired ? { href: `/login?next=/games/${gameId}`, label: "Entrar" } : undefined,
        });
        return;
      }
      startTransition(() => {
        setMessage(success);
        router.refresh(); // média, lista de avaliações e recomendações mudaram
      });
    });
  }

  function save(event: React.SyntheticEvent) {
    event.preventDefault();
    if (!rating) {
      setMessage({ text: "Escolha uma nota de 1 a 5 estrelas.", tone: "error" });
      return;
    }
    submit("PUT", { rating, text: text.trim() }, {
      text: "Avaliação salva.",
      tone: "ok",
      link: { href: "/recommendations", label: "Ver indicações" },
    });
  }

  return (
    <form onSubmit={save} className="space-y-4">
      <StarInput value={rating} onChange={setRating} />
      <div>
        <label htmlFor={textId} className="font-medium">
          O que achou? <span className="font-normal text-muted">(opcional)</span>
        </label>
        <textarea
          id={textId}
          rows={4}
          maxLength={MAX_TEXT}
          value={text}
          onChange={(e) => setText(e.target.value)}
          className="field mt-1.5 block resize-y"
        />
        {text.length > MAX_TEXT * 0.9 && (
          <p className="mt-1 text-sm text-muted">{MAX_TEXT - text.length} caracteres restantes</p>
        )}
      </div>
      <div className="flex flex-wrap gap-2">
        <button disabled={pending} className="btn btn-primary flex-1">
          {pending ? "Salvando…" : review ? "Atualizar" : "Salvar avaliação"}
        </button>
        {review && (
          <button
            type="button"
            disabled={pending}
            // Nota e texto continuam no formulário: salvar de novo desfaz.
            onClick={() => submit("DELETE", undefined, {
              text: "Avaliação apagada. Para desfazer, salve de novo.",
              tone: "ok",
            })}
            className="btn btn-quiet"
          >
            Apagar
          </button>
        )}
      </div>
      <p aria-live="polite" className={message?.tone === "error" ? "text-danger" : ""}>
        {message?.text}{" "}
        {message?.link && (
          <Link href={message.link.href} className="font-semibold underline">{message.link.label}</Link>
        )}
      </p>
    </form>
  );
}
