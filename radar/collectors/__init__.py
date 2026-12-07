"""Registro dos collectors de tendência. A fonte de contexto (SIDRA) fica fora: não é por tendência."""

from __future__ import annotations

from importlib import import_module

FONTES = ("mediacloud", "openalex", "queridodiario", "rss", "wikipedia")


def collector(fonte: str):
    if fonte not in FONTES:
        raise KeyError(f"fonte desconhecida: {fonte}. Conhecidas: {FONTES}")
    return import_module(f"radar.collectors.{fonte}")
