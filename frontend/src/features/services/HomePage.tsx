import { Link } from "react-router";

import { useServices } from "../../api/queries.ts";
import { ErrorMessage, SkeletonList } from "../../components/feedback.tsx";
import { formatDuration, formatPrice } from "../../lib/format.ts";

export function HomePage() {
  const services = useServices();

  return (
    <>
      <section className="py-12 text-center">
        <p className="text-sm uppercase tracking-[0.2em] text-rose-900/70">Esmalteria</p>
        <h1 className="mt-2 font-serif text-4xl tracking-tight text-rose-950 sm:text-5xl">
          Studio Elevese
        </h1>
        <p className="mx-auto mt-4 max-w-sm text-stone-600">
          Escolha o serviço, veja os horários livres e agende em poucos toques.
        </p>
        <Link
          to="/agendar"
          className="mt-8 inline-block rounded-full bg-rose-900 px-8 py-3 font-medium text-white shadow-sm hover:bg-rose-800"
        >
          Agendar horário
        </Link>
      </section>

      <section aria-labelledby="servicos">
        <h2 id="servicos" className="mb-4 font-serif text-2xl text-rose-950">
          Serviços
        </h2>

        {services.isPending && <SkeletonList />}
        {services.isError && (
          <ErrorMessage error={services.error} onRetry={() => services.refetch()} />
        )}
        {services.data?.length === 0 && (
          <p className="text-stone-600">Os serviços ainda não foram cadastrados.</p>
        )}

        <ul className="space-y-3">
          {services.data?.map((service) => (
            <li key={service.id}>
              <Link
                to={`/agendar?servicos=${service.id}`}
                className="flex items-center gap-4 rounded-2xl border border-stone-200 bg-white p-4 shadow-sm transition hover:border-rose-300"
              >
                <div className="min-w-0 flex-1">
                  <h3 className="font-medium text-stone-900">{service.name}</h3>
                  {service.description && (
                    <p className="mt-0.5 text-sm text-stone-600">{service.description}</p>
                  )}
                  <p className="mt-1 text-sm text-stone-500">{formatDuration(service.duration_min)}</p>
                </div>
                <div className="text-right">
                  <p className="font-medium text-rose-950">{formatPrice(service.price_cents)}</p>
                  <p className="mt-1 text-xs font-medium text-rose-900">Agendar →</p>
                </div>
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
