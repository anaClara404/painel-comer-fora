"""As regras do validador da IA #2 — cada teste é um risco que a regra trata."""

import copy

import pytest

from radar.narrativa.campos import JogadasComerFora
from radar.narrativa.validar import validar


@pytest.fixture
def caso(exemplo):
    t = exemplo["tendencias"][0]
    evid = {e["id"]: e for e in t["evidencias"]}
    entrada = "\n".join(f"{e['id']} {e['titulo']}" for e in t["evidencias"])
    return t["jogadas"], evid, entrada


def _rodar(jogadas, evid, entrada):
    return validar(JogadasComerFora.model_validate(jogadas), evid, entrada)


def test_exemplos_do_front_passam(exemplo):
    # O fixture do front é o "golden" da IA #2: se ele não passa, ou o
    # validador ou o exemplo está errado.
    for t in exemplo["tendencias"]:
        if t["jogadas"]:
            evid = {e["id"]: e for e in t["evidencias"]}
            assert _rodar(t["jogadas"], evid, "") == [], t["id"]


def test_numero_inventado_e_barrado(caso):
    j, evid, entrada = caso
    j = copy.deepcopy(j)
    j["frase_produto"] = "O Comer Fora já tem 35% das reservas de 1 pessoa."
    erros = _rodar(j, evid, entrada)
    assert any("35%" in e for e in erros)


def test_numero_presente_na_evidencia_passa(caso):
    j, evid, entrada = caso
    j = copy.deepcopy(j)
    j["frase_produto"] = "Reservas de 1 pessoa subiram 35% na pesquisa citada."
    assert not _rodar(j, evid, entrada + "\nE9 pesquisa: alta de 35% em reservas")


def test_evidencia_inexistente(caso):
    j, evid, entrada = caso
    j = copy.deepcopy(j)
    j["usuario"]["evidencias"] = ["E99"]
    assert any("E99" in e for e in _rodar(j, evid, entrada))


def test_experimento_fora_das_etapas(caso):
    j, evid, entrada = caso
    j = copy.deepcopy(j)
    j["experimentos"][0]["etapa"] = "retorno"
    assert any("retorno" in e and "etapas listadas" in e for e in _rodar(j, evid, entrada))


def test_hipotese_sem_formato(caso):
    j, evid, entrada = caso
    j = copy.deepcopy(j)
    j["experimentos"][0]["hipotese"] = "Um filtro deve aumentar reservas."
    assert any("hipotese" in e for e in _rodar(j, evid, entrada))


def test_confianca_alta_com_uma_fonte(caso):
    j, evid, entrada = caso
    j = copy.deepcopy(j)
    j["confianca"] = "alta"
    for bloco in [*j["etapas"], j["usuario"], j["restaurante"]]:
        bloco["evidencias"] = ["E1"]
    assert any("confianca" in e for e in _rodar(j, evid, entrada))


def test_dado_pessoal(caso):
    j, evid, entrada = caso
    j = copy.deepcopy(j)
    j["restaurante"]["barreira"] = "Contato do dono: fulano@exemplo.com"
    assert any("e-mail" in e for e in _rodar(j, evid, entrada))


def test_texto_longo(caso):
    j, evid, entrada = caso
    j = copy.deepcopy(j)
    j["frase_produto"] = "x" * 200
    assert any("frase_produto" in e and "200" in e for e in _rodar(j, evid, entrada))
