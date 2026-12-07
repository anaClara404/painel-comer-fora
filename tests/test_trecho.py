"""Recorte do trecho para a IA #1 e remontagem do resumo do OpenAlex — sem rede."""

from radar.collectors import trecho
from radar.collectors.openalex import resumo

PAGINA = """<html><head><meta property="og:description" content="Resumo da matéria">
<script>var x = "food truck no script não conta";</script></head>
<body><nav>Menu Food Truck</nav><p>Texto inicial. """ + "palavra " * 100 + """</p>
<p>A prefeitura liberou a feira gastronômica &amp; os food trucks na praça.</p></body></html>"""


def test_recorta_em_volta_do_termo_ignorando_acento_caixa_script_e_menu():
    t = trecho.recortar(PAGINA, ['"feira gastronomica"', '"Food Truck"'])
    assert "liberou a feira gastronômica & os food trucks" in t
    assert t.startswith("…") and "script" not in t and "Menu" not in t


def test_sem_termo_cai_na_meta_description():
    assert trecho.recortar(PAGINA, ['"parklet"']) == "[resumo da página] Resumo da matéria"


def test_sem_termo_e_sem_meta_e_vazio():
    assert trecho.recortar("<p>nada aqui</p>", ['"parklet"']) == ""


def test_falha_de_rede_devolve_vazio(monkeypatch):
    import requests

    def explode(*a, **kw):
        raise requests.ConnectionError("fora do ar")

    monkeypatch.setattr(requests, "get", explode)
    assert trecho.trechos(["https://x", "https://y"], ['"a"']) == ["", ""]


def test_resumo_openalex_remonta_indice_invertido():
    assert resumo({"comer": [1], "Pessoas": [0], "sozinhas.": [2]}) == "Pessoas comer sozinhas."
    assert resumo(None) == ""
    assert resumo({"a": [0], "b": [1]}, limite=1) == "a…"


def test_frases_de_termos_booleanos():
    assert trecho.frases(['"meia porção"']) == ["meia porção"]
    assert trecho.frases(['("canetas emagrecedoras" OR Mounjaro) AND (restaurante OR cardápio)']) == ["canetas emagrecedoras"]
    assert trecho.frases(["omakase"]) == ["omakase"]
    assert trecho.frases(["Mounjaro OR Ozempic"]) == ["Mounjaro", "Ozempic"]


def test_corrige_mojibake_e_nao_estraga_texto_bom():
    from radar.collectors.base import corrigir_texto
    assert corrigir_texto("GyomÅ\x8d cria experiÃªncia inÃ©dita") == "Gyomō cria experiência inédita"
    assert corrigir_texto("Ã\u0080 la carte â€” coraÃ§Ã£o") == "À la carte — coração"
    for bom in ["Comer na rua — calçada", "Ação e preço", "", None]:
        assert corrigir_texto(bom) == (bom or "")
