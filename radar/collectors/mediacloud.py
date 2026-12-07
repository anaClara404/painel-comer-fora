"""
MediaCloud — notícias online, recortadas para coleções de mídia BRASILEIRA.

    MEDIACLOUD_API_KEY      chave pessoal (search.mediacloud.org → perfil)
    MEDIACLOUD_COLECOES     ids das coleções, separados por vírgula.
                            Procure "Brazil" em search.mediacloud.org/collections
                            e use a coleção nacional (e, se quiser, as estaduais).

Série = SHARE: matérias que casam a busca / total de matérias da coleção no
mês. Contagem pura subiria junto com a própria coleção.

Uma chamada `story_count_over_time` devolve a série diária da janela inteira;
agregamos por mês aqui (soma das contagens / soma dos totais).

Documentos: o plano grátis devolve só título e veículo, mas o termo costuma
estar no corpo da matéria. `trecho.py` abre cada página e recorta o pedaço em
volta do termo — é isso que a IA #1 lê para decidir se é evidência.
"""

from __future__ import annotations

import datetime as dt
import os
from collections import defaultdict

from radar import config
from radar.collectors.base import Coleta, Documento
from radar.collectors.trecho import trechos
from radar.tendencias import termos_para

FONTE = "mediacloud"
DOCS_POR_TENDENCIA = 40


def _api():
    import mediacloud.api

    chave = os.getenv("MEDIACLOUD_API_KEY")
    if not chave:
        raise RuntimeError("MEDIACLOUD_API_KEY não definida no .env")
    return mediacloud.api.SearchApi(chave)


def _colecoes() -> list[int]:
    bruto = os.getenv("MEDIACLOUD_COLECOES", "")
    ids = [int(x) for x in bruto.split(",") if x.strip()]
    if not ids:
        raise RuntimeError("MEDIACLOUD_COLECOES vazio: defina as coleções brasileiras (ver docstring)")
    return ids


def coletar(tendencia: dict, meses: list[str]) -> Coleta:
    api, colecoes = _api(), _colecoes()
    termos = termos_para(tendencia, FONTE)
    # language:pt tira matérias em inglês que as coleções BR também indexam
    # ("solo dining", "early bird"); conferido em 07/12/2026 (1118 → 911 em jantar_mais_cedo).
    busca = f"({' OR '.join(termos)}) AND language:pt"
    inicio, _ = config.limites_do_mes(meses[0])
    _, fim = config.limites_do_mes(meses[-1])

    contagem: dict[str, int] = defaultdict(int)
    total: dict[str, int] = defaultdict(int)
    serie: dict[str, float | None] = {m: None for m in meses}
    try:
        resp = api.story_count_over_time(busca, inicio, fim, collection_ids=colecoes)
        for dia in resp:
            data = dia["date"] if isinstance(dia["date"], str) else dia["date"].isoformat()
            mes = data[:7]
            contagem[mes] += dia["count"]
            total[mes] += dia["total_count"]
        for mes in meses:
            if total.get(mes):
                serie[mes] = contagem[mes] / total[mes]
    except Exception as e:
        print(f"  [{FONTE}] {tendencia['id']} série: falhou ({e})", flush=True)

    docs: list[Documento] = []
    try:
        # Os mais recentes primeiro: evidência fresca vale mais para "o que fazer agora".
        recente = max(inicio, fim - dt.timedelta(days=120))
        historias, _ = api.story_list(busca, recente, fim, collection_ids=colecoes, page_size=DOCS_POR_TENDENCIA)
        textos = trechos([h.get("url") or "" for h in historias], termos)
        for h, texto in zip(historias, textos):
            veiculo = h.get("media_name") or ""
            docs.append(Documento(
                fonte=FONTE, tendencia=tendencia["id"], titulo=h.get("title") or "",
                url=h.get("url") or "", data=str(h.get("publish_date") or "")[:10],
                trecho=f"{veiculo}: {texto}" if texto else veiculo,
            ))
    except Exception as e:
        print(f"  [{FONTE}] {tendencia['id']} documentos: falhou ({e})", flush=True)

    return Coleta(fonte=FONTE, tendencia=tendencia["id"], unidade="share", serie=serie, documentos=docs)
