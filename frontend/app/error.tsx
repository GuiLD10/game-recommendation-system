"use client";

import { Notice } from "@/components/notice";

export default function ErrorPage({ retry }: { error: Error; retry: () => void }) {
  return (
    <Notice
      title="Não foi possível carregar"
      text="O serviço não respondeu. Se você está rodando o projeto no seu computador, confira se a API está ligada."
    >
      <button type="button" onClick={() => retry()} className="btn btn-primary">Tentar de novo</button>
    </Notice>
  );
}
