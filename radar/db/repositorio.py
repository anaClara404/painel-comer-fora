"""
Onde o radar e as decisões moram. Duas implementações, mesma interface:

    RepositorioPostgres   produção (Neon) — quando DATABASE_URL está definida
    RepositorioArquivo    dev local — data/out/radar.json + data/out/acoes.json

O modo arquivo existe para o fluxo inteiro (pipeline → API → front → decisão)
rodar na sua máquina sem banco nenhum. Na Vercel o disco é somente leitura:
lá é Postgres, sempre.
"""

from __future__ import annotations

import datetime as dt
import json
from typing import Any, Protocol

from radar import config

DECISOES = ("testar", "acompanhar", "descartar")


def _agora() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


class Repositorio(Protocol):
    def meta(self) -> dict: ...
    def tendencias(self, incluir_bloqueadas: bool = False) -> list[dict]: ...
    def acoes(self, tendencia_id: str | None = None) -> list[dict]: ...
    def registrar_acao(self, tendencia_id: str, decisao: str, experimento: int | None, comentario: str, responsavel: str) -> dict: ...
    def registrar_resultado(self, acao_id: int, metrica: str, valor_antes: float | None, valor_depois: float | None, observacao: str) -> dict: ...
    def excluir_acao(self, acao_id: int) -> None: ...
    def publicar(self, radar: dict) -> None: ...


# --- arquivo --------------------------------------------------------------------


class RepositorioArquivo:
    def _radar(self) -> dict:
        if not config.ARQUIVO_RADAR.exists():
            return {"meta": {}, "tendencias": []}
        return json.loads(config.ARQUIVO_RADAR.read_text(encoding="utf-8"))

    def _acoes_cru(self) -> dict:
        if not config.ARQUIVO_ACOES.exists():
            return {"acoes": [], "resultados": []}
        return json.loads(config.ARQUIVO_ACOES.read_text(encoding="utf-8"))

    def _gravar_acoes(self, dados: dict) -> None:
        config.ARQUIVO_ACOES.parent.mkdir(parents=True, exist_ok=True)
        config.ARQUIVO_ACOES.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

    def meta(self) -> dict:
        return self._radar()["meta"]

    def tendencias(self, incluir_bloqueadas: bool = False) -> list[dict]:
        ts = self._radar()["tendencias"]
        return ts if incluir_bloqueadas else [t for t in ts if t["status"] == "publicado"]

    def acoes(self, tendencia_id: str | None = None) -> list[dict]:
        dados = self._acoes_cru()
        res_por_acao: dict[int, list] = {}
        for r in dados["resultados"]:
            res_por_acao.setdefault(r["acao_id"], []).append(r)
        saida = [{**a, "resultados": res_por_acao.get(a["id"], [])} for a in dados["acoes"]]
        if tendencia_id:
            saida = [a for a in saida if a["tendencia_id"] == tendencia_id]
        # id desempata decisões no mesmo segundo
        return sorted(saida, key=lambda a: (a["criado_em"], a["id"]), reverse=True)

    def registrar_acao(self, tendencia_id, decisao, experimento, comentario, responsavel) -> dict:
        dados = self._acoes_cru()
        acao = {
            "id": max((a["id"] for a in dados["acoes"]), default=0) + 1,
            "tendencia_id": tendencia_id, "decisao": decisao, "experimento": experimento,
            "comentario": comentario, "responsavel": responsavel, "criado_em": _agora(),
        }
        dados["acoes"].append(acao)
        self._gravar_acoes(dados)
        return {**acao, "resultados": []}

    def registrar_resultado(self, acao_id, metrica, valor_antes, valor_depois, observacao) -> dict:
        dados = self._acoes_cru()
        if not any(a["id"] == acao_id for a in dados["acoes"]):
            raise KeyError(acao_id)
        res = {
            "id": max((r["id"] for r in dados["resultados"]), default=0) + 1,
            "acao_id": acao_id, "metrica": metrica, "valor_antes": valor_antes,
            "valor_depois": valor_depois, "observacao": observacao, "criado_em": _agora(),
        }
        dados["resultados"].append(res)
        self._gravar_acoes(dados)
        return res

    def excluir_acao(self, acao_id: int) -> None:
        """Apaga a decisão e os resultados dela. A vigente passa a ser a anterior."""
        dados = self._acoes_cru()
        if not any(a["id"] == acao_id for a in dados["acoes"]):
            raise KeyError(acao_id)
        dados["acoes"] = [a for a in dados["acoes"] if a["id"] != acao_id]
        dados["resultados"] = [r for r in dados["resultados"] if r["acao_id"] != acao_id]
        self._gravar_acoes(dados)

    def publicar(self, radar: dict) -> None:
        config.ARQUIVO_RADAR.parent.mkdir(parents=True, exist_ok=True)
        config.ARQUIVO_RADAR.write_text(json.dumps(radar, ensure_ascii=False, indent=2), encoding="utf-8")


# --- postgres -------------------------------------------------------------------


class RepositorioPostgres:
    def __init__(self, url: str) -> None:
        self.url = url

    def _con(self):
        import psycopg
        from psycopg.rows import dict_row

        # Uma conexão por chamada: na Vercel cada requisição pode ser uma
        # instância nova. Use a URL "pooled" do Neon (host com -pooler).
        return psycopg.connect(self.url, autocommit=True, row_factory=dict_row)

    @staticmethod
    def _iso(linha: dict) -> dict:
        return {k: (v.isoformat() if isinstance(v, dt.datetime) else float(v) if k.startswith("valor_") and v is not None else v) for k, v in linha.items()}

    def meta(self) -> dict:
        with self._con() as c:
            linha = c.execute("select meta from rodadas order by id desc limit 1").fetchone()
        return linha["meta"] if linha else {}

    def tendencias(self, incluir_bloqueadas: bool = False) -> list[dict]:
        sql = "select payload from tendencias" + ("" if incluir_bloqueadas else " where status = 'publicado'") + " order by id"
        with self._con() as c:
            return [l["payload"] for l in c.execute(sql).fetchall()]

    def acoes(self, tendencia_id: str | None = None) -> list[dict]:
        with self._con() as c:
            acoes = c.execute(
                "select * from acoes where (%(t)s::text is null or tendencia_id = %(t)s) order by criado_em desc, id desc",
                {"t": tendencia_id},
            ).fetchall()
            ids = [a["id"] for a in acoes]
            resultados = c.execute("select * from resultados where acao_id = any(%s) order by criado_em", (ids,)).fetchall() if ids else []
        por_acao: dict[int, list] = {}
        for r in resultados:
            por_acao.setdefault(r["acao_id"], []).append(self._iso(r))
        return [{**self._iso(a), "resultados": por_acao.get(a["id"], [])} for a in acoes]

    def registrar_acao(self, tendencia_id, decisao, experimento, comentario, responsavel) -> dict:
        with self._con() as c:
            linha = c.execute(
                "insert into acoes (tendencia_id, decisao, experimento, comentario, responsavel) "
                "values (%s, %s, %s, %s, %s) returning *",
                (tendencia_id, decisao, experimento, comentario, responsavel),
            ).fetchone()
        return {**self._iso(linha), "resultados": []}

    def registrar_resultado(self, acao_id, metrica, valor_antes, valor_depois, observacao) -> dict:
        import psycopg

        try:
            with self._con() as c:
                linha = c.execute(
                    "insert into resultados (acao_id, metrica, valor_antes, valor_depois, observacao) "
                    "values (%s, %s, %s, %s, %s) returning *",
                    (acao_id, metrica, valor_antes, valor_depois, observacao),
                ).fetchone()
        except psycopg.errors.ForeignKeyViolation as e:
            raise KeyError(acao_id) from e
        return self._iso(linha)

    def excluir_acao(self, acao_id: int) -> None:
        # Resultados primeiro (chave estrangeira), na mesma transação: ou some tudo, ou nada.
        with self._con() as c, c.transaction():
            c.execute("delete from resultados where acao_id = %s", (acao_id,))
            if c.execute("delete from acoes where id = %s returning id", (acao_id,)).fetchone() is None:
                raise KeyError(acao_id)

    def publicar(self, radar: dict) -> None:
        from psycopg.types.json import Jsonb

        with self._con() as c, c.transaction():
            rodada = c.execute("insert into rodadas (meta) values (%s) returning id", (Jsonb(radar["meta"]),)).fetchone()["id"]
            for t in radar["tendencias"]:
                c.execute(
                    "insert into tendencias (id, rodada_id, status, payload) values (%s, %s, %s, %s) "
                    "on conflict (id) do update set rodada_id = excluded.rodada_id, status = excluded.status, "
                    "payload = excluded.payload, atualizado_em = now()",
                    (t["id"], rodada, t["status"], Jsonb(t)),
                )


def repositorio() -> Repositorio:
    return RepositorioPostgres(config.DATABASE_URL) if config.DATABASE_URL else RepositorioArquivo()


def resumo(acoes: list[dict]) -> dict[str, Any]:
    """Decisão vigente = a mais recente. `acoes` já vem ordenada da mais nova para a mais antiga."""
    vigente: dict[str, dict] = {}
    for a in acoes:
        vigente.setdefault(a["tendencia_id"], a)
    return vigente
