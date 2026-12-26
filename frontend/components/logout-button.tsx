"use client";

import { LogOut } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState, useTransition } from "react";
import { send } from "@/lib/client-api";

export function LogoutButton() {
  const router = useRouter();
  const [pending, startTransition] = useTransition();
  const [failed, setFailed] = useState(false);

  function logout() {
    startTransition(async () => {
      try {
        await send("POST", "/auth/logout");
      } catch {
        setFailed(true);
        return;
      }
      startTransition(() => {
        router.push("/");
        router.refresh();
      });
    });
  }

  return (
    <button type="button" onClick={logout} disabled={pending} className="btn btn-quiet max-sm:px-3">
      <LogOut aria-hidden className="size-4" />
      <span className="max-sm:sr-only">{failed ? "Tentar sair de novo" : "Sair"}</span>
    </button>
  );
}
