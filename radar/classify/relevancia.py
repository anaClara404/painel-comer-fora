"""
IA #1 — filtro de relevância. Modelo rápido (DEEPSEEK_MODELO_IA1).

Busca por palavra-chave traz ruído: "happy hour" casa com matéria de RH,
"food truck" casa com licitação de merenda. A IA #1 lê título + trecho de cada
documento e responde se ele é EVIDÊNCIA da tendência — não só se cita o termo.

    python -m radar.classify.relevancia [--tendencia ID]

Entrada:  data/raw/<fonte>/<tendencia>.json  (só documentos `publicavel`)
Saída:    data/classified/<tendencia>.json   (cada doc + relevante/nota/motivo)

Cache: documento já julgado com a mesma VERSAO_RUBRICA não volta para a IA.
"""

from __future__ import annotations

import argparse
import json

from pydantic import BaseModel, Field

from radar import config
from radar.collectors import FONTES
from radar.collectors.base import ler_coleta
from radar.llm.deepseek import Conversa, Uso, gerar_estruturado, modelo
from radar.tendencias import carregar_tendencias

VERSAO_RUBRICA = "2026-12-07.1"
LOTE = 20

SISTEMA = """\
Você filtra documentos para um radar de tendências de comportamento alimentar e
social no Brasil, usado pelo time de produto do iFood Comer Fora (reserva de
mesa, fila, promoções para quem sai para comer).

Cada documento vem com título e um trecho: o pedaço do texto onde o termo de
busca aparece (notícias), o resumo (artigos científicos) ou o resumo do feed.
"[resumo da página]" indica que só havia a descrição da página. Julgue pelo
título E pelo trecho.

Para cada documento, decida se ele é EVIDÊNCIA da tendência descrita: relata,
mede ou discute o comportamento. Citar a palavra não basta — anúncio de bar que
menciona "happy hour" não é evidência de que as pessoas estão jantando mais cedo.

nota: 0 = não tem relação; 1 = tangencial; 2 = evidência; 3 = evidência forte
(dado, pesquisa, mudança concreta de comportamento ou de regra).
relevante = nota >= 2. motivo: uma frase curta.
"""


class Veredito(BaseModel):
    id: str
    relevante: bool
    nota: int = Field(description="0 a 3")
    motivo: str


class Lote(BaseModel):
    vereditos: list[Veredito]


def _documentos(tid: str) -> list[dict]:
    docs = []
    for fonte in FONTES:
        coleta = ler_coleta(fonte, tid)
        if coleta:
            docs += [d for d in coleta["documentos"] if d.get("publicavel", True) and d.get("titulo")]
    return docs


def classificar(tendencia: dict, uso: Uso) -> list[dict]:
    tid = tendencia["id"]
    destino = config.DIR_CLASSIFIED / f"{tid}.json"
    anteriores = {}
    if destino.exists():
        anteriores = {d["id"]: d for d in json.loads(destino.read_text(encoding="utf-8")) if d.get("versao_rubrica") == VERSAO_RUBRICA}

    docs = _documentos(tid)
    pendentes = [d for d in docs if d["id"] not in anteriores]
    modelo_id = modelo("ia1")

    for i in range(0, len(pendentes), LOTE):
        lote = pendentes[i : i + LOTE]
        lista = "\n".join(f"[{d['id']}] ({d['fonte']}, {d['data']}) {d['titulo']} — {d.get('trecho', '')[:600]}" for d in lote)
        conversa = Conversa()
        conversa.usuario(f"Tendência: {tendencia['nome']}\n{tendencia['descricao']}\n\nDocumentos:\n{lista}")
        resultado, _ = gerar_estruturado(modelo_id=modelo_id, sistema=SISTEMA, conversa=conversa, schema=Lote, uso=uso, temperatura=0)
        por_id = {v.id: v for v in resultado.vereditos}
        for d in lote:
            v = por_id.get(d["id"])
            anteriores[d["id"]] = {
                **d,
                "relevante": bool(v and v.relevante and v.nota >= 2),
                "nota": v.nota if v else 0,
                "motivo": v.motivo if v else "sem veredito da IA",
                "versao_rubrica": VERSAO_RUBRICA,
            }

    saida = [anteriores[d["id"]] for d in docs if d["id"] in anteriores]
    config.DIR_CLASSIFIED.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(saida, ensure_ascii=False, indent=2), encoding="utf-8")
    return saida


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tendencia")
    args = ap.parse_args(argv)
    uso = Uso()
    for t in carregar_tendencias():
        if args.tendencia and t["id"] != args.tendencia:
            continue
        saida = classificar(t, uso)
        print(f"{t['id']}: {sum(d['relevante'] for d in saida)}/{len(saida)} relevantes", flush=True)
    print(f"tokens: entrada={uso.entrada} saida={uso.saida} chamadas={uso.chamadas}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
