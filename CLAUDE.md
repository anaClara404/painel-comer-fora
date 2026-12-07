# Contexto para o Claude

Projeto pessoal para o case **AI Builder — iFood Comer Fora** (processo seletivo; prazo de 3 dias; entrega = link funcionando + slide de processo com prompts, APIs e riscos). Critérios do case: diagnóstico do problema, solução funcionando de ponta a ponta, profundidade (interface + lógica + dados + IA), visão de negócio, domínio da solução.

## A ideia

Radar de microtendências sociais e alimentares do **Brasil**. A IA #2 traduz cada tendência em "jogadas" para o Comer Fora: as etapas da jornada afetadas (descoberta → reserva → chegada → consumo → retorno), o que muda para o usuário e para o restaurante, e experimentos com métrica. O time de produto ou de growth registra a decisão (testar / acompanhar / descartar) e depois o resultado. A métrica do próprio radar é a `taxa_conversao` em `/api/painel` (quanto das tendências vira experimento).

## Regras que não mudam

- **Escrito do zero.** Não copiar código, prompts, briefing ou dados do `radar-do-futuro-back`: aquele é um produto da Orbit para a Ambev.
- **Nada de dado interno do iFood nem dado pessoal** (regra do case). Por isso o Querido Diário entra só como contagem, porque os diários trazem nome e CPF, e o validador da IA #2 barra números que não estão nas evidências.
- **Deploy grátis, sem o GCP da empresa:** front + FastAPI na Vercel, Postgres no Neon, pipeline no GitHub Actions.
- **IA:** DeepSeek nas duas etapas (`radar/llm/deepseek.py`, API compatível com OpenAI, modo JSON + validação pydantic). IA #1 usa `deepseek-flash`, IA #2 `deepseek-v4-pro`. Os ids dos modelos ficam no `.env`.
- **Mês sem dado é `None`, nunca zero.** A janela de tempo só usa meses fechados.

## Estado em 07/12/2026

Funcionando e testado (32 testes): coleta real do IBGE/SIDRA (IPCA + PMS volume de alimentação, tabela 8688), OpenAlex (com resumo), Querido Diário, RSS, MediaCloud (coleções `34412257` e `38379250`, `language:pt`, trecho da matéria baixado por `radar/collectors/trecho.py` porque o plano grátis não dá o texto) e Wikipédia (pageviews de `termos.wikipedia`). IA #1 e IA #2 rodam no DeepSeek; saldo curto (~US$ 1,92), cada rodada completa custa poucos centavos — rodar a IA com parcimônia.

Última rodada: `comer_na_rua` e `comer_sozinho` publicadas; `jantar_mais_cedo` bloqueada (1 evidência: a imprensa BR fala de jantar cedo como conselho de saúde, não como mudança de comportamento). "happy hour" saiu dos termos: era 97% das matérias e media outra coisa.

Ainda falta:
1. Decidir o que fazer com `jantar_mais_cedo` (manter bloqueada como demonstração do validador, ou trocar a tendência) e com o Querido Diário (só mede `comer_na_rua`, então leva Tamanho 100 sempre).
2. Deploy na Vercel + Neon + Actions (o código já está num repositório público).
3. Slide de processo do case.

Limitação conhecida: quando uma tendência é a única medida numa fonte, ela leva Tamanho 100 nessa fonte.

## Como trabalhar aqui

- Rodar com `venv\Scripts\python -u -m ...`. Se o terminal quebrar acentos, use `PYTHONIOENCODING=utf-8`.
- Testes: `venv\Scripts\python -m pytest -q`
- Mudou texto do prompt da IA #2 → subir `VERSAO_PROMPT` em `radar/narrativa/prompt.py`.
- O vocabulário fechado (etapas, funcionalidades, decisões) é repetido em `radar/narrativa/campos.py`, `public/js/rotulos.js` e `radar/db/schema.sql`. Mudou em um, mude nos três.
- Detalhes: `README.md` e `docs/campos-ia2.md`.
