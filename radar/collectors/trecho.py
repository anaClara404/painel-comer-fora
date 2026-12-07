"""
Trecho do texto para a IA #1 — o pedaço da matéria onde o termo aparece.

Por que existe: o MediaCloud casa o termo no CORPO da matéria, mas no plano
grátis devolve só título e veículo (`expanded` dá 403). Com só o título, a IA #1
lê "Expo Aliança 2026 começa nesta sexta" e não tem como saber que a matéria
fala de food truck no terceiro parágrafo. Então abrimos a página e recortamos:

    1. a janela de texto em volta da primeira ocorrência de um termo; ou
    2. se o termo não aparece no HTML (paywall, página dinâmica), a
       meta description da página — melhor que nada, e a IA vê que é resumo.

Só o trecho vai para a IA. O painel publica título, link e data — nunca o
trecho —, então nome de pessoa que apareça numa matéria não é republicado.

Sem dependência nova: HTML → texto com regex. É grosseiro, mas o objetivo é
achar ~500 caracteres em volta de uma frase, não renderizar a página.
"""

from __future__ import annotations

import html
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor

from radar.collectors.base import USER_AGENT

JANELA = 250          # caracteres de cada lado do termo
MAX_HTML = 2_000_000  # página maior que isso é cortada (não é matéria)
TIMEOUT = 15
PARALELO = 8

_RE_LIXO = re.compile(r"<(script|style|noscript|svg|header|footer|nav)\b.*?</\1>", re.I | re.S)
_RE_TAG = re.compile(r"<[^>]+>")
_RE_ESPACO = re.compile(r"\s+")
_RE_META = re.compile(
    r'<meta[^>]+(?:name|property)=["\'](?:og:description|description)["\'][^>]+content=["\']([^"\']+)["\']'
    r'|<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:name|property)=["\'](?:og:description|description)["\']',
    re.I,
)


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn").lower()


def html_para_texto(pagina: str) -> str:
    sem_lixo = _RE_LIXO.sub(" ", pagina)
    return _RE_ESPACO.sub(" ", html.unescape(_RE_TAG.sub(" ", sem_lixo))).strip()


_OPERADORES = {"and", "or", "not"}


def frases(termos: list[str]) -> list[str]:
    """O que procurar no texto: as frases entre aspas de cada termo e, num termo
    booleano sem aspas ('Mounjaro OR Ozempic'), as palavras fora os operadores."""
    saida = []
    for t in termos:
        aspas = re.findall(r'"([^"]+)"', t)
        soltas = re.sub(r'"[^"]*"', " ", t)
        palavras = [w for w in re.findall(r"[\w'-]+", soltas) if w.lower() not in _OPERADORES]
        if aspas:
            # Num termo booleano, palavra solta costuma ser contexto ("restaurante"): não ancora o recorte.
            saida += aspas
        else:
            saida += palavras
    return saida


def recortar(pagina: str, termos: list[str]) -> str:
    """Janela em volta do primeiro termo encontrado; senão a meta description; senão ''."""
    texto = html_para_texto(pagina)
    # Busca sem acento e sem caixa, mas recorta do texto original. NFD muda o
    # comprimento, então a busca é feita numa versão com o mesmo tamanho.
    plano = "".join((_sem_acento(c) or " ")[:1] for c in texto)
    posicoes = [p for f in frases(termos) if (p := plano.find(_sem_acento(f))) >= 0]
    if posicoes:
        p = min(posicoes)
        ini, fim = max(0, p - JANELA), min(len(texto), p + JANELA)
        return ("…" if ini else "") + texto[ini:fim].strip() + ("…" if fim < len(texto) else "")
    if m := _RE_META.search(pagina):
        return "[resumo da página] " + html.unescape(m.group(1) or m.group(2)).strip()
    return ""


def baixar_trecho(url: str, termos: list[str]) -> str:
    import requests

    try:
        r = requests.get(url, timeout=TIMEOUT, headers={"User-Agent": USER_AGENT}, stream=True)
        if not r.ok or "html" not in r.headers.get("content-type", ""):
            return ""
        bruto = r.raw.read(MAX_HTML, decode_content=True)
        pagina = bruto.decode(r.encoding or "utf-8", errors="replace")
        return recortar(pagina, termos)
    except Exception:  # página fora do ar não derruba a coleta: o documento fica só com o título
        return ""


def trechos(urls: list[str], termos: list[str]) -> list[str]:
    with ThreadPoolExecutor(PARALELO) as ex:
        return list(ex.map(lambda u: baixar_trecho(u, termos), urls))
