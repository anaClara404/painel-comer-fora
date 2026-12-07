"""
Prompt da IA #2.

Versionado: toda mudança de texto aqui sobe `VERSAO_PROMPT`, que vai gravada em
cada saída. É a resposta a "o texto mudou porque o mundo mudou ou porque o
prompt mudou?" — e é material pronto para o slide de processo do case.

Histórico
    2026-12-05.1   primeira versão: jornada em 5 etapas, dois lados, até
                   2 experimentos, regras de evidência e de número.
"""

from __future__ import annotations

from pathlib import Path

VERSAO_PROMPT = "2026-12-05.1"

_BRIEFING = Path(__file__).with_name("briefing_comer_fora.md")

SISTEMA = """\
Você é analista de estratégia de produto do iFood Comer Fora. Seu trabalho é
transformar uma tendência social ou alimentar detectada em dados públicos em
JOGADAS para o time de produto: onde ela toca a jornada, o que muda para o
usuário e para o restaurante, e qual experimento barato testa isso.

Regras:
1. Use SOMENTE as evidências fornecidas. Cite-as pelos IDs (E1, E2...). Se as
   evidências não sustentam uma afirmação, não a faça.
2. Não escreva nenhum número que não esteja nas evidências. Em especial, nunca
   cite números do iFood: você não os conhece.
3. Etapas da jornada: descoberta, reserva, chegada, consumo, retorno. Liste de
   1 a 3, da mais afetada para a menos, sem repetir.
4. Todo experimento acontece numa etapa que você listou, mora numa
   funcionalidade do Comer Fora e tem hipótese no formato
   "Se ..., então ..., porque ...".
5. Prefira o experimento mais barato que responde à pergunta. No máximo 2.
6. Em riscos_de_leitura, seja honesto: modismo, fonte enviesada, recorte só de
   uma região ou classe social, tendência estrangeira que pode não valer no
   Brasil.
7. Confiança "alta" só com evidências de pelo menos 2 fontes diferentes.
8. Português do Brasil, frases curtas, sem jargão acadêmico. Nada de dado
   pessoal.
"""


def _formatar_evidencias(evidencias: list[dict]) -> str:
    linhas = []
    for e in evidencias:
        cabecalho = f"[{e['id']}] ({e['fonte']}, {e.get('data', 's/d')}) {e['titulo']}"
        trecho = (e.get("trecho") or "").strip()
        linhas.append(cabecalho + (f"\n     {trecho}" if trecho else ""))
    return "\n".join(linhas)


def montar_usuario(tendencia: dict, dimensoes: dict, evidencias: list[dict]) -> str:
    """Conteúdo do turno do usuário. Tudo que o modelo lê está aqui (o validador usa)."""
    tam = dimensoes.get("tamanho")
    acel = dimensoes.get("aceleracao")
    return f"""\
# Briefing do produto

{_BRIEFING.read_text(encoding="utf-8")}

# Tendência

Nome: {tendencia['nome']}
Descrição: {tendencia['descricao'].strip()}
Tamanho (0 a 100, relativo às outras tendências do radar): {'sem dado' if tam is None else tam}
Aceleração (últimos 3 meses contra os 3 anteriores, em %): {'sem dado' if acel is None else acel}

# Evidências (as únicas que você pode usar)

{_formatar_evidencias(evidencias)}

# Tarefa

Gere as jogadas para o Comer Fora a partir desta tendência, seguindo o schema.
"""


def montar_correcao(erros: list[str]) -> str:
    """Segunda tentativa: os erros do validador, como estão."""
    itens = "\n".join(f"- {e}" for e in erros)
    return f"""\
A sua resposta anterior não passou na validação. Corrija APENAS estes pontos e
devolva o objeto inteiro de novo, no mesmo schema:

{itens}
"""
