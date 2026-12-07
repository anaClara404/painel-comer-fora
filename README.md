# Radar Comer Fora

Radar de microtendências sociais e alimentares do Brasil, traduzidas em
**jogadas para o iFood Comer Fora**: onde cada tendência toca a jornada
(Descoberta → Reserva → Chegada → Consumo → Retorno), o que muda para o usuário
e para o restaurante, e qual experimento barato testa isso. O time de produto
registra a decisão (testar / acompanhar / descartar) e, depois, o resultado.

Protótipo para o case AI Builder. Só dados públicos; nenhum dado interno do
iFood, nenhum dado pessoal.

## Para quem e como medir

- **Quem usa:** PMs e growth do Comer Fora, na priorização semanal.
- **Métrica do radar:** % das tendências que viram experimento (`/api/painel → taxa_conversao`)
  e o tempo entre a tendência aparecer e alguém decidir.
- **Métrica de negócio:** a métrica principal de cada experimento (ex.: reservas de
  1 pessoa por semana), registrada como resultado da decisão.

## Arquitetura

```
GitHub Actions (cron)                    Vercel                      Neon (Postgres)
┌─────────────────────────┐      ┌──────────────────────┐      ┌──────────────────┐
│ diário: acumula RSS     │      │ public/  (CDN)       │      │ rodadas          │
│ semanal: coleta → IA #1 │─────▶│ api/index.py         │◀────▶│ tendencias (JSONB)│
│ → dimensões → IA #2     │upsert│  └ radar/api/app.py  │      │ acoes            │
│ → publica               │      │    (FastAPI)         │      │ resultados       │
└─────────────────────────┘      └──────────────────────┘      └──────────────────┘
```

| Etapa | Módulo | Saída |
|---|---|---|
| Coleta | `radar/collectors/` — MediaCloud (coleções BR), OpenAlex, RSS BR, Wikipédia | `data/raw/<fonte>/<tendencia>.json` |
| Contexto | `radar/collectors/sidra.py` — IPCA alimentação fora do domicílio (IBGE) | `data/contexto/` |
| IA #1 | `radar/classify/relevancia.py` — DeepSeek flash, filtra ruído | `data/classified/` |
| Dimensões | `radar/series/dimensoes.py` — Tamanho e Aceleração | `data/metrics/dimensoes.json` |
| IA #2 | `radar/narrativa/` — DeepSeek pro, jogadas + validação ([docs/campos-ia2.md](docs/campos-ia2.md)) | `data/narrativa/` |
| Publicação | `radar/publish/publicar.py` | Postgres ou `data/out/radar.json` |
| API | `radar/api/app.py` | 6 rotas, 2 de escrita |
| Front | `public/` — HTML + JS sem build | matriz, tabela, detalhe, decisão |

As tendências ficam em `radar/tendencias/*.yaml` (uma por arquivo).

## Rodar local (sem banco)

```bash
python -m venv venv
venv\Scripts\activate                     # Windows
pip install -r requirements-pipeline.txt
copy .env.example .env                    # e preencha as chaves

python -u -m radar.pipeline tudo          # coleta → IA #1 → dimensões → IA #2 → publica
uvicorn radar.api.app:app --reload        # http://localhost:8000 (API + front)
```

Sem `DATABASE_URL`, tudo fica em `data/out/` (radar e decisões). Para ver o
front sem rodar nada: `http://localhost:8000/?mock=1` (dados de exemplo).

Etapas avulsas: `python -m radar.pipeline coletar --fonte mediacloud --tendencia comer_na_rua`,
`... classificar`, `... dimensoes`, `... narrativa`, `... publicar`.

Testes: `python -m pytest -q`

## Deploy (grátis)

1. **Neon** — crie o projeto, copie a connection string *pooled* e rode
   `psql "<url>" -f radar/db/schema.sql`.
2. **Vercel** — importe o repositório (framework: Other). Variáveis:
   `DATABASE_URL`, `RADAR_TOKEN_ESCRITA` (opcional). O front sai de `public/` e
   `/api/*` vai para `api/index.py`. Confira no primeiro deploy que
   `/api/health` responde.
3. **GitHub Actions** — em *Settings → Secrets*: `DEEPSEEK_API_KEY`,
   `MEDIACLOUD_API_KEY`, `OPENALEX_API_KEY`, `DATABASE_URL`; em *Variables*:
   `DEEPSEEK_MODELO_IA1`, `DEEPSEEK_MODELO_IA2`, `MEDIACLOUD_COLECOES`. Rode
   `rodada-semanal` manualmente uma vez (*Run workflow*).

## Riscos e como foram tratados

| Risco | Tratamento |
|---|---|
| IA inventa tendência ou número | evidência obrigatória por bloco, IDs conferidos; número fora das evidências é barrado (R3, R6) |
| Dado interno do iFood | o briefing não tem número; o validador barra número que não veio das evidências |
| Dado pessoal | Querido Diário (diários oficiais) ficou de fora: trazem nome/CPF e não podem ir para uma IA externa; sem a IA filtrar, a contagem era ruído. O trecho de matéria só vai para a IA, nunca é publicado; validador barra CPF, e-mail, telefone |
| Mês parcial parecer queda | janela só com meses fechados |
| Falha de API parecer queda | mês sem dado é `None`, nunca zero |
| Radar encolher em silêncio | tendência reprovada fica `bloqueado` e aparece em `/api/health` |
| Spam no link público | o link é aberto de propósito (o case pede que qualquer pessoa use do começo ao fim); `RADAR_TOKEN_ESCRITA`, se definida, passa a exigir um código para gravar e excluir (não é autenticação) |
| Tamanho enviesado por fonte única | Tamanho é relativo por fonte; tendência que é a única numa fonte ganha 100 nela — limitação conhecida |
| RSS sem passado | acervo diário versionado; a série RSS começa no primeiro dia de coleta |

## Fontes

| Fonte | O que mede | Chave |
|---|---|---|
| MediaCloud (coleções brasileiras) | share de notícias | sim (grátis) |
| OpenAlex | publicações científicas | opcional |
| RSS (Folha, g1, Veja SP, CNN Brasil, Exame, Mercado & Consumo) | imprensa BR | não |
| Wikipédia (pt) | visualizações mensais de verbetes (Food truck, Comida de rua); só série, sem evidência | não |
| IBGE SIDRA | IPCA de alimentação fora do domicílio (preço) e PMS, volume dos serviços de alimentação | não |
