import { useEffect } from "react";
import { Link, Outlet, ScrollRestoration, useLocation } from "react-router";

export function Layout() {
  const { pathname } = useLocation();

  useEffect(() => {
    // "Acorda" a API logo ao abrir o site: em produção ela desliga quando ninguém usa,
    // e assim já está pronta quando a cliente for ver os horários.
    fetch("/api/health").catch(() => {});
  }, []);

  return (
    <div className="flex min-h-dvh flex-col bg-stone-50 text-stone-800">
      <header className="sticky top-0 z-10 border-b border-stone-200/80 bg-stone-50/90 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-2xl items-center justify-between px-4">
          <Link to="/" className="font-serif text-xl tracking-tight text-rose-950">
            Studio Elevese
          </Link>
          {pathname !== "/agendar" && (
            <Link
              to="/agendar"
              className="rounded-full bg-rose-900 px-4 py-1.5 text-sm font-medium text-white hover:bg-rose-800"
            >
              Agendar
            </Link>
          )}
        </div>
      </header>

      <main className="mx-auto w-full max-w-2xl flex-1 px-4 pb-28">
        <Outlet />
      </main>

      <footer className="border-t border-stone-200 py-6 text-center text-xs text-stone-500">
        Studio Elevese · Esmalteria
      </footer>
      <ScrollRestoration />
    </div>
  );
}
