"""Cliente DeepSeek sem rede: requests.post é trocado por um falso."""

import json

import pytest
from pydantic import BaseModel

from radar.llm import deepseek


class Saida(BaseModel):
    ok: bool
    nota: int


class _Resp:
    def __init__(self, status, corpo):
        self.status_code, self._corpo = status, corpo
        self.ok = 200 <= status < 300
        self.text = json.dumps(corpo)

    def json(self):
        return self._corpo


def _resposta(conteudo):
    return _Resp(200, {
        "choices": [{"message": {"content": conteudo}}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 5, "completion_tokens_details": {"reasoning_tokens": 2}},
    })


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "teste")
    monkeypatch.setattr(deepseek.time, "sleep", lambda s: None)


def test_valida_e_soma_uso(monkeypatch):
    enviados = []
    monkeypatch.setattr(deepseek.requests, "post", lambda url, **kw: enviados.append(kw["json"]) or _resposta('{"ok": true, "nota": 3}'))
    conversa, uso = deepseek.Conversa(), deepseek.Uso()
    conversa.usuario("oi")
    obj, cru = deepseek.gerar_estruturado(modelo_id="m", sistema="S", conversa=conversa, schema=Saida, uso=uso, temperatura=0)
    assert obj == Saida(ok=True, nota=3)
    assert (uso.entrada, uso.saida, uso.raciocinio, uso.chamadas) == (10, 5, 2, 1)
    corpo = enviados[0]
    assert corpo["response_format"] == {"type": "json_object"} and corpo["temperature"] == 0
    assert corpo["messages"][0]["role"] == "system" and '"nota"' in corpo["messages"][0]["content"]
    assert corpo["messages"][1] == {"role": "user", "content": "oi"}


def test_repete_em_429_e_conteudo_vazio(monkeypatch):
    fila = [_Resp(429, {}), _resposta(""), _resposta('{"ok": false, "nota": 0}')]
    monkeypatch.setattr(deepseek.requests, "post", lambda url, **kw: fila.pop(0))
    obj, _ = deepseek.gerar_estruturado(modelo_id="m", sistema="S", conversa=deepseek.Conversa(), schema=Saida, uso=deepseek.Uso())
    assert obj.nota == 0 and not fila


def test_fora_do_schema_e_erro(monkeypatch):
    monkeypatch.setattr(deepseek.requests, "post", lambda url, **kw: _resposta('{"ok": "talvez"}'))
    with pytest.raises(ValueError, match="fora do schema"):
        deepseek.gerar_estruturado(modelo_id="m", sistema="S", conversa=deepseek.Conversa(), schema=Saida, uso=deepseek.Uso())


def test_saldo_insuficiente_nao_repete(monkeypatch):
    chamadas = []
    monkeypatch.setattr(deepseek.requests, "post", lambda url, **kw: chamadas.append(1) or _Resp(402, {"error": "Insufficient Balance"}))
    with pytest.raises(RuntimeError, match="402"):
        deepseek.gerar_estruturado(modelo_id="m", sistema="S", conversa=deepseek.Conversa(), schema=Saida, uso=deepseek.Uso())
    assert len(chamadas) == 1
