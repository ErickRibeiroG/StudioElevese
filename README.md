# Studio Elevese

Sistema de agendamento do Studio Elevese (esmalteria).

- **Clientes:** veem os serviços e os horários livres, agendam e acompanham os próprios agendamentos.
- **Dona:** administra os serviços e os horários e vê a agenda pelo celular (PWA).

| Pasta | O que tem |
|---|---|
| `backend/` | API em Python: FastAPI, SQLAlchemy e Alembic |
| `frontend/` | Site em React + TypeScript, Vite e Tailwind |
| `docker-compose.yml` | Ambiente de desenvolvimento completo: banco, API e site |

## Rodando localmente

Só é preciso ter o [Docker Desktop](https://www.docker.com/products/docker-desktop/) aberto. Na raiz do projeto:

```bash
docker compose up --build
```

| O quê | Endereço |
|---|---|
| Site | http://localhost:5173 |
| Documentação da API | http://localhost:8000/api/docs |
| Banco (Postgres) | `localhost:5433`, usuário, senha e banco `elevese` |

**Primeira vez:** com tudo rodando, abra outro terminal e popule o banco:

```bash
docker compose exec api python -m scripts.seed --exemplos
```

O seed cria as configurações do salão, o horário de atendimento e serviços de exemplo. Para criar também o seu acesso de administradora:
1. Copie `backend/.env.example` para `backend/.env`.
2. Preencha `ADMIN_PHONE`.
3. Rode o seed de novo.

**No dia a dia:**
- **Recarga automática:** ao salvar um arquivo em `backend/` ou `frontend/`, a API e o site recarregam sozinhos.
- **Parar tudo:** `Ctrl+C` ou `docker compose down`. Os dados do banco ficam guardados (para apagar tudo, use `docker compose down -v`).
- **Dependência nova:** depois de um `uv add` ou de um `npm install <pacote>`, reconstrua os containers com `docker compose up --build -V`.

### Comandos úteis (com os containers rodando)

```bash
docker compose exec api python -m pytest                    # testes do backend
docker compose exec api python -m ruff check .              # lint do backend
docker compose exec api alembic revision --autogenerate -m "descrição"   # nova migration
docker compose exec api alembic upgrade head                # aplica migrations
docker compose exec web npm run typecheck                   # checagem de tipos do frontend
docker compose exec web npm run gen:api                     # atualiza os tipos da API no frontend
docker compose logs -f api                                  # acompanha os logs da API
```

> **Mudou uma rota ou um schema da API?** Rode `npm run gen:api` e faça commit de `frontend/src/api/schema.d.ts`.
> O CI falha se esse arquivo estiver desatualizado. Assim, uma mudança na API que quebre o site aparece antes de ir para o ar.

> **Editor (VS Code):** para o autocompletar funcionar, instale as dependências também no Windows.
> Rode `uv sync` em `backend/` e `npm install` em `frontend/`. Depois selecione o interpretador `backend/.venv`.

## Rodando sem Docker (opcional)

O banco continua no Docker; a API e o site rodam direto no computador. Pré-requisitos: [uv](https://docs.astral.sh/uv/) e [Node.js](https://nodejs.org/) 24+.

```bash
docker compose up -d db                        # só o banco

# backend/
cp .env.example .env
uv sync
uv run alembic upgrade head
uv run python -m uvicorn app.main:app --reload

# frontend/ (outro terminal)
npm install
npm run dev
```

> **Windows:** o Smart App Control pode bloquear executáveis como `pytest.exe` do ambiente virtual.
> Por isso os comandos usam `python -m ...`. As portas 8000 e 5173 não podem estar em uso pelos containers ao mesmo tempo.

## Banco de dados: migrations

Depois de mudar um modelo em `backend/app/models/`, gere e aplique a migration:

```bash
docker compose exec api alembic revision --autogenerate -m "descrição da mudança"
docker compose exec api alembic upgrade head
```

O teste `test_modelos_e_migrations_em_sincronia` falha se alguém esquecer de gerar a migration.

## Regras importantes

- **Horário duplicado é impossível.** A tabela `appointments` tem uma *exclusion constraint* no Postgres: o próprio banco recusa dois agendamentos sobrepostos da mesma profissional, mesmo que duas clientes confirmem ao mesmo tempo.
- **A disponibilidade é calculada no backend** (`backend/app/services/availability.py`), a partir de:
  - horário semanal
  - bloqueios
  - agendamentos
  - folga entre atendimentos (buffer)
  - antecedência mínima
  - limite de dias à frente
- **Datas são gravadas com fuso** (`timestamptz`) e exibidas no fuso do salão (`America/Sao_Paulo`).
- **Imagem de produção:** `backend/Dockerfile` tem dois alvos. `dev` é usado pelo docker compose; `prod` é a imagem do Cloud Run, que não leva testes nem ferramentas de desenvolvimento.

## Deploy

Site no Cloudflare Pages, API no Google Cloud Run e banco no Neon, todos no plano gratuito. O passo a passo da configuração inicial e o dia a dia estão em [`deploy/README.md`](deploy/README.md).
