"""Wikipédia e PMS sem rede: get_json é trocado por um falso."""

import pytest

from radar import config
from radar.collectors import sidra, wikipedia

MESES = ["2026-08", "2026-09", "2026-10"]


def test_wikipedia_soma_verbetes_e_mes_ausente_e_none(monkeypatch):
    respostas = {
        "Food_truck": {"items": [{"timestamp": "2026080100", "views": 100}, {"timestamp": "2026090100", "views": 50}]},
        "Comida_de_rua": {"items": [{"timestamp": "2026080100", "views": 7}]},
    }
    monkeypatch.setattr(wikipedia.time, "sleep", lambda s: None)
    monkeypatch.setattr(wikipedia, "get_json", lambda url, **kw: respostas[url.split("/user/")[1].split("/")[0]])
    t = {"id": "x", "termos": {"padrao": ["a"], "wikipedia": ["Food truck", "Comida de rua"]}}
    c = wikipedia.coletar(t, MESES)
    assert c.serie == {"2026-08": 107, "2026-09": 50, "2026-10": None}
    assert c.unidade == "visualizacoes" and c.documentos == []


def test_wikipedia_sem_verbete_e_erro():
    with pytest.raises(ValueError, match="termos.wikipedia"):
        wikipedia.coletar({"id": "x", "termos": {"padrao": ["a"]}}, MESES)


def test_pms_pega_ultimo_mes_com_dado(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DIR_CONTEXTO", tmp_path)
    linhas = [
        {"D2C": "11624", "D3C": "202608", "V": "6.4"},
        {"D2C": "11624", "D3C": "202609", "V": "5.5"},
        {"D2C": "11626", "D3C": "202608", "V": "2.9"},
        {"D2C": "11626", "D3C": "202609", "V": "3.2"},
        {"D2C": "11626", "D3C": "202610", "V": "..."},
    ]
    monkeypatch.setattr(sidra, "get_json", lambda url, **kw: [{"cabecalho": True}, *linhas])
    pms = sidra.coletar_pms()
    assert pms["mes_referencia"] == "2026-09" and pms["acumulado_12m"] == 3.2
    assert pms["serie_vs_ano_anterior"] == {"2026-08": 6.4, "2026-09": 5.5}
    assert (tmp_path / "pms_alimentacao.json").exists()
