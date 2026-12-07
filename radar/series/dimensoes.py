"""
Tamanho e Aceleração de cada tendência — versão enxuta e explicável.

Por fonte f e tendência t, com a série mensal s(t, f):

    nivel(t, f)       = média dos 3 últimos meses com dado
    tamanho(t, f)     = 100 × nivel(t, f) / max_t' nivel(t', f)     (0 a 100, relativo ao radar)
    aceleracao(t, f)  = 100 × (média 3 últimos / média 3 anteriores − 1), limitada a ±100

    Tamanho(t)    = média de tamanho(t, f) nas fontes com dado
    Aceleração(t) = média de aceleracao(t, f) nas fontes com dado

Fonte sem dado não entra na média (None ≠ 0). Base anterior zero → aceleração
da fonte é None (não dá para dividir; "de 0 para 3" não é +∞%).

O Radar original calibra âncoras por ecossistema; aqui o Tamanho é relativo às
tendências do próprio radar. É mais simples de explicar em 8 minutos e
suficiente para ordenar prioridade — a limitação vai no slide de riscos.

    python -m radar.series.dimensoes
"""

from __future__ import annotations

import json
from statistics import mean

from radar import config
from radar.collectors import FONTES
from radar.collectors.base import ler_coleta
from radar.tendencias import carregar_tendencias

TETO_ACELERACAO = 100.0


def _valores(serie: dict[str, float | None]) -> list[float]:
    return [v for _, v in sorted(serie.items()) if v is not None]


def _nivel(serie) -> float | None:
    v = _valores(serie)
    return mean(v[-3:]) if len(v) >= 3 else None


def _aceleracao(serie) -> float | None:
    v = _valores(serie)
    if len(v) < 6:
        return None
    recente, anterior = mean(v[-3:]), mean(v[-6:-3])
    if anterior == 0:
        return None
    return max(-TETO_ACELERACAO, min(TETO_ACELERACAO, 100 * (recente / anterior - 1)))


def calcular() -> dict[str, dict]:
    tendencias = carregar_tendencias()
    series = {(t["id"], f): (ler_coleta(f, t["id"]) or {}).get("serie") for t in tendencias for f in FONTES}

    maximos = {}
    for f in FONTES:
        niveis = [n for t in tendencias if (s := series[(t["id"], f)]) and (n := _nivel(s)) is not None]
        maximos[f] = max(niveis) if niveis else None

    saida = {}
    for t in tendencias:
        tamanhos, aceleracoes, por_fonte = [], [], {}
        for f in FONTES:
            s = series[(t["id"], f)]
            if not s:
                continue
            nivel, acel = _nivel(s), _aceleracao(s)
            tam = 100 * nivel / maximos[f] if nivel is not None and maximos[f] else None
            por_fonte[f] = {"tamanho": tam, "aceleracao": acel}
            if tam is not None:
                tamanhos.append(tam)
            if acel is not None:
                aceleracoes.append(acel)
        saida[t["id"]] = {
            "tamanho": round(mean(tamanhos), 1) if tamanhos else None,
            "aceleracao": round(mean(aceleracoes), 1) if aceleracoes else None,
            "por_fonte": por_fonte,
        }

    config.DIR_METRICS.mkdir(parents=True, exist_ok=True)
    (config.DIR_METRICS / "dimensoes.json").write_text(json.dumps(saida, ensure_ascii=False, indent=2), encoding="utf-8")
    return saida


if __name__ == "__main__":
    for tid, d in calcular().items():
        print(f"{tid}: tamanho={d['tamanho']} aceleracao={d['aceleracao']}")
