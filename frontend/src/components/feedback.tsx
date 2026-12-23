/** Estados de carregamento e erro usados em várias telas. */

export function SkeletonList({ rows = 4 }: { rows?: number }) {
  return (
    <ul className="space-y-3" aria-busy="true" aria-label="Carregando">
      {Array.from({ length: rows }, (_, i) => (
        <li key={i} className="h-20 animate-pulse rounded-2xl bg-stone-200/70" />
      ))}
    </ul>
  );
}

export function ErrorMessage({ error, onRetry }: { error: Error; onRetry: () => void }) {
  return (
    <div role="alert" className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-rose-950">
      <p>{error.message || "Não foi possível carregar."}</p>
      <button
        type="button"
        onClick={onRetry}
        className="mt-3 text-sm font-medium underline underline-offset-4"
      >
        Tentar de novo
      </button>
    </div>
  );
}
