// Gera src/api/schema.d.ts (os tipos da API) a partir do OpenAPI do FastAPI.
//
//   npm run gen:api                 lê da API rodando (localhost:8000, ou API_PROXY_TARGET)
//   npm run gen:api -- openapi.json lê de um arquivo (o CI usa assim)
//
// Por que via npx com versões fixas: o openapi-typescript precisa da API JavaScript do
// TypeScript 5, que o TypeScript 7 do projeto não tem. Assim ele roda isolado, sem
// interferir nas dependências do projeto.
import { spawnSync } from "node:child_process";

const OPENAPI_TYPESCRIPT = "openapi-typescript@7.13.0";
const TYPESCRIPT = "typescript@5.9.3";
const OUTPUT = "src/api/schema.d.ts";

const apiOrigin = process.env.API_PROXY_TARGET ?? "http://localhost:8000";
const source = process.argv[2] ?? `${apiOrigin}/api/openapi.json`;

const result = spawnSync(
  "npx",
  [
    "--yes",
    `--package=${OPENAPI_TYPESCRIPT}`,
    `--package=${TYPESCRIPT}`,
    "openapi-typescript",
    source,
    "--output",
    OUTPUT,
  ],
  // No Windows, o npx é um .cmd e só roda através do shell.
  { stdio: "inherit", shell: process.platform === "win32" },
);
process.exit(result.status ?? 1);
