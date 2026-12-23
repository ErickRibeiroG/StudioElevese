import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Rodando direto no computador, a API está em localhost:8000.
// Dentro do docker compose, ela está em http://api:8000 (definido no docker-compose.yml).
const apiTarget = process.env.API_PROXY_TARGET ?? "http://localhost:8000";

// No Docker do Windows, o container não é avisado quando um arquivo muda:
// é preciso verificar periodicamente (polling) para o recarregamento automático funcionar.
const usePolling = process.env.VITE_USE_POLLING === "true";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    watch: usePolling ? { usePolling: true, interval: 300 } : undefined,
    proxy: {
      // Em desenvolvimento, /api vai para o FastAPI.
      // Em produção, quem faz esse papel é o Cloudflare (mesmo endereço para site e API).
      "/api": apiTarget,
    },
  },
});
