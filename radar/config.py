"""
Caminhos e janela de tempo. Tudo que é segredo vem do .env (ver .env.example).

Layout de data/ (fora do git — o pipeline recria):

    data/raw/<fonte>/<tendencia>.json   série mensal + documentos crus de cada coleta
    data/contexto/<indicador>.json      séries que não são de uma tendência (IBGE)
    data/classified/<tendencia>.json    documentos com o veredito da IA #1
    data/metrics/dimensoes.json         Tamanho e Aceleração por tendência
    data/narrativa/<tendencia>.json     saída da IA #2
    data/out/radar.json                 o payload publicado (o que a API serve sem banco)
    data/out/acoes.json                 decisões gravadas localmente quando não há banco
"""

from __future__ import annotations

import datetime as dt
import os
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

try:  # o .env é conveniência local; no GitHub Actions/Vercel as variáveis já vêm do ambiente
    from dotenv import load_dotenv

    load_dotenv(RAIZ / ".env")
except ImportError:
    pass

DIR_DATA = Path(os.getenv("RADAR_DATA", RAIZ / "data"))
DIR_RAW = DIR_DATA / "raw"
DIR_CONTEXTO = DIR_DATA / "contexto"
DIR_CLASSIFIED = DIR_DATA / "classified"
DIR_METRICS = DIR_DATA / "metrics"
DIR_NARRATIVA = DIR_DATA / "narrativa"
DIR_OUT = DIR_DATA / "out"
ARQUIVO_RADAR = Path(os.getenv("RADAR_JSON", DIR_OUT / "radar.json"))
ARQUIVO_ACOES = DIR_OUT / "acoes.json"

DATABASE_URL = os.getenv("DATABASE_URL")  # vazio = modo arquivo (dev local)

# Janela: 12 meses FECHADOS. O mês corrente fica fora — mês parcial parece
# queda e entraria na Aceleração como sinal (lição do Radar original).
MESES_JANELA = int(os.getenv("RADAR_MESES", "12"))


def meses_da_janela(hoje: dt.date | None = None, n: int = MESES_JANELA) -> list[str]:
    """['2025-12', ..., '2026-11'] — os n meses fechados antes de `hoje`."""
    hoje = hoje or dt.date.today()
    ano, mes = hoje.year, hoje.month
    saida = []
    for _ in range(n):
        mes -= 1
        if mes == 0:
            ano, mes = ano - 1, 12
        saida.append(f"{ano:04d}-{mes:02d}")
    return saida[::-1]


def limites_do_mes(mes: str) -> tuple[dt.date, dt.date]:
    ano, m = map(int, mes.split("-"))
    inicio = dt.date(ano, m, 1)
    fim = (dt.date(ano + (m == 12), m % 12 + 1, 1)) - dt.timedelta(days=1)
    return inicio, fim
