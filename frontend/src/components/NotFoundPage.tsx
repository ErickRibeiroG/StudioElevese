import { Link } from "react-router";

export function NotFoundPage() {
  return (
    <div className="py-20 text-center">
      <h1 className="font-serif text-2xl text-rose-950">Página não encontrada</h1>
      <p className="mt-2 text-stone-600">O endereço pode ter mudado.</p>
      <Link to="/" className="mt-6 inline-block text-rose-900 underline underline-offset-4">
        Voltar para o início
      </Link>
    </div>
  );
}
