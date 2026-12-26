"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useState, useTransition } from "react";
import { send } from "@/lib/client-api";
import { safePath } from "@/lib/format";

const COPY = {
  login: {
    title: "Entrar",
    submit: "Entrar",
    question: "Ainda não tem conta?",
    other: { href: "/register", label: "Criar conta" },
  },
  register: {
    title: "Criar conta",
    submit: "Criar conta",
    question: "Já tem conta?",
    other: { href: "/login", label: "Entrar" },
  },
};

export function AuthForm({ mode }: { mode: keyof typeof COPY }) {
  const router = useRouter();
  const next = safePath(useSearchParams().get("next"));
  const [error, setError] = useState("");
  const [visible, setVisible] = useState(false);
  const [pending, startTransition] = useTransition();
  const isNew = mode === "register";
  const copy = COPY[mode];

  function submit(event: React.SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setError("");
    startTransition(async () => {
      try {
        await send("POST", `/auth/${mode}`, {
          username: String(data.get("username")).trim().toLowerCase(),
          password: data.get("password"),
        });
      } catch (e) {
        setError((e as Error).message);
        return;
      }
      form.reset(); // o Next.js mantém a página na memória; a senha não deve ficar nela
      startTransition(() => {
        router.replace(next ?? "/recommendations");
        router.refresh();
      });
    });
  }

  return (
    <div className="mx-auto max-w-sm space-y-6">
      <h1 className="text-4xl">{copy.title}</h1>
      {/* method="post": sem JavaScript, a senha não vai parar na URL */}
      <form method="post" onSubmit={submit} className="space-y-5">
        <div>
          <label htmlFor={`${mode}-username`} className="font-medium">Usuário</label>
          <input
            id={`${mode}-username`}
            name="username"
            required
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            pattern={isNew ? "[A-Za-z0-9_]{3,30}" : undefined}
            title={isNew ? "3 a 30 letras sem acento, números ou _" : undefined}
            aria-describedby={isNew ? "username-hint" : undefined}
            className="field mt-1.5"
          />
          {isNew && (
            <p id="username-hint" className="mt-1.5 text-sm text-muted">
              3 a 30 letras sem acento, números ou _. Aparece no seu perfil público.
            </p>
          )}
        </div>
        <div>
          <div className="flex items-center justify-between">
            <label htmlFor={`${mode}-password`} className="font-medium">Senha</label>
            <button
              type="button"
              aria-pressed={visible}
              aria-label="Mostrar senha"
              onClick={() => setVisible(!visible)}
              className="px-1 py-1 text-sm underline"
            >
              {visible ? "Ocultar" : "Mostrar"}
            </button>
          </div>
          <input
            id={`${mode}-password`}
            name="password"
            type={visible ? "text" : "password"}
            required
            minLength={isNew ? 8 : undefined}
            maxLength={128}
            autoComplete={isNew ? "new-password" : "current-password"}
            aria-describedby={isNew ? "password-hint" : undefined}
            className="field mt-1.5"
          />
          {isNew && <p id="password-hint" className="mt-1.5 text-sm text-muted">Pelo menos 8 caracteres.</p>}
        </div>
        {error && <p role="alert" className="text-danger">{error}</p>}
        <button disabled={pending} className="btn btn-primary w-full">
          {pending ? "Um momento…" : copy.submit}
        </button>
      </form>
      <p className="text-muted">
        {copy.question}{" "}
        <Link
          href={next ? `${copy.other.href}?next=${encodeURIComponent(next)}` : copy.other.href}
          className="font-semibold text-ink underline"
        >
          {copy.other.label}
        </Link>
      </p>
    </div>
  );
}
