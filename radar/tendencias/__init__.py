"""
As microtendências do radar: um YAML por tendência nesta pasta.

Formato:

    id: comer_sozinho                 # = nome do arquivo
    nome: Comer sozinho, sem constrangimento
    descricao: >                      # o que é a tendência; vai para a IA #2
      ...
    por_que_importa: >                # por que entrou no radar (contexto humano; NÃO vai para a IA)
      ...
    termos:                           # termos por fonte; `padrao` vale para quem não tem bloco próprio
      padrao:   ['"comer sozinho"', ...]
      openalex: ['"solo dining"', ...]
      wikipedia: [Food truck]         # título exato do verbete; sem fallback para `padrao`
    fontes: [mediacloud, openalex, rss]

`por_que_importa` não vai para a IA de propósito: é a hipótese de quem montou
o radar, e passá-la ao modelo o ancoraria nela. A IA chega às jogadas pelas
evidências.
"""

from __future__ import annotations

from pathlib import Path

import yaml

_PASTA = Path(__file__).parent
_OBRIGATORIOS = ("id", "nome", "descricao", "termos", "fontes")


def carregar_tendencias() -> list[dict]:
    tendencias = []
    for arq in sorted(_PASTA.glob("*.yaml")):
        t = yaml.safe_load(arq.read_text(encoding="utf-8"))
        faltando = [c for c in _OBRIGATORIOS if c not in t]
        if faltando:
            raise ValueError(f"{arq.name}: faltam {faltando}")
        if t["id"] != arq.stem:
            raise ValueError(f"{arq.name}: id '{t['id']}' difere do nome do arquivo")
        if "padrao" not in t["termos"]:
            raise ValueError(f"{arq.name}: termos.padrao é obrigatório")
        tendencias.append(t)
    return tendencias


def termos_para(tendencia: dict, fonte: str) -> list[str]:
    return tendencia["termos"].get(fonte) or tendencia["termos"]["padrao"]
