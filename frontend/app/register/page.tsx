import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthForm } from "@/components/auth-form";

export const metadata: Metadata = { title: "Criar conta" };

export default function RegisterPage() {
  return (
    <Suspense fallback={<div className="skeleton mx-auto h-96 max-w-sm" />}>
      <AuthForm mode="register" />
    </Suspense>
  );
}
