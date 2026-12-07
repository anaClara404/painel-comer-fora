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

Funcionando e testado (27 testes): coleta real do IBGE/SIDRA (IPCA + PMS volume de alimentação, tabela 8688), OpenAlex, Querido Diário, RSS, MediaCloud (coleções `34412257` Brazil - National e `38379250` Brazil - State & Local) e Wikipédia (pageviews dos verbetes em `termos.wikipedia`); IA #1 e IA #2 rodaram de verdade no DeepSeek (rodada completa custou ~US$ 0,02; o saldo é curto, ~US$ 2, então rodar a IA com parcimônia); API em modo arquivo servindo dado real.

Resultado da primeira rodada: só `comer_sozinho` publicou. `comer_na_rua` (2 evidências) e `jantar_mais_cedo` (0) foram bloqueadas por falta de evidência: o MediaCloud casa o termo no corpo da matéria, mas a IA #1 só vê o título; o OpenAlex traz ciência do mundo todo.

Ainda falta:
1. Melhorar a evidência das tendências bloqueadas (ver acima).
2. Primeiro commit + GitHub, deploy na Vercel + Neon + Actions.
3. Slide de processo do case.

Limitação conhecida: quando uma tendência é a única medida numa fonte, ela leva Tamanho 100 nessa fonte.

## Como trabalhar aqui

- Rodar com `venv\Scripts\python -u -m ...`. Se o terminal quebrar acentos, use `PYTHONIOENCODING=utf-8`.
- Testes: `venv\Scripts\python -m pytest -q`
- Mudou texto do prompt da IA #2 → subir `VERSAO_PROMPT` em `radar/narrativa/prompt.py`.
- O vocabulário fechado (etapas, funcionalidades, decisões) é repetido em `radar/narrativa/campos.py`, `public/js/rotulos.js` e `radar/db/schema.sql`. Mudou em um, mude nos três.
- Detalhes: `README.md` e `docs/campos-ia2.md`.
