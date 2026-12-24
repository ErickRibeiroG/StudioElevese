#!/usr/bin/env bash
# Prepara o Google Cloud para receber a API. Rode UMA vez, no Cloud Shell
# (o terminal que abre no próprio navegador, pelo ícone >_ do console do Google Cloud).
#
#   PROJECT_ID=seu-projeto bash setup-gcp.sh
#
# Pode rodar de novo sem problema: o que já existe é mantido.
# Ao final, mostra os valores para colar no GitHub e no Cloudflare.
set -euo pipefail

PROJECT_ID="${PROJECT_ID:?Defina PROJECT_ID. Ex.: PROJECT_ID=studio-elevese bash setup-gcp.sh}"
GITHUB_REPO="${GITHUB_REPO:-ErickRibeiroG/StudioElevese}"
REGION="southamerica-east1"
RUNTIME_SA="elevese-api@${PROJECT_ID}.iam.gserviceaccount.com"
DEPLOY_SA="github-deploy@${PROJECT_ID}.iam.gserviceaccount.com"

step() { printf '\n\033[1;35m== %s\033[0m\n' "$1"; }
exists() { "$@" >/dev/null 2>&1; }

gcloud config set project "$PROJECT_ID" >/dev/null
PROJECT_NUMBER="$(gcloud projects describe "$PROJECT_ID" --format='value(projectNumber)')"

step "1/6 Ativando os serviços do Google Cloud (leva 1-2 minutos)"
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com \
  iamcredentials.googleapis.com \
  sts.googleapis.com

step "2/6 Repositório das imagens da API (guarda só as 5 mais recentes)"
if ! exists gcloud artifacts repositories describe elevese --location="$REGION"; then
  gcloud artifacts repositories create elevese \
    --repository-format=docker --location="$REGION" \
    --description="Imagens da API do Studio Elevese"
fi
cat > /tmp/elevese-cleanup.json <<'JSON'
[
  {"name": "manter-5-recentes", "action": {"type": "Keep"},
   "mostRecentVersions": {"keepCount": 5}},
  {"name": "apagar-antigas", "action": {"type": "Delete"},
   "condition": {"olderThan": "7d"}}
]
JSON
gcloud artifacts repositories set-cleanup-policies elevese \
  --location="$REGION" --policy=/tmp/elevese-cleanup.json --no-dry-run --quiet >/dev/null

step "3/6 Contas de serviço (uma para a API rodar, outra para o GitHub fazer o deploy)"
exists gcloud iam service-accounts describe "$RUNTIME_SA" ||
  gcloud iam service-accounts create elevese-api --display-name="API Studio Elevese (execução)"
exists gcloud iam service-accounts describe "$DEPLOY_SA" ||
  gcloud iam service-accounts create github-deploy --display-name="GitHub Actions (deploy)"

step "4/6 Segredos (Secret Manager)"
if exists gcloud secrets describe database-url; then
  echo "database-url já existe (mantido)."
else
  echo "Cole a connection string do Neon e tecle Enter (ela não aparece na tela):"
  read -rs DB_URL
  [[ "$DB_URL" == postgres* ]] || { echo "Isso não parece uma connection string do Neon."; exit 1; }
  # A API usa a conexão direta: o pooler do Neon não combina com o driver asyncpg.
  if [[ "$DB_URL" == *-pooler.* ]]; then
    DB_URL="${DB_URL/-pooler./.}"
    echo "Removi o '-pooler' do endereço (a API usa a conexão direta)."
  fi
  printf '%s' "$DB_URL" | gcloud secrets create database-url --data-file=- --replication-policy=automatic
fi
if exists gcloud secrets describe proxy-secret; then
  echo "proxy-secret já existe (mantido)."
else
  openssl rand -hex 32 | tr -d '\n' |
    gcloud secrets create proxy-secret --data-file=- --replication-policy=automatic
fi
for secret in database-url proxy-secret; do
  gcloud secrets add-iam-policy-binding "$secret" --quiet >/dev/null \
    --member="serviceAccount:$RUNTIME_SA" --role=roles/secretmanager.secretAccessor
done
# O deploy lê a URL do banco para aplicar as migrations.
gcloud secrets add-iam-policy-binding database-url --quiet >/dev/null \
  --member="serviceAccount:$DEPLOY_SA" --role=roles/secretmanager.secretAccessor

step "5/6 Permissões do deploy"
gcloud projects add-iam-policy-binding "$PROJECT_ID" --quiet --condition=None >/dev/null \
  --member="serviceAccount:$DEPLOY_SA" --role=roles/run.admin
gcloud artifacts repositories add-iam-policy-binding elevese --location="$REGION" --quiet >/dev/null \
  --member="serviceAccount:$DEPLOY_SA" --role=roles/artifactregistry.writer
# Permite ao deploy publicar a API "como" a conta de execução.
gcloud iam service-accounts add-iam-policy-binding "$RUNTIME_SA" --quiet >/dev/null \
  --member="serviceAccount:$DEPLOY_SA" --role=roles/iam.serviceAccountUser

step "6/6 Login do GitHub Actions sem chave (Workload Identity Federation)"
exists gcloud iam workload-identity-pools describe github --location=global ||
  gcloud iam workload-identity-pools create github --location=global --display-name="GitHub"
# Só aceita o repositório do projeto, e só a partir da branch main.
exists gcloud iam workload-identity-pools providers describe github \
  --location=global --workload-identity-pool=github ||
  gcloud iam workload-identity-pools providers create-oidc github \
    --location=global --workload-identity-pool=github --display-name="GitHub Actions" \
    --issuer-uri="https://token.actions.githubusercontent.com" \
    --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref" \
    --attribute-condition="assertion.repository == '${GITHUB_REPO}' && assertion.ref == 'refs/heads/main'"
gcloud iam service-accounts add-iam-policy-binding "$DEPLOY_SA" --quiet >/dev/null \
  --role=roles/iam.workloadIdentityUser \
  --member="principalSet://iam.googleapis.com/projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/github/attribute.repository/${GITHUB_REPO}"

PROVIDER="projects/${PROJECT_NUMBER}/locations/global/workloadIdentityPools/github/providers/github"
cat <<EOF

$(printf '\033[1;32m')Pronto!$(printf '\033[0m')

No GitHub (repositório > Settings > Secrets and variables > Actions > aba Variables),
crie estas 2 variáveis:

  GCP_PROJECT_ID                  = ${PROJECT_ID}
  GCP_WORKLOAD_IDENTITY_PROVIDER  = ${PROVIDER}

Para o Cloudflare, o PROXY_SECRET é mostrado com:

  gcloud secrets versions access latest --secret=proxy-secret; echo
EOF
