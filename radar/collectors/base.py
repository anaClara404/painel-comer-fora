"""
Contrato comum dos collectors.

Todo collector de TENDÊNCIA implementa:

    coletar(tendencia: dict, meses: list[str]) -> Coleta

e devolve uma série mensal (`serie`, mês -> valor) e, quando a fonte tem
documento citável, os `documentos` que viram candidatos a evidência.

`unidade` diz o que o número da série significa:
    contagem       documentos no mês (OpenAlex, RSS)
    visualizacoes  visitas a verbetes no mês (Wikipédia)
    share          fração dos documentos da coleção no mês (MediaCloud) — corrige
                   o crescimento da própria coleção, que contagem não corrige

Mês sem dado é `None`, não zero: zero é "medido e não houve"; None é "não
medido". Misturar os dois faz uma falha de API parecer queda da tendência.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import time
from dataclasses import asdict, dataclass, field
from typing import Any

from radar import config

USER_AGENT = "radar-comer-fora/0.1 (prototipo de case; dados publicos)"

# Mojibake: texto UTF-8 que alguém leu como Latin-1/cp1252 ("experiÃªncia",
# "GyomÅ"). O MediaCloud devolve parte dos títulos assim. Só mexe quando
# vê o padrão e quando desfazer dá UTF-8 válido; senão devolve o original.
_RE_MOJIBAKE = re.compile("[ÃÂÅÄÆ][-¿ŒœŠšŸŽžƒˆ˜–-…‰‹›€™]")


def corrigir_texto(texto: str | None) -> str:
    if not texto or not _RE_MOJIBAKE.search(texto):
        return texto or ""
    bruto = bytearray()
    for c in texto:
        if ord(c) < 256:
            bruto.append(ord(c))
        else:
            try:
                bruto += c.encode("cp1252")
            except UnicodeEncodeError:
                return texto  # caractere que não veio de cp1252: não é mojibake
    try:
        return bruto.decode("utf-8")
    except UnicodeDecodeError:
        return texto


@dataclass
class Documento:
    fonte: str
    tendencia: str
    titulo: str
    url: str
    data: str  # AAAA-MM-DD
    trecho: str = ""
    # False = conta na série, mas não vira evidência publicada (ex.: diário
    # oficial, que traz nome e CPF de pessoa física).
    publicavel: bool = True
    id: str = field(default="")

    def __post_init__(self) -> None:
        self.titulo = corrigir_texto(self.titulo)
        self.trecho = corrigir_texto(self.trecho)
        if not self.id:
            self.id = hashlib.sha1(f"{self.fonte}|{self.url}".encode()).hexdigest()[:12]


@dataclass
class Coleta:
    fonte: str
    tendencia: str
    unidade: str
    serie: dict[str, float | None]
    documentos: list[Documento] = field(default_factory=list)
    coletado_em: str = field(default_factory=lambda: dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))

    def gravar(self) -> None:
        pasta = config.DIR_RAW / self.fonte
        pasta.mkdir(parents=True, exist_ok=True)
        (pasta / f"{self.tendencia}.json").write_text(
            json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8"
        )


def ler_coleta(fonte: str, tendencia: str) -> dict | None:
    caminho = config.DIR_RAW / fonte / f"{tendencia}.json"
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else None


def get_json(
    url: str,
    params: dict[str, Any] | None = None,
    tentativas: int = 4,
    espera: float = 3.0,
    headers: dict[str, str] | None = None,
) -> Any:
    """GET com backoff para 429/5xx — as APIs públicas brasileiras oscilam."""
    import requests

    for tentativa in range(1, tentativas + 1):
        try:
            r = requests.get(url, params=params, timeout=60, headers=headers or {"User-Agent": USER_AGENT})
            if r.status_code in (429, 500, 502, 503, 504) and tentativa < tentativas:
                time.sleep(espera * 2 ** (tentativa - 1))
                continue
            r.raise_for_status()
            return r.json()
        except requests.ConnectionError:
            if tentativa == tentativas:
                raise
            time.sleep(espera * 2 ** (tentativa - 1))
    raise RuntimeError("inalcançável")
