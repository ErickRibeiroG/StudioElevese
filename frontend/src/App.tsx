import { useEffect, useState } from "react";

type ApiStatus = "verificando" | "no ar" | "fora do ar";

export function App() {
  const [apiStatus, setApiStatus] = useState<ApiStatus>("verificando");

  useEffect(() => {
    // Também "acorda" a API em produção (Cloud Run desliga quando ninguém usa).
    fetch("/api/health")
      .then((response) => setApiStatus(response.ok ? "no ar" : "fora do ar"))
      .catch(() => setApiStatus("fora do ar"));
  }, []);

  return (
    <main className="flex min-h-dvh flex-col items-center justify-center gap-4 bg-rose-50 p-6 text-center">
      <h1 className="text-4xl font-semibold tracking-tight text-rose-950">Studio Elevese</h1>
      <p className="text-rose-900/80">Agendamento online em construção.</p>
      <p className="text-sm text-rose-900/60">
        API: <span className="font-medium">{apiStatus}</span>
      </p>
    </main>
  );
}
