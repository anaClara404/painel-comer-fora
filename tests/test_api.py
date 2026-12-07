"""API em modo arquivo: o fluxo inteiro do PM (ver → decidir → registrar resultado)."""

import pytest
from fastapi.testclient import TestClient

from radar import config
from radar.api import app as modulo_app
from radar.db.repositorio import RepositorioArquivo


@pytest.fixture
def cliente(exemplo, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ARQUIVO_RADAR", tmp_path / "radar.json")
    monkeypatch.setattr(config, "ARQUIVO_ACOES", tmp_path / "acoes.json")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("RADAR_TOKEN_ESCRITA", raising=False)
    exemplo.pop("acoes")
    RepositorioArquivo().publicar(exemplo)
    return TestClient(modulo_app.app)


def test_lista_so_publicadas(cliente):
    ids = [t["id"] for t in cliente.get("/api/tendencias").json()]
    assert ids == ["comer_sozinho", "jantar_mais_cedo"]


def test_bloqueada_e_404_mas_aparece_no_health(cliente):
    assert cliente.get("/api/tendencias/comer_na_rua").status_code == 404
    saude = cliente.get("/api/health").json()
    assert saude["publicadas"] == 2
    assert [b["id"] for b in saude["bloqueadas"]] == ["comer_na_rua"]


def test_fluxo_decisao_e_resultado(cliente):
    r = cliente.post("/api/tendencias/comer_sozinho/acoes", json={"decisao": "testar", "experimento": 0, "comentario": "OKR de reservas"})
    assert r.status_code == 201
    acao = r.json()

    painel = cliente.get("/api/painel").json()
    assert painel["contagem"] == {"testar": 1, "acompanhar": 0, "descartar": 0, "sem_decisao": 1}
    assert painel["taxa_conversao"] == 0.5
    assert painel["em_teste"][0]["experimento"] == "Filtro 'Bom para ir sozinho'"

    r = cliente.post(f"/api/acoes/{acao['id']}/resultados", json={"metrica": "Reservas de 1 pessoa", "valor_antes": 100, "valor_depois": 118})
    assert r.status_code == 201
    detalhe = cliente.get("/api/tendencias/comer_sozinho").json()
    assert detalhe["acoes"][0]["resultados"][0]["valor_depois"] == 118


def test_decisao_mais_recente_vale(cliente):
    cliente.post("/api/tendencias/comer_sozinho/acoes", json={"decisao": "testar", "experimento": 0})
    cliente.post("/api/tendencias/comer_sozinho/acoes", json={"decisao": "descartar"})
    item = next(t for t in cliente.get("/api/tendencias").json() if t["id"] == "comer_sozinho")
    assert item["decisao_atual"]["decisao"] == "descartar"


def test_decisao_invalida(cliente):
    assert cliente.post("/api/tendencias/comer_sozinho/acoes", json={"decisao": "talvez"}).status_code == 422


def test_token_de_escrita(cliente, monkeypatch):
    monkeypatch.setenv("RADAR_TOKEN_ESCRITA", "segredo")
    assert cliente.post("/api/tendencias/comer_sozinho/acoes", json={"decisao": "testar"}).status_code == 401
    ok = cliente.post("/api/tendencias/comer_sozinho/acoes", json={"decisao": "testar"}, headers={"X-Radar-Token": "segredo"})
    assert ok.status_code == 201


def test_excluir_decisao_leva_os_resultados_e_volta_a_anterior(cliente):
    primeira = cliente.post("/api/tendencias/comer_sozinho/acoes", json={"decisao": "acompanhar"}).json()
    segunda = cliente.post("/api/tendencias/comer_sozinho/acoes", json={"decisao": "testar", "experimento": 0}).json()
    cliente.post(f"/api/acoes/{segunda['id']}/resultados", json={"metrica": "Reservas", "valor_antes": 1, "valor_depois": 2})

    assert cliente.delete(f"/api/acoes/{segunda['id']}").status_code == 204
    detalhe = cliente.get("/api/tendencias/comer_sozinho").json()
    assert [a["id"] for a in detalhe["acoes"]] == [primeira["id"]]
    item = next(t for t in cliente.get("/api/tendencias").json() if t["id"] == "comer_sozinho")
    assert item["decisao_atual"]["decisao"] == "acompanhar"
    assert cliente.get("/api/painel").json()["em_teste"] == []
    assert cliente.delete(f"/api/acoes/{segunda['id']}").status_code == 404


def test_excluir_exige_token(cliente, monkeypatch):
    acao = cliente.post("/api/tendencias/comer_sozinho/acoes", json={"decisao": "descartar"}).json()
    monkeypatch.setenv("RADAR_TOKEN_ESCRITA", "segredo")
    assert cliente.delete(f"/api/acoes/{acao['id']}").status_code == 401
    assert cliente.delete(f"/api/acoes/{acao['id']}", headers={"X-Radar-Token": "segredo"}).status_code == 204
