# Deploy: como o sistema fica no ar

```
navegador ──► Cloudflare Pages ──► Cloud Run ──► Neon
              (site + repasse      (API em        (banco
               de /api/*)           Python)        Postgres)
```

- **Cloudflare Pages:** publica o site sozinho a cada push na `main`.
  - O arquivo `frontend/functions/api/[[path]].ts` repassa `/api/*` para a API.
  - Junto com cada pedido, envia o header secreto `X-Proxy-Secret`.
- **Cloud Run:** roda a API num container, na região de São Paulo.
  - Desliga quando ninguém usa (custo zero parado). A primeira visita depois de um tempo parado demora uns segundos.
  - Recusa (403) quem tentar acessar direto, sem o segredo.
- **Neon:** o banco. "Dorme" quando ocioso e acorda sozinho no próximo acesso.
- **GitHub Actions** (`.github/workflows/ci.yml`): a cada push, roda os testes.
  - Na `main`, se algo em `backend/` mudou, também aplica as migrations no Neon e publica a nova versão da API.

**Custo esperado: R$ 0** no volume do salão. O SMS de login entra depois, com o Twilio.

---

## Configuração inicial (uma vez só)

### 1. Banco: Neon

1. Crie a conta em https://neon.tech (dá para entrar com o GitHub).
2. Crie o projeto:
   - **Nome:** `studio-elevese`
   - **Postgres:** 16
   - **Região:** AWS São Paulo (`sa-east-1`)
3. No painel do projeto, clique em **Connect** para ver a connection string. Ela começa com `postgresql://`.
   - Confira se o endereço tem `sa-east-1` (São Paulo).
   - Se tiver `-pooler` no endereço, não tem problema: o script do passo 2 remove sozinho. A API usa a conexão direta, porque o driver dela (asyncpg) não combina com o pooler do Neon. Como a API não mantém conexões abertas, a conexão direta é suficiente.
   - **Não cole a connection string em chats nem salve em arquivo:** ela inclui a senha do banco. Copie só na hora em que o script do passo 2 pedir.

### 2. API: Google Cloud

1. Crie a conta em https://console.cloud.google.com.
   - É preciso cadastrar um cartão. O uso do salão fica dentro do plano grátis.
2. Crie um projeto. O ID do projeto aparece embaixo do nome, por exemplo `studio-elevese-123456`.
3. Abra o **Cloud Shell**, o ícone `>_` no topo do console.
4. Crie o arquivo do script:
   - Digite `nano setup-gcp.sh`.
   - Cole o conteúdo de [`setup-gcp.sh`](setup-gcp.sh).
   - Salve com `Ctrl+O`, `Enter` e saia com `Ctrl+X`.
5. Rode trocando pelo ID do seu projeto:
   ```bash
   PROJECT_ID=studio-elevese-123456 bash setup-gcp.sh
   ```
   O script pede a connection string do Neon e, ao final, mostra os valores dos próximos passos.
6. **Alerta de orçamento:**
   - No menu do console, vá em **Faturamento > Orçamentos e alertas > Criar orçamento**.
   - Defina R$ 10 por mês, com alertas em 50%, 90% e 100%.
   - O alerta só avisa por e-mail, não desliga nada. É a garantia de que você vai saber se algo sair do esperado.

### 3. GitHub: ligar o deploy automático

1. No repositório, vá em **Settings > Secrets and variables > Actions > aba Variables**.
2. Crie as 2 variáveis que o script mostrou: `GCP_PROJECT_ID` e `GCP_WORKLOAD_IDENTITY_PROVIDER`.
3. Para fazer o primeiro deploy:
   - Vá em **Actions > CI > Run workflow** (branch `main`).
   - Quando terminar, o resumo da execução mostra o endereço da API, por exemplo `https://elevese-api-xxxx.southamerica-east1.run.app`.
   - Guarde esse endereço para o passo 5.

> Não há chave do Google guardada no GitHub. O login é feito por *Workload Identity Federation*: o Google confia nos pedidos do GitHub Actions, mas só deste repositório e só da branch `main`.

### 4. Popular o banco de produção (seed)

Com o Docker aberto, rode na raiz do projeto, trocando os 3 valores:
- a URL do Neon, **sem o `-pooler`** (aqui ninguém remove por você);
- o telefone da **dona**, que vira a administradora;
- o nome da dona.

```bash
docker compose run --rm -e DATABASE_URL="URL-DO-NEON" -e ADMIN_PHONE="+55DDDNUMERO" -e ADMIN_NAME="Nome da dona" api python -m scripts.seed --exemplos
```

O comando cria as configurações do salão, o horário de atendimento padrão e os serviços de exemplo. Os preços dos exemplos são fictícios; quando o painel da dona ficar pronto, ela ajusta por lá.

### 5. Site: Cloudflare Pages

1. Crie a conta em https://dash.cloudflare.com.
2. Vá em **Workers & Pages > Create > Pages > Connect to Git** e escolha o repositório.
3. Configure o build:

   | Campo | Valor |
   |---|---|
   | Framework preset | `None` |
   | Root directory | `frontend` |
   | Build command | `npm run build` |
   | Build output directory | `dist` |

4. Em **Environment variables**, crie:

   | Nome | Valor | Tipo |
   |---|---|---|
   | `NODE_VERSION` | `24` | texto |
   | `API_ORIGIN` | o endereço do Cloud Run (passo 3) | texto |
   | `PROXY_SECRET` | o valor de `gcloud secrets versions access latest --secret=proxy-secret` no Cloud Shell | **secret** (Encrypt) |

5. Clique em **Save and Deploy**. O site fica em `https://<nome>.pages.dev`.

O domínio próprio (`.com.br`) pode ser ligado depois, em **Custom domains**, sem mudar nada no código.

### 6. Conferir

- `https://<nome>.pages.dev` mostra os serviços.
- Em **Agendar**, os horários aparecem.
- `https://<nome>.pages.dev/api/health` responde `{"status":"ok"}`.
- O endereço do Cloud Run acessado direto responde **403**. Isso é o esperado: só o Cloudflare tem o segredo.

---

## No dia a dia

- **Mudou o site:** faça push na `main`. O Cloudflare publica em 1 a 2 minutos.
- **Mudou a API:** faça push na `main`. O GitHub Actions testa, aplica as migrations e publica a API. Acompanhe na aba **Actions**.
- **Deu erro na API em produção:** no console do Google Cloud, abra **Cloud Run > elevese-api > Logs**.
- **Trocar a URL do banco:** no Cloud Shell, rode `gcloud secrets versions add database-url --data-file=-`, cole a nova URL e tecle `Ctrl+D`. Depois faça um novo deploy (**Run workflow**).
