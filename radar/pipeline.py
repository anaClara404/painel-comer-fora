"""
Orquestra a rodada. Cada etapa também roda sozinha pelo próprio módulo.

    python -m radar.pipeline coletar [--fonte rss] [--tendencia ID]
    python -m radar.pipeline acumular-rss      # diário: só alimenta o acervo de RSS
    python -m radar.pipeline contexto          # IBGE/SIDRA
    python -m radar.pipeline classificar       # IA #1
    python -m radar.pipeline dimensoes
    python -m radar.pipeline narrativa         # IA #2
    python -m radar.pipeline publicar
    python -m radar.pipeline tudo              # a rodada semanal, na ordem

Use `python -u` (ou PYTHONUNBUFFERED=1) para ver o progresso em tempo real.
"""

from __future__ import annotations

import argparse
import sys

from radar import config


def coletar(fonte: str | None, tendencia: str | None) -> None:
    from radar.collectors import FONTES, collector
    from radar.tendencias import carregar_tendencias

    meses = config.meses_da_janela()
    for t in carregar_tendencias():
        if tendencia and t["id"] != tendencia:
            continue
        for f in t["fontes"]:
            if fonte and f != fonte:
                continue
            if f not in FONTES:
                print(f"  {t['id']}: fonte '{f}' sem collector — ignorada", flush=True)
                continue
            print(f"coletando {f} / {t['id']} ...", flush=True)
            try:
                c = collector(f).coletar(t, meses)
            except Exception as e:  # uma fonte fora do ar não derruba a rodada
                print(f"  {f} / {t['id']}: FALHOU ({e})", flush=True)
                continue
            c.gravar()
            medidos = sum(v is not None for v in c.serie.values())
            print(f"  {medidos}/{len(meses)} meses medidos, {len(c.documentos)} documentos", flush=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("etapa", choices=["coletar", "acumular-rss", "contexto", "classificar", "dimensoes", "narrativa", "publicar", "tudo"])
    ap.add_argument("--fonte")
    ap.add_argument("--tendencia")
    args = ap.parse_args(argv)
    e = args.etapa

    if e == "acumular-rss":
        from radar.collectors import rss
        print(f"rss: {rss.acumular()} itens novos no acervo")
        return 0
    if e in ("coletar", "tudo"):
        if e == "tudo":
            from radar.collectors import rss
            print(f"rss: {rss.acumular()} itens novos no acervo", flush=True)
        coletar(args.fonte, args.tendencia)
    if e in ("contexto", "tudo"):
        from radar.collectors import sidra
        ind = sidra.coletar_contexto()["indicadores"]["alimentacao_fora_do_domicilio"]
        print(f"IPCA alimentação fora do domicílio, 12 meses: {ind['acumulado_12m']}%", flush=True)
        try:  # PMS fora do ar não derruba a rodada: o painel só não mostra o número
            pms = sidra.coletar_pms()
            print(f"PMS volume serviços de alimentação, 12 meses até {pms['mes_referencia']}: {pms['acumulado_12m']}%", flush=True)
        except Exception as ex:
            print(f"PMS: FALHOU ({ex})", flush=True)
    if e in ("classificar", "tudo"):
        from radar.classify import relevancia
        relevancia.main(["--tendencia", args.tendencia] if args.tendencia else [])
    if e in ("dimensoes", "tudo"):
        from radar.series import dimensoes
        dimensoes.calcular()
        print("dimensões calculadas", flush=True)
    rc = 0
    if e in ("narrativa", "tudo"):
        from radar.narrativa import gerar
        rc = gerar.main(["--tendencia", args.tendencia] if args.tendencia else [])
    if e in ("publicar", "tudo"):
        from radar.publish import publicar
        publicar.main()
    return rc


if __name__ == "__main__":
    sys.exit(main())
