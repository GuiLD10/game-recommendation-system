export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

/** Envia dados pelo proxy /api, a partir do navegador. */
export async function send(method: "POST" | "PUT" | "DELETE", path: string, body?: unknown) {
  let res: Response;
  try {
    res = await fetch(`/api${path}`, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError("Sem conexão. Verifique a internet e tente de novo.", 0);
  }
  if (res.ok) return;
  if (res.status >= 500) {
    throw new ApiError("O serviço está fora do ar. Tente de novo em instantes.", res.status);
  }
  const detail = (await res.json().catch(() => null))?.detail;
  throw new ApiError(
    typeof detail === "string" ? detail : "Confira os dados e tente de novo.",
    res.status,
  );
}
