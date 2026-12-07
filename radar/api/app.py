"""
API do Radar Comer Fora.

    GET  /api/health                        versões, contagem de publicadas/bloqueadas
    GET  /api/tendencias                    lista para a matriz e a tabela (sem evidências)
    GET  /api/tendencias/{id}               tendência inteira + histórico de decisões
    POST /api/tendencias/{id}/acoes         registra decisão: testar | acompanhar | descartar
    POST /api/acoes/{id}/resultados         registra o resultado de um experimento
    DELETE /api/acoes/{id}                  exclui uma decisão (e os resultados dela)
    GET  /api/painel                        decisões vigentes, experimentos em teste, contexto (IPCA, PMS)

Escrita: se `RADAR_TOKEN_ESCRITA` estiver definido, os POST exigem o header
`X-Radar-Token`. É proteção contra spam no link público da demo, não
autenticação de verdade — e está dito assim no slide de riscos.

Local:  uvicorn radar.api.app:app --reload   → http://localhost:8000 (serve também o front)
Vercel: api/index.py importa `app`; o front sai do CDN (public/).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from radar.db.repositorio import repositorio, resumo

app = FastAPI(title="Radar Comer Fora", version="0.1.0")

if origens := [o.strip() for o in os.getenv("RADAR_CORS_ORIGENS", "").split(",") if o.strip()]:
    app.add_middleware(CORSMiddleware, allow_origins=origens, allow_methods=["GET", "POST", "DELETE"], allow_headers=["Content-Type", "X-Radar-Token"])


# --- entrada ---------------------------------------------------------------------


class NovaAcao(BaseModel):
    decisao: Literal["testar", "acompanhar", "descartar"]
    experimento: int | None = Field(default=None, ge=0, le=1)
    comentario: str = Field(default="", max_length=1000)
    responsavel: str = Field(default="", max_length=120)


class NovoResultado(BaseModel):
    metrica: str = Field(min_length=1, max_length=120)
    valor_antes: float | None = None
    valor_depois: float | None = None
    observacao: str = Field(default="", max_length=1000)


def _exigir_token(token: str | None) -> None:
    esperado = os.getenv("RADAR_TOKEN_ESCRITA")
    if esperado and token != esperado:
        raise HTTPException(401, "código do time inválido")


# --- leitura ---------------------------------------------------------------------


def _item_lista(t: dict, vigente: dict | None) -> dict:
    j = t.get("jogadas") or {}
    return {
        "id": t["id"],
        "nome": t["nome"],
        "tamanho": t.get("tamanho"),
        "aceleracao": t.get("aceleracao"),
        "frase_produto": j.get("frase_produto"),
        "etapas": [{"etapa": e["etapa"], "intensidade": e["intensidade"]} for e in j.get("etapas", [])],
        "confianca": j.get("confianca"),
        "decisao_atual": {"decisao": vigente["decisao"], "criado_em": vigente["criado_em"]} if vigente else None,
    }


@app.get("/api/health")
def health() -> dict:
    repo = repositorio()
    todas = repo.tendencias(incluir_bloqueadas=True)
    meta = repo.meta()
    return {
        "ok": True,
        "armazenamento": "postgres" if os.getenv("DATABASE_URL") else "arquivo",
        "gerado_em": meta.get("gerado_em"),
        "versao_prompt": meta.get("versao_prompt"),
        "versao_rubrica": meta.get("versao_rubrica"),
        "modelo_ia2": meta.get("modelo_ia2"),
        "publicadas": sum(t["status"] == "publicado" for t in todas),
        "bloqueadas": [{"id": t["id"], "erros": t.get("erros", [])} for t in todas if t["status"] != "publicado"],
    }


@app.get("/api/tendencias")
def listar() -> list[dict]:
    repo = repositorio()
    vigentes = resumo(repo.acoes())
    return [_item_lista(t, vigentes.get(t["id"])) for t in repo.tendencias()]


@app.get("/api/tendencias/{tid}")
def obter(tid: str) -> dict:
    repo = repositorio()
    t = next((t for t in repo.tendencias() if t["id"] == tid), None)
    if t is None:  # bloqueada e inexistente são a mesma coisa para quem consome
        raise HTTPException(404, "tendência não encontrada")
    return {**t, "acoes": repo.acoes(tid)}


@app.get("/api/painel")
def painel() -> dict:
    repo = repositorio()
    tendencias = {t["id"]: t for t in repo.tendencias()}
    acoes = [a for a in repo.acoes() if a["tendencia_id"] in tendencias]
    vigentes = resumo(acoes)

    contagem = {"testar": 0, "acompanhar": 0, "descartar": 0, "sem_decisao": 0}
    em_teste = []
    for tid, t in tendencias.items():
        v = vigentes.get(tid)
        contagem[v["decisao"] if v else "sem_decisao"] += 1
        if v and v["decisao"] == "testar":
            exps = (t.get("jogadas") or {}).get("experimentos", [])
            exp = exps[v["experimento"]] if v.get("experimento") is not None and v["experimento"] < len(exps) else None
            em_teste.append({
                "tendencia_id": tid,
                "tendencia": t["nome"],
                "acao_id": v["id"],
                "experimento": exp["titulo"] if exp else None,
                "metrica": exp["metrica_principal"]["nome"] if exp else None,
                "desde": v["criado_em"],
                "resultados": v["resultados"],
            })

    total = len(tendencias)
    return {
        "contagem": contagem,
        "total": total,
        # A métrica do PRÓPRIO radar: quanto do que ele mostra vira experimento.
        "taxa_conversao": round(contagem["testar"] / total, 3) if total else None,
        "em_teste": em_teste,
        "contexto": repo.meta().get("contexto", {}),
    }


# --- escrita ---------------------------------------------------------------------


@app.post("/api/tendencias/{tid}/acoes", status_code=201)
def nova_acao(tid: str, corpo: NovaAcao, x_radar_token: str | None = Header(default=None)) -> dict:
    _exigir_token(x_radar_token)
    repo = repositorio()
    if not any(t["id"] == tid for t in repo.tendencias()):
        raise HTTPException(404, "tendência não encontrada")
    experimento = corpo.experimento if corpo.decisao == "testar" else None
    return repo.registrar_acao(tid, corpo.decisao, experimento, corpo.comentario.strip(), corpo.responsavel.strip())


@app.post("/api/acoes/{acao_id}/resultados", status_code=201)
def novo_resultado(acao_id: int, corpo: NovoResultado, x_radar_token: str | None = Header(default=None)) -> dict:
    _exigir_token(x_radar_token)
    try:
        return repositorio().registrar_resultado(acao_id, corpo.metrica.strip(), corpo.valor_antes, corpo.valor_depois, corpo.observacao.strip())
    except KeyError:
        raise HTTPException(404, "ação não encontrada")


@app.delete("/api/acoes/{acao_id}", status_code=204)
def excluir_acao(acao_id: int, x_radar_token: str | None = Header(default=None)) -> None:
    # Mesmo código de escrita dos POST: quem pode decidir pode desfazer.
    _exigir_token(x_radar_token)
    try:
        repositorio().excluir_acao(acao_id)
    except KeyError:
        raise HTTPException(404, "ação não encontrada")


# --- front local -----------------------------------------------------------------
# Na Vercel o CDN serve public/ antes de chegar aqui; localmente, a API serve o
# front no mesmo endereço e não há CORS a configurar.
_PUBLIC = Path(__file__).resolve().parents[2] / "public"
if _PUBLIC.is_dir() and not os.getenv("VERCEL"):
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=_PUBLIC, html=True), name="front")
