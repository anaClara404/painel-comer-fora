"""
IA #2 — gera as "Jogadas para o Comer Fora" de cada tendência.

    python -m radar.narrativa.gerar                       # todas
    python -m radar.narrativa.gerar --tendencia comer_sozinho
    python -m radar.narrativa.gerar --tendencia comer_sozinho --sem-gravar   # imprime, não grava

Entrada
    data/classified/<id>.json   evidências aprovadas pela IA #1
    data/metrics/dimensoes.json Tamanho e Aceleração
Saída
    data/narrativa/<id>.json    {status, jogadas, evidencias, erros, versao_prompt, modelo, uso}

Fluxo: gera → valida → se falhar, devolve os erros ao modelo (até
MAX_CORRECOES vezes) → se ainda falhar, grava `status: bloqueado` com os erros. Sinal
bloqueado não é publicado; aparece na contagem de /api/health.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys

from radar import config
from radar.llm.deepseek import Conversa, Uso, gerar_estruturado, modelo, para_json
from radar.narrativa.campos import JogadasComerFora
from radar.narrativa.prompt import SISTEMA, VERSAO_PROMPT, montar_correcao, montar_usuario
from radar.narrativa.validar import validar
from radar.tendencias import carregar_tendencias

MAX_EVIDENCIAS = 15
MAX_CORRECOES = 2


def _evidencias(tid: str) -> list[dict]:
    """As mais relevantes da IA #1, com ID estável (E1..En) para citação."""
    caminho = config.DIR_CLASSIFIED / f"{tid}.json"
    if not caminho.exists():
        return []
    docs = json.loads(caminho.read_text(encoding="utf-8"))
    aprovados = [d for d in docs if d.get("relevante") and d.get("publicavel", True)]
    aprovados.sort(key=lambda d: d.get("nota", 0), reverse=True)
    escolhidos = aprovados[:MAX_EVIDENCIAS]
    return [{**d, "id": f"E{i}"} for i, d in enumerate(escolhidos, start=1)]


def _dimensoes(tid: str) -> dict:
    caminho = config.DIR_METRICS / "dimensoes.json"
    if not caminho.exists():
        return {}
    return json.loads(caminho.read_text(encoding="utf-8")).get(tid, {})


def gerar_uma(tendencia: dict) -> dict:
    tid = tendencia["id"]
    evidencias = _evidencias(tid)
    base = {
        "tendencia": tid,
        "versao_prompt": VERSAO_PROMPT,
        "modelo": None,
        "gerado_em": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "evidencias": evidencias,
    }
    if len(evidencias) < 3:
        return {**base, "status": "bloqueado", "jogadas": None, "erros": [f"só {len(evidencias)} evidências aprovadas; mínimo 3"]}

    modelo_id = modelo("ia2")
    uso = Uso()
    entrada = montar_usuario(tendencia, _dimensoes(tid), evidencias)
    por_id = {e["id"]: e for e in evidencias}

    conversa = Conversa()
    conversa.usuario(entrada)
    jogadas, cru = gerar_estruturado(modelo_id=modelo_id, sistema=SISTEMA, conversa=conversa, schema=JogadasComerFora, uso=uso)
    erros = validar(jogadas, por_id, entrada)

    # Até MAX_CORRECOES rodadas. Com uma só, um campo 8 caracteres acima do
    # limite na correção bastava para bloquear a tendência inteira (pet, 07/12).
    for _ in range(MAX_CORRECOES):
        if not erros:
            break
        conversa.modelo(cru)
        conversa.usuario(montar_correcao(erros))
        jogadas, cru = gerar_estruturado(modelo_id=modelo_id, sistema=SISTEMA, conversa=conversa, schema=JogadasComerFora, uso=uso)
        erros = validar(jogadas, por_id, entrada)

    return {
        **base,
        "modelo": modelo_id,
        "status": "bloqueado" if erros else "aprovado",
        "jogadas": para_json(jogadas),
        "erros": erros,
        "uso": uso.__dict__,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tendencia", help="id da tendência; omitido = todas")
    ap.add_argument("--sem-gravar", action="store_true", help="imprime a saída e não grava")
    args = ap.parse_args(argv)

    tendencias = carregar_tendencias()
    if args.tendencia:
        tendencias = [t for t in tendencias if t["id"] == args.tendencia]
        if not tendencias:
            print(f"tendência '{args.tendencia}' não encontrada", file=sys.stderr)
            return 2

    config.DIR_NARRATIVA.mkdir(parents=True, exist_ok=True)
    bloqueadas = 0
    for t in tendencias:
        saida = gerar_uma(t)
        bloqueadas += saida["status"] == "bloqueado"
        print(f"{t['id']}: {saida['status']}" + (f" — {saida['erros']}" if saida["erros"] else ""), flush=True)
        if args.sem_gravar:
            print(json.dumps(saida, ensure_ascii=False, indent=2))
        else:
            (config.DIR_NARRATIVA / f"{t['id']}.json").write_text(json.dumps(saida, ensure_ascii=False, indent=2), encoding="utf-8")
    # 3 (não 1) para o GitHub Actions separar "a validação barrou alguma tendência",
    # que é esperado, de um erro de verdade (exceção sai com 1).
    return 3 if bloqueadas else 0


if __name__ == "__main__":
    raise SystemExit(main())
