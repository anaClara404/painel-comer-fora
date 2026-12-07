"""
Cliente único do DeepSeek — usado pela IA #1 (modelo rápido) e pela IA #2
(modelo robusto). O modelo de cada papel vem do .env:

    DEEPSEEK_API_KEY       chave de platform.deepseek.com
    DEEPSEEK_MODELO_IA1    modelo "flash" — barato, roda em centenas de documentos
    DEEPSEEK_MODELO_IA2    modelo "pro" — roda uma vez por tendência

A API é compatível com a da OpenAI; chamamos por `requests` para não puxar SDK.

Saída estruturada: o DeepSeek tem só o modo JSON (`response_format=json_object`),
sem impor schema. Por isso o JSON Schema do pydantic vai no prompt de sistema e
a resposta é validada aqui com `model_validate_json`: se não fecha com o schema,
queremos o erro, não um objeto pela metade.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import TypeVar

import requests
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)

URL = os.getenv("DEEPSEEK_URL", "https://api.deepseek.com") + "/chat/completions"

# Erros que valem nova tentativa: limite de taxa e indisponibilidade.
_TRANSITORIOS = {429, 500, 502, 503, 504}


@dataclass
class Uso:
    entrada: int = 0
    saida: int = 0
    raciocinio: int = 0
    chamadas: int = 0

    def somar(self, meta: dict | None) -> None:
        if not meta:
            return
        self.entrada += meta.get("prompt_tokens") or 0
        self.saida += meta.get("completion_tokens") or 0
        self.raciocinio += (meta.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
        self.chamadas += 1


@dataclass
class Conversa:
    """Histórico mínimo para a rodada de correção (usuário → modelo → usuário)."""

    turnos: list[dict] = field(default_factory=list)

    def usuario(self, texto: str) -> None:
        self.turnos.append({"role": "user", "content": texto})

    def modelo(self, texto: str) -> None:
        self.turnos.append({"role": "assistant", "content": texto})


def modelo(papel: str) -> str:
    var = f"DEEPSEEK_MODELO_{papel.upper()}"
    valor = os.getenv(var)
    if not valor:
        raise RuntimeError(f"{var} não definido no .env (ver .env.example).")
    return valor


def _chave() -> str:
    chave = os.getenv("DEEPSEEK_API_KEY")
    if not chave:
        raise RuntimeError("DEEPSEEK_API_KEY não definida no .env.")
    return chave


def _sistema_com_schema(sistema: str, schema: type[BaseModel]) -> str:
    return (
        f"{sistema.rstrip()}\n\n"
        "Responda SOMENTE com um objeto JSON válido (sem markdown, sem texto antes ou depois) "
        "que siga exatamente este JSON Schema:\n"
        f"{json.dumps(schema.model_json_schema(), ensure_ascii=False)}"
    )


def gerar_estruturado(
    *,
    modelo_id: str,
    sistema: str,
    conversa: Conversa,
    schema: type[T],
    uso: Uso,
    temperatura: float | None = None,
    tentativas: int = 4,
) -> tuple[T, str]:
    """Devolve (objeto validado, texto cru). Levanta ValueError se o JSON não fecha."""
    corpo = {
        "model": modelo_id,
        "messages": [{"role": "system", "content": _sistema_com_schema(sistema, schema)}, *conversa.turnos],
        "response_format": {"type": "json_object"},
        "max_tokens": 16384,
    }
    if temperatura is not None:
        corpo["temperature"] = temperatura
    cabecalho = {"Authorization": f"Bearer {_chave()}"}

    espera = 5.0
    for tentativa in range(1, tentativas + 1):
        resp = requests.post(URL, headers=cabecalho, json=corpo, timeout=300)
        dados = resp.json() if resp.ok else None
        texto = ((dados or {}).get("choices") or [{}])[0].get("message", {}).get("content") or ""
        # Conteúdo vazio é um modo de falha conhecido do modo JSON: vale repetir.
        transitorio = resp.status_code in _TRANSITORIOS or (resp.ok and not texto.strip())
        if transitorio and tentativa < tentativas:
            time.sleep(espera)
            espera *= 2
            continue
        if not resp.ok:
            raise RuntimeError(f"DeepSeek {resp.status_code}: {resp.text[:500]}")
        break

    uso.somar(dados.get("usage"))
    try:
        return schema.model_validate_json(texto), texto
    except ValidationError as e:
        raise ValueError(f"Resposta fora do schema: {e}\n---\n{texto[:2000]}") from e


def para_json(obj: BaseModel) -> dict:
    return json.loads(obj.model_dump_json())
