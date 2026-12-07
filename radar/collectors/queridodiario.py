"""
Querido Diário — diários oficiais municipais (Open Knowledge Brasil). Sem chave.

    GET https://api.queridodiario.org.br/gazettes
        querystring        simple query string; "frase entre aspas"
        published_since    AAAA-MM-DD (inclusivo)
        published_until    AAAA-MM-DD (inclusivo)
        size               1 basta: só usamos `total_gazettes`

O QUE ENTRA: só a SÉRIE (diários que citam o termo no mês). É o sinal mais
cedo do radar — a prefeitura regulamenta food truck antes de a imprensa
cobrir a moda.

O QUE NÃO ENTRA: os trechos. Diário oficial traz nome, CPF e endereço de
pessoa física (o próprio teste de 05/12/2026 devolveu o nome de uma
microempreendedora). O case proíbe dado pessoal, e anonimizar nome próprio
com regex não é confiável. Por isso nenhum documento desta fonte vira
evidência publicada nem vai para a IA.

Um termo por requisição, somando: o operador OU da API não se comportou de
forma confiável no teste. Um diário que cita dois termos conta duas vezes —
aceitável para tendência (o que importa é a direção), e documentado.
"""

from __future__ import annotations

import time

from radar import config
from radar.collectors.base import Coleta, get_json
from radar.tendencias import termos_para

FONTE = "queridodiario"
URL = "https://api.queridodiario.org.br/gazettes"
PAUSA = 1.0  # rajada longa dá 503 nesta API


def coletar(tendencia: dict, meses: list[str]) -> Coleta:
    termos = termos_para(tendencia, FONTE)
    serie: dict[str, float | None] = {}
    for mes in meses:
        inicio, fim = config.limites_do_mes(mes)
        total = 0
        try:
            for termo in termos:
                dados = get_json(URL, {
                    "querystring": termo,
                    "published_since": inicio.isoformat(),
                    "published_until": fim.isoformat(),
                    "size": 1,
                })
                total += int(dados.get("total_gazettes", 0))
                time.sleep(PAUSA)
            serie[mes] = total
        except Exception as e:  # mês que falhou fica None — nunca zero
            print(f"  [{FONTE}] {tendencia['id']} {mes}: falhou ({e}); mês fica sem dado", flush=True)
            serie[mes] = None
    return Coleta(fonte=FONTE, tendencia=tendencia["id"], unidade="contagem", serie=serie)
