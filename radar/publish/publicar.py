"""
Monta o payload do radar a partir de data/ e publica no repositório
(Postgres se houver DATABASE_URL; senão data/out/radar.json).

    python -m radar.publish.publicar

Formato (é o contrato com o front — public/js/api.js):

    meta: {gerado_em, janela, versao_prompt, versao_rubrica, modelo_ia2,
           contexto: {ipca_fora_do_domicilio: {...}, pms_alimentacao: {...}}}
    tendencias: [{
        id, nome, descricao, status ('publicado' | 'bloqueado'),
        tamanho, aceleracao,                 # dimensoes.py
        por_fonte: {fonte: {tamanho, aceleracao}},   # dimensoes.py, por fonte
        series: {fonte: {unidade, serie}},   # para o gráfico do detalhe
        evidencias: [{id: 'E1', fonte, titulo, url, data}],   # as que a IA #2 leu
        jogadas: {...} | null,               # campos.JogadasComerFora
        erros: [...]                          # por que foi bloqueada
    }]

Tendência sem jogadas aprovadas é publicada como `bloqueado`: não aparece no
painel, mas conta em /api/health — o radar encolher em silêncio é a falha
mais provável desta arquitetura.
"""

from __future__ import annotations

import datetime as dt
import json

from radar import config
from radar.classify.relevancia import VERSAO_RUBRICA
from radar.collectors import FONTES
from radar.collectors.base import corrigir_texto, ler_coleta
from radar.db.repositorio import repositorio
from radar.narrativa.prompt import VERSAO_PROMPT
from radar.tendencias import carregar_tendencias

CAMPOS_EVIDENCIA = ("id", "fonte", "titulo", "url", "data")


def _ler(caminho) -> dict:
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else {}


def montar() -> dict:
    dimensoes = _ler(config.DIR_METRICS / "dimensoes.json")
    contexto = {
        nome: dados
        for nome in ("ipca_fora_do_domicilio", "pms_alimentacao")
        if (dados := _ler(config.DIR_CONTEXTO / f"{nome}.json"))
    }
    tendencias, modelos = [], set()

    for t in carregar_tendencias():
        tid = t["id"]
        narr = _ler(config.DIR_NARRATIVA / f"{tid}.json")
        if narr.get("modelo"):
            modelos.add(narr["modelo"])
        aprovado = narr.get("status") == "aprovado"
        series = {}
        for f in FONTES:
            if c := ler_coleta(f, tid):
                series[f] = {"unidade": c["unidade"], "serie": c["serie"]}
        tendencias.append({
            "id": tid,
            "nome": t["nome"],
            "descricao": " ".join(t["descricao"].split()),
            "status": "publicado" if aprovado else "bloqueado",
            "tamanho": dimensoes.get(tid, {}).get("tamanho"),
            "aceleracao": dimensoes.get(tid, {}).get("aceleracao"),
            "series": series,
            # corrigir_texto: títulos coletados antes da correção de encoding ainda estão nos arquivos.
            "evidencias": [{**{k: e.get(k) for k in CAMPOS_EVIDENCIA}, "titulo": corrigir_texto(e.get("titulo"))} for e in narr.get("evidencias", [])],
            # Tamanho e Aceleração de cada fonte (dimensoes.py): os cartões por fonte do detalhe.
            "por_fonte": dimensoes.get(tid, {}).get("por_fonte", {}),
            "jogadas": narr.get("jogadas") if aprovado else None,
            "erros": narr.get("erros") or ([] if narr else ["IA #2 ainda não rodou"]),
        })

    return {
        "meta": {
            "gerado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "janela": config.meses_da_janela(),
            "versao_prompt": VERSAO_PROMPT,
            "versao_rubrica": VERSAO_RUBRICA,
            "modelo_ia2": sorted(modelos),
            "contexto": contexto,
        },
        "tendencias": tendencias,
    }


def main() -> int:
    radar = montar()
    repositorio().publicar(radar)
    pub = sum(t["status"] == "publicado" for t in radar["tendencias"])
    destino = "Postgres" if config.DATABASE_URL else config.ARQUIVO_RADAR
    print(f"publicado em {destino}: {pub} publicadas, {len(radar['tendencias']) - pub} bloqueadas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
