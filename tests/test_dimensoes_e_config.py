import datetime as dt

from radar import config
from radar.series.dimensoes import _aceleracao, _nivel
from radar.tendencias import carregar_tendencias


def test_janela_exclui_mes_corrente():
    meses = config.meses_da_janela(dt.date(2026, 12, 5), 12)
    assert meses[0] == "2025-12" and meses[-1] == "2026-11" and len(meses) == 12


def test_limites_do_mes_dezembro():
    assert config.limites_do_mes("2026-12") == (dt.date(2026, 12, 1), dt.date(2026, 12, 31))


def test_aceleracao_ignora_none_e_limita():
    serie = {f"2026-{m:02d}": v for m, v in zip(range(1, 8), [None, 1, 1, 1, 10, 10, 10])}
    assert _aceleracao(serie) == 100.0  # +900% vira o teto
    assert _nivel(serie) == 10


def test_aceleracao_base_zero_e_none():
    serie = {f"2026-{m:02d}": v for m, v in zip(range(1, 7), [0, 0, 0, 3, 3, 3])}
    assert _aceleracao(serie) is None


def test_yamls_das_tendencias_carregam():
    ids = [t["id"] for t in carregar_tendencias()]
    assert {"comer_sozinho", "jantar_mais_cedo", "comer_na_rua"} <= set(ids)
