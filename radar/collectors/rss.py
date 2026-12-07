"""
RSS de veículos brasileiros — a fonte de imprensa BR sem chave.

O problema do RSS: ele só mostra os últimos ~10 a 100 itens. Não há passado.
Por isso a coleta é em DOIS tempos:

  1. `acumular()`  roda TODO DIA (GitHub Actions) e acrescenta os itens novos de
                   cada feed ao acervo `data/raw/rss/acervo.jsonl` (sem repetir link).
                   O acervo é versionado no git: é ele que dá memória à fonte.
  2. `coletar()`   roda na rodada semanal: casa os termos de cada tendência no
                   título+resumo do acervo e monta série e documentos.

Consequência honesta: a série desta fonte começa no dia em que o acervo
começou. Nos primeiros meses ela é curta e a Aceleração dela é `None`.

Feeds em `feeds.yaml` (conferidos em 05/12/2026).
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import yaml

from radar import config
from radar.collectors.base import USER_AGENT, Coleta, Documento
from radar.tendencias import termos_para

FONTE = "rss"
ACERVO = config.DIR_RAW / FONTE / "acervo.jsonl"
FEEDS = Path(__file__).with_name("feeds.yaml")
DOCS_POR_TENDENCIA = 40


def _norm(texto: str) -> str:
    texto = unicodedata.normalize("NFD", texto or "")
    return "".join(c for c in texto if unicodedata.category(c) != "Mn").lower()


def _sem_html(texto: str) -> str:
    return re.sub(r"<[^>]+>", " ", texto or "").strip()


def acumular() -> int:
    """Baixa os feeds e acrescenta os itens novos ao acervo. Devolve quantos entraram."""
    import feedparser

    ACERVO.parent.mkdir(parents=True, exist_ok=True)
    vistos = set()
    if ACERVO.exists():
        for linha in ACERVO.read_text(encoding="utf-8").splitlines():
            vistos.add(json.loads(linha)["url"])

    novos = 0
    feeds = yaml.safe_load(FEEDS.read_text(encoding="utf-8"))["feeds"]
    with ACERVO.open("a", encoding="utf-8") as f:
        for feed in feeds:
            try:
                parsed = feedparser.parse(feed["url"], agent=USER_AGENT)
            except Exception as e:
                print(f"  [rss] {feed['veiculo']}: falhou ({e})", flush=True)
                continue
            for item in parsed.entries:
                url = item.get("link")
                if not url or url in vistos:
                    continue
                data = item.get("published_parsed") or item.get("updated_parsed")
                f.write(json.dumps({
                    "veiculo": feed["veiculo"],
                    "url": url,
                    "titulo": item.get("title", ""),
                    "resumo": _sem_html(item.get("summary", ""))[:500],
                    "data": f"{data.tm_year:04d}-{data.tm_mon:02d}-{data.tm_mday:02d}" if data else "",
                }, ensure_ascii=False) + "\n")
                vistos.add(url)
                novos += 1
    return novos


def _casa(item: dict, termos: list[str]) -> bool:
    texto = _norm(f"{item['titulo']} {item['resumo']}")
    return any(_norm(t.strip('"')) in texto for t in termos)


def coletar(tendencia: dict, meses: list[str]) -> Coleta:
    itens = [json.loads(l) for l in ACERVO.read_text(encoding="utf-8").splitlines()] if ACERVO.exists() else []
    primeiro_mes = min((i["data"][:7] for i in itens if i["data"]), default=None)

    termos = termos_para(tendencia, FONTE)
    casados = [i for i in itens if i["data"] and _casa(i, termos)]
    por_mes = Counter(i["data"][:7] for i in casados)

    # Antes do acervo existir: None (não medido), não zero.
    serie = {m: (por_mes.get(m, 0) if primeiro_mes and m >= primeiro_mes else None) for m in meses}
    casados.sort(key=lambda i: i["data"], reverse=True)
    docs = [
        Documento(fonte=FONTE, tendencia=tendencia["id"], titulo=i["titulo"], url=i["url"],
                  data=i["data"], trecho=f"{i['veiculo']}: {i['resumo'][:300]}")
        for i in casados[:DOCS_POR_TENDENCIA]
    ]
    return Coleta(fonte=FONTE, tendencia=tendencia["id"], unidade="contagem", serie=serie, documentos=docs)
