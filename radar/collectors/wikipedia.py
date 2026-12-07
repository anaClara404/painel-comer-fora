"""
Wikipédia em português — visualizações mensais de verbetes. Sem chave.

Mede INTERESSE do público: quantas vezes por mês alguém abriu o verbete
"Food truck" ou "Comida de rua" na pt.wikipedia. Não tem documento citável, então
não vira evidência para a IA, só entra na série (Tamanho e Aceleração).

Os verbetes vêm do YAML da tendência, em `termos.wikipedia` (título exato do
verbete). Tendência sem verbete que a represente bem não lista `wikipedia` nas
fontes: um verbete genérico ("Solidão" para "comer sozinho") mediria outra coisa.

    API: wikimedia.org/api/rest_v1/metrics/pageviews/per-article
    agent=user (exclui robôs conhecidos), all-access (desktop + celular)

Série = soma das visualizações dos verbetes no mês. Mês que a API não devolve
para nenhum verbete fica `None`.

A Wikimedia limita clientes sem identificação (429). Por isso: pausa entre
verbetes, o backoff do `get_json`, e um User-Agent com contato, que pode ser
trocado por RADAR_CONTATO_UA (ex.: a URL do repositório).
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from urllib.parse import quote

from radar import config
from radar.collectors.base import USER_AGENT, Coleta, get_json

FONTE = "wikipedia"
URL = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/pt.wikipedia/all-access/user/{artigo}/monthly/{inicio}/{fim}"
PAUSA = 1.5


def _cabecalho() -> dict:
    contato = os.getenv("RADAR_CONTATO_UA")
    return {"User-Agent": f"{USER_AGENT} {contato}" if contato else USER_AGENT}


def artigos_de(tendencia: dict) -> list[str]:
    artigos = tendencia["termos"].get(FONTE)
    if not artigos:
        raise ValueError(f"{tendencia['id']}: lista 'wikipedia' nas fontes mas não tem termos.wikipedia")
    return artigos


def coletar(tendencia: dict, meses: list[str]) -> Coleta:
    inicio, _ = config.limites_do_mes(meses[0])
    _, fim = config.limites_do_mes(meses[-1])
    soma: dict[str, int] = defaultdict(int)

    for i, artigo in enumerate(artigos_de(tendencia)):
        if i:
            time.sleep(PAUSA)
        url = URL.format(artigo=quote(artigo.replace(" ", "_"), safe=""), inicio=inicio.strftime("%Y%m%d00"), fim=fim.strftime("%Y%m%d00"))
        try:
            dados = get_json(url, headers=_cabecalho(), espera=6.0)
        except Exception as e:  # um verbete fora do ar não zera a série dos outros
            print(f"  [{FONTE}] {artigo}: falhou ({e})", flush=True)
            continue
        for item in dados.get("items", []):
            ts = item["timestamp"]  # AAAAMMDDHH
            soma[f"{ts[:4]}-{ts[4:6]}"] += item["views"]

    serie = {m: (soma[m] if m in soma else None) for m in meses}
    return Coleta(fonte=FONTE, tendencia=tendencia["id"], unidade="visualizacoes", serie=serie)
