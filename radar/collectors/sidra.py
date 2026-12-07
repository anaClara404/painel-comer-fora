"""
IBGE SIDRA — contexto macro, não é de nenhuma tendência. Sem chave.
Dois indicadores: IPCA (preço) e PMS (volume), ambos de alimentação fora de casa.

IPCA, tabela 7060, variável 63 (variação mensal, %), classificação 315:
    7433  1201. Alimentação fora do domicílio      (subgrupo)
    7434  1201001. Refeição
    7435  1201003. Lanche
    7440  1201048. Cerveja
(códigos conferidos na API em 05/12/2026)

Vai para o topo do painel: "comer fora ficou X% mais caro em 12 meses" é a
primeira pergunta de qualquer PM antes de olhar tendência.
"""

from __future__ import annotations

import json

from radar import config
from radar.collectors.base import get_json

URL = "https://apisidra.ibge.gov.br/values/t/7060/n1/all/v/63/p/last%20{n}/c315/{codigos}/f/c"

INDICADORES = {
    "7433": "alimentacao_fora_do_domicilio",
    "7434": "refeicao",
    "7435": "lanche",
}


def coletar_contexto(n_meses: int = 13) -> dict:
    """Grava data/contexto/ipca_fora_do_domicilio.json e devolve o conteúdo."""
    dados = get_json(URL.format(n=n_meses, codigos=",".join(INDICADORES)))
    series: dict[str, dict[str, float | None]] = {nome: {} for nome in INDICADORES.values()}
    for linha in dados[1:]:  # a primeira linha é o cabeçalho
        nome = INDICADORES.get(linha["D4C"])
        if not nome:
            continue
        mes = f"{linha['D3C'][:4]}-{linha['D3C'][4:]}"
        try:
            series[nome][mes] = float(linha["V"])
        except ValueError:  # "..." = sem dado
            series[nome][mes] = None

    def acumulado(serie: dict[str, float | None]) -> float | None:
        ultimos = [v for _, v in sorted(serie.items())][-12:]
        if len(ultimos) < 12 or any(v is None for v in ultimos):
            return None
        fator = 1.0
        for v in ultimos:
            fator *= 1 + v / 100
        return round((fator - 1) * 100, 2)

    saida = {
        "fonte": "IBGE/SIDRA, IPCA tabela 7060",
        "indicadores": {
            nome: {"serie": dict(sorted(s.items())), "acumulado_12m": acumulado(s)} for nome, s in series.items()
        },
    }
    config.DIR_CONTEXTO.mkdir(parents=True, exist_ok=True)
    (config.DIR_CONTEXTO / "ipca_fora_do_domicilio.json").write_text(
        json.dumps(saida, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return saida


# --- PMS: volume dos serviços de alimentação --------------------------------
# Pesquisa Mensal de Serviços, tabela 8688 (2022 = 100):
#   c11046 56726   Índice de VOLUME (receita deflacionada; o IPCA acima é preço)
#   c12355 56693   1.1.2 Alimentação (bares, restaurantes, lanchonetes)
#   v 11624        variação mês / mesmo mês do ano anterior, %
#   v 11626        variação acumulada em 12 meses, %
# (códigos conferidos na API em 07/12/2026; a PMS sai ~6 semanas depois do mês)
#
# Ao lado do IPCA responde a pergunta seguinte: comer fora ficou mais caro E as
# pessoas estão comendo fora mais ou menos?

URL_PMS = "https://apisidra.ibge.gov.br/values/t/8688/n1/all/v/11624,11626/p/last%20{n}/c11046/56726/c12355/56693/f/c"


def coletar_pms(n_meses: int = 13) -> dict:
    """Grava data/contexto/pms_alimentacao.json e devolve o conteúdo."""
    dados = get_json(URL_PMS.format(n=n_meses))
    por_variavel: dict[str, dict[str, float | None]] = {"11624": {}, "11626": {}}
    for linha in dados[1:]:
        if linha["D2C"] not in por_variavel:
            continue
        mes = f"{linha['D3C'][:4]}-{linha['D3C'][4:]}"
        try:
            por_variavel[linha["D2C"]][mes] = float(linha["V"])
        except ValueError:
            por_variavel[linha["D2C"]][mes] = None

    acum = dict(sorted(por_variavel["11626"].items()))
    com_dado = [m for m, v in acum.items() if v is not None]
    ultimo = com_dado[-1] if com_dado else None
    saida = {
        "fonte": "IBGE/SIDRA, Pesquisa Mensal de Serviços tabela 8688 (volume, serviços de alimentação)",
        "mes_referencia": ultimo,
        "acumulado_12m": acum[ultimo] if ultimo else None,
        "serie_vs_ano_anterior": dict(sorted(por_variavel["11624"].items())),
    }
    config.DIR_CONTEXTO.mkdir(parents=True, exist_ok=True)
    (config.DIR_CONTEXTO / "pms_alimentacao.json").write_text(json.dumps(saida, ensure_ascii=False, indent=2), encoding="utf-8")
    return saida
