import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthForm } from "@/components/auth-form";

export const metadata: Metadata = { title: "Entrar" };

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="skeleton mx-auto h-96 max-w-sm" />}>
      <AuthForm mode="login" />
    </Suspense>
  );
}
