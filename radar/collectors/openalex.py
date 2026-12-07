"""
OpenAlex — produção científica. Sem chave funciona, mas a cota anônima é
compartilhada por IP; com `OPENALEX_API_KEY` (grátis em openalex.org/settings/api)
a cota é sua.

    GET https://api.openalex.org/works
        filter=title_and_abstract.search:<busca>,from_publication_date:..,to_publication_date:..
        per_page=1  → só `meta.count` (série)

`OPENALEX_PAIS=BR` restringe a trabalhos com autor em instituição brasileira.
Deixe vazio para tendências de nicho: o recorte BR zera a série.
"""

from __future__ import annotations

import os

from radar import config
from radar.collectors.base import Coleta, Documento, get_json
from radar.tendencias import termos_para

FONTE = "openalex"
URL = "https://api.openalex.org/works"
DOCS_POR_TENDENCIA = 25


def _busca(tendencia: dict) -> str:
    # A busca do OpenAlex aceita OR em maiúsculas. Vírgula separaria filtros: fora.
    return " OR ".join(t.replace(",", " ") for t in termos_para(tendencia, FONTE))


def resumo(indice: dict | None, limite: int = 600) -> str:
    """O OpenAlex guarda o resumo como índice invertido {palavra: [posições]}; remonta o texto."""
    if not indice:
        return ""
    posicoes = {p: palavra for palavra, ps in indice.items() for p in ps}
    texto = " ".join(posicoes[p] for p in sorted(posicoes))
    return texto[:limite] + ("…" if len(texto) > limite else "")


def _params(filtro: str, **extra) -> dict:
    p = {"filter": filtro, **extra}
    if chave := os.getenv("OPENALEX_API_KEY"):
        p["api_key"] = chave
    return p


def _filtro(busca: str, inicio, fim) -> str:
    partes = [f"title_and_abstract.search:{busca}", f"from_publication_date:{inicio}", f"to_publication_date:{fim}"]
    if pais := os.getenv("OPENALEX_PAIS"):
        partes.append(f"authorships.institutions.country_code:{pais}")
    return ",".join(partes)


def coletar(tendencia: dict, meses: list[str]) -> Coleta:
    busca = _busca(tendencia)
    serie: dict[str, float | None] = {}
    for mes in meses:
        inicio, fim = config.limites_do_mes(mes)
        try:
            dados = get_json(URL, _params(_filtro(busca, inicio, fim), per_page=1, select="id"))
            serie[mes] = int(dados["meta"]["count"])
        except Exception as e:
            print(f"  [{FONTE}] {tendencia['id']} {mes}: falhou ({e})", flush=True)
            serie[mes] = None

    # Documentos: os mais citados da janela inteira — candidatos a evidência.
    inicio, _ = config.limites_do_mes(meses[0])
    _, fim = config.limites_do_mes(meses[-1])
    docs: list[Documento] = []
    try:
        dados = get_json(URL, _params(
            _filtro(busca, inicio, fim),
            per_page=DOCS_POR_TENDENCIA,
            sort="cited_by_count:desc",
            select="id,doi,title,publication_date,abstract_inverted_index",
        ))
        for w in dados.get("results", []):
            if not w.get("title"):
                continue
            docs.append(Documento(
                fonte=FONTE, tendencia=tendencia["id"], titulo=w["title"],
                url=w.get("doi") or w["id"], data=w.get("publication_date") or "",
                trecho=resumo(w.get("abstract_inverted_index")),
            ))
    except Exception as e:
        print(f"  [{FONTE}] {tendencia['id']} documentos: falhou ({e})", flush=True)

    return Coleta(fonte=FONTE, tendencia=tendencia["id"], unidade="contagem", serie=serie, documentos=docs)
