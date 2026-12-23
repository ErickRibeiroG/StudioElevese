// Cloudflare Pages Function: repassa /api/* do site para a API no Cloud Run.
//
// Assim o navegador só fala com o endereço do site: os cookies de login são do
// próprio site (funcionam no Safari) e não há CORS para configurar.
//
// Variáveis (Cloudflare Pages > Settings > Variables and Secrets):
//   API_ORIGIN    endereço do Cloud Run, ex.: https://elevese-api-xxxx.southamerica-east1.run.app
//   PROXY_SECRET  o mesmo segredo configurado na API (sem ele a API responde 403)

interface Env {
  API_ORIGIN?: string;
  PROXY_SECRET?: string;
}

export const onRequest = async ({ request, env }: { request: Request; env: Env }) => {
  if (!env.API_ORIGIN || !env.PROXY_SECRET) {
    return Response.json(
      { detail: "API não configurada no Cloudflare (API_ORIGIN / PROXY_SECRET)." },
      { status: 500 },
    );
  }

  const url = new URL(request.url);
  const target = new URL(url.pathname + url.search, env.API_ORIGIN);

  const headers = new Headers(request.headers);
  // O Cloud Run identifica o serviço pelo Host: precisa ser o dele, não o do site.
  headers.delete("host");
  headers.set("X-Proxy-Secret", env.PROXY_SECRET);
  // IP real da visitante (sempre sobrescrito aqui, então não dá para falsificar).
  headers.set("X-Client-IP", request.headers.get("CF-Connecting-IP") ?? "");

  return fetch(target, {
    method: request.method,
    headers,
    body: request.method === "GET" || request.method === "HEAD" ? undefined : request.body,
    redirect: "manual",
  });
};
