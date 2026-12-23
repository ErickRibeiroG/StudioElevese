import createClient from "openapi-fetch";

import type { components, paths } from "./schema";

// Mesmo endereço do site: em dev o Vite repassa /api, em produção o Cloudflare.
export const api = createClient<paths>({ baseUrl: "" });

export type Service = components["schemas"]["ServiceOut"];
export type Availability = components["schemas"]["AvailabilityOut"];
export type AvailabilityDay = components["schemas"]["AvailabilityDay"];

/** Erro de uma chamada à API, com a mensagem pronta para mostrar. */
export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/** Extrai a mensagem que o FastAPI mandou em `detail`, quando é um texto. */
export function toApiError(response: Response, error: unknown): ApiError {
  const detail =
    typeof error === "object" && error !== null && "detail" in error ? error.detail : undefined;
  const message =
    typeof detail === "string"
      ? detail
      : response.status >= 500
        ? "O sistema está com instabilidade. Tente de novo em instantes."
        : "Não foi possível carregar. Tente de novo.";
  return new ApiError(response.status, message);
}
