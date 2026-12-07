"""
Validação da saída da IA #2.

O pydantic de `campos.py` garante a FORMA (campos e enums). Este módulo garante o
resto, e cada regra existe por um risco concreto:

  R1 tamanho        texto longo quebra o card do painel e esconde a ideia
  R2 quantidade     3 experimentos rasos valem menos que 1 bom
  R3 evidência      todo bloco cita evidência, e só IDs que existem na entrada
                    → é o que impede a IA de "inventar tendência"
  R4 jornada        etapa sem repetição; experimento só em etapa listada
  R5 hipótese       "Se ..., então ..." — sem isso não é testável
  R6 números        número na saída que não está nas evidências é inventado.
                    Inclui o risco mais sério do case: a IA "lembrar" de um
                    número do iFood (regra: nada de dado interno)
  R7 dado pessoal   CPF, CNPJ, e-mail, telefone não podem sair no texto
  R8 confiança      "alta" exige evidência de pelo menos 2 fontes diferentes

`validar()` devolve a lista de erros (vazia = aprovado). Os erros voltam para
o modelo como estão escritos, então estão escritos para o modelo entender.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable

from radar.narrativa.campos import (
    DURACAO_SEMANAS,
    LIMITES_LISTA,
    LIMITES_TEXTO,
    JogadasComerFora,
)

# Número "de negócio": percentual, dinheiro, ou número seguido de escala.
# Número solto pequeno ("2 experimentos", "3 meses") não entra — é linguagem.
_NUMERO_DE_NEGOCIO = re.compile(
    r"(R\$\s?\d[\d.,]*"
    r"|\d[\d.,]*\s?%"
    r"|\d[\d.,]*\s?(?:mil|mi|milh[õo]es|milh[ãa]o|bi|bilh[õo]es|bilh[ãa]o|k)\b"
    r"|\b\d{3,}[\d.,]*\b)",
    re.IGNORECASE,
)

_DADO_PESSOAL = {
    "CPF": re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"),
    "CNPJ": re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b"),
    "e-mail": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"),
    "telefone": re.compile(r"\(?\b\d{2}\)?\s?9?\d{4}-?\d{4}\b"),
}

# Anos (2024, 2025...) e a própria duração não são "números de negócio".
_ANO = re.compile(r"^(19|20)\d{2}$")


def _normalizar_numero(texto: str) -> str:
    return re.sub(r"[^\d]", "", texto)


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn").lower()


def _textos(j: JogadasComerFora) -> Iterable[tuple[str, str]]:
    """(caminho, texto) de todo texto livre da saída."""
    yield "frase_produto", j.frase_produto
    for i, e in enumerate(j.etapas):
        yield f"etapas[{i}].porque", e.porque
    yield "usuario.quem", j.usuario.quem
    yield "usuario.dor_ou_desejo", j.usuario.dor_ou_desejo
    yield "restaurante.perfil", j.restaurante.perfil
    yield "restaurante.oportunidade", j.restaurante.oportunidade
    yield "restaurante.barreira", j.restaurante.barreira
    for i, x in enumerate(j.experimentos):
        p = f"experimentos[{i}]"
        yield f"{p}.titulo", x.titulo
        yield f"{p}.hipotese", x.hipotese
        yield f"{p}.mecanica", x.mecanica
        yield f"{p}.piloto", x.piloto
        for k, m in enumerate([x.metrica_principal, *x.metricas_guarda]):
            yield f"{p}.metrica[{k}].nome", m.nome
            yield f"{p}.metrica[{k}].definicao", m.definicao
    for i, r in enumerate(j.riscos_de_leitura):
        yield f"riscos_de_leitura[{i}]", r
    yield "justificativa_confianca", j.justificativa_confianca


def _limite_texto(caminho: str) -> int | None:
    # "experimentos[0].metrica[1].nome" -> "metrica.nome"; "etapas[2].porque" -> "etapas.porque"
    chave = re.sub(r"\[\d+\]", "", caminho)
    if ".metrica." in chave:
        chave = "metrica." + chave.rsplit(".", 1)[1]
    return LIMITES_TEXTO.get(chave)


def validar(
    j: JogadasComerFora,
    evidencias: dict[str, dict],
    texto_entrada: str = "",
) -> list[str]:
    """
    `evidencias`: id -> {"fonte": ..., "titulo": ..., "trecho": ...}, exatamente
    o que foi para o prompt. `texto_entrada`: tudo o que o modelo leu (para R6).
    """
    erros: list[str] = []

    # R1 — tamanho
    for caminho, texto in _textos(j):
        limite = _limite_texto(caminho)
        if not texto.strip():
            erros.append(f"{caminho}: está vazio.")
        elif limite and len(texto) > limite:
            erros.append(f"{caminho}: tem {len(texto)} caracteres; o máximo é {limite}. Encurte sem perder a ideia.")

    # R2 — quantidade
    def _qtd(nome: str, n: int, chave: str | None = None) -> None:
        lo, hi = LIMITES_LISTA[chave or nome]
        if not lo <= n <= hi:
            erros.append(f"{nome}: tem {n} itens; deve ter de {lo} a {hi}.")

    _qtd("etapas", len(j.etapas))
    _qtd("experimentos", len(j.experimentos))
    _qtd("riscos_de_leitura", len(j.riscos_de_leitura))
    for i, x in enumerate(j.experimentos):
        _qtd(f"experimentos[{i}].metricas_guarda", len(x.metricas_guarda), "metricas_guarda")
        lo, hi = DURACAO_SEMANAS
        if not lo <= x.duracao_semanas <= hi:
            erros.append(f"experimentos[{i}].duracao_semanas: {x.duracao_semanas}; deve ficar entre {lo} e {hi}.")

    # R3 — evidência
    blocos_com_evidencia = [(f"etapas[{i}]", e.evidencias) for i, e in enumerate(j.etapas)]
    blocos_com_evidencia += [("usuario", j.usuario.evidencias), ("restaurante", j.restaurante.evidencias)]
    citadas: set[str] = set()
    for nome, ids in blocos_com_evidencia:
        _qtd(f"{nome}.evidencias", len(ids), "evidencias")
        for eid in ids:
            if eid not in evidencias:
                erros.append(f"{nome}.evidencias: '{eid}' não existe. Use só os IDs da lista de evidências.")
            citadas.add(eid)

    # R4 — jornada
    etapas = [e.etapa for e in j.etapas]
    if len(etapas) != len(set(etapas)):
        erros.append("etapas: há etapa repetida. Junte os motivos numa etapa só.")
    for i, x in enumerate(j.experimentos):
        if x.etapa not in etapas:
            erros.append(f"experimentos[{i}].etapa: '{x.etapa}' não está entre as etapas listadas ({', '.join(etapas)}).")

    # R5 — hipótese testável
    for i, x in enumerate(j.experimentos):
        h = _sem_acento(x.hipotese.strip())
        if not h.startswith("se ") or "entao" not in h:
            erros.append(f"experimentos[{i}].hipotese: escreva no formato 'Se ..., então ..., porque ...'.")

    # R6 — números inventados
    numeros_entrada = {_normalizar_numero(m.group()) for m in _NUMERO_DE_NEGOCIO.finditer(texto_entrada)}
    for caminho, texto in _textos(j):
        for m in _NUMERO_DE_NEGOCIO.finditer(texto):
            bruto = m.group().strip()
            digitos = _normalizar_numero(bruto)
            if not digitos or _ANO.match(digitos):
                continue
            if digitos not in numeros_entrada:
                erros.append(
                    f"{caminho}: o número '{bruto}' não aparece nas evidências. "
                    "Não cite números que não estejam nelas — em especial, nenhum número do iFood."
                )

    # R7 — dado pessoal
    for caminho, texto in _textos(j):
        for tipo, padrao in _DADO_PESSOAL.items():
            if padrao.search(texto):
                erros.append(f"{caminho}: parece conter {tipo}. Remova qualquer dado pessoal.")

    # R8 — confiança alta exige diversidade de fonte
    if j.confianca == "alta":
        fontes = {evidencias[e]["fonte"] for e in citadas if e in evidencias}
        if len(fontes) < 2:
            erros.append("confianca: 'alta' exige evidências citadas de pelo menos 2 fontes diferentes. Use 'media'.")

    return erros
