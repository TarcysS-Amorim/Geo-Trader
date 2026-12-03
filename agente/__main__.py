#!/usr/bin/env python3
"""
A porta de entrada do agente:  python -m agente <comando>

  relatorio    métricas + manchetes -> 5 a 8 linhas em português -> ntfy
  sombra       a opinião do dia por moeda -> agente/dados/sombra.jsonl (nunca executada)
  consulta     sobe o serviço do cérebro em 127.0.0.1 (POST /consulta), pro bot perguntar
  avaliar      compara as opiniões antigas com o preço e com a regra
  metricas     só as métricas, em JSON (sem IA, sem rede além da Binance pública)
  noticias     só as manchetes de hoje (sem IA)

Opções comuns:
  --modo papel|demo|real   de qual estado ler (padrão: papel)
  --sem-envio              não manda nada pro ntfy (só mostra na tela)
  --sem-noticias           não vai nos RSS (útil pra testar offline)
  --json                   imprime o resultado inteiro em JSON

Só do `consulta`:
  --porta N                em que porta escutar (padrão: 8766)
  --dados PASTA            onde gravar as manchetes do dia (padrão: agente/dados)

Este programa é um ANALISTA: ele lê, escreve e registra. Não existe aqui nenhum caminho que
mande ordem — nem com erro, nem com manchete maliciosa, nem se o modelo pedir.
"""
import argparse
import json
import sys


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m agente", add_help=True,
                                description="agente analista do Geo-Trader (nunca opera)")
    p.add_argument("comando", choices=["relatorio", "sombra", "consulta", "avaliar",
                                       "metricas", "noticias"])
    p.add_argument("--modo", default="papel", choices=["papel", "demo", "real"])
    p.add_argument("--pasta", default=".", help="onde estão o estado e o log do bot")
    p.add_argument("--sem-envio", action="store_true")
    p.add_argument("--sem-noticias", action="store_true")
    p.add_argument("--forcar", action="store_true", help="sombra: grava de novo mesmo já tendo hoje")
    p.add_argument("--json", action="store_true")
    p.add_argument("--porta", type=int, default=None, help="consulta: porta do serviço")
    p.add_argument("--dados", default=None, help="consulta: pasta das manchetes do dia")
    a = p.parse_args(argv)

    if a.comando == "consulta":
        from agente import servidor
        return servidor.main(a.porta, a.dados)

    if a.comando == "metricas":
        from agente import metricas as met
        m, faltando = met.calcular(a.modo, a.pasta)
        if a.json:
            print(json.dumps(m, ensure_ascii=False, indent=1))
        else:
            for l in met.texto_curto(m):
                print(l)
            if faltando:
                print("\nnão deu pra calcular: " + "; ".join(faltando))
        return 0 if not m.get("erro") else 1

    if a.comando == "noticias":
        from agente import noticias as noti
        lista, avisos_fontes = noti.coletar()
        if a.json:
            print(json.dumps({"manchetes": lista, "avisos": avisos_fontes},
                             ensure_ascii=False, indent=1))
        else:
            for i, h in enumerate(lista):
                print(f"[{i:2d}] ({h['fonte']}) {h['titulo']}")
            print(f"\n{len(lista)} manchetes"
                  + (f" | fontes com problema: {', '.join(avisos_fontes)}" if avisos_fontes else ""))
        return 0

    if a.comando == "relatorio":
        from agente import relatorio as rel
        r = rel.rodar(a.modo, a.pasta, enviar=not a.sem_envio,
                      colher_noticias=not a.sem_noticias)
        if a.json:
            print(json.dumps(r, ensure_ascii=False, indent=1, default=str))
        else:
            print(r["texto"])
            if r["detalhes"].get("erro_modelo"):
                print(f"\n(motivo do relatório sem IA: {r['detalhes']['erro_modelo']})")
            for d in r["detalhes"].get("descartadas", []):
                print(f"(linha descartada por citar número fora das métricas {d['numeros']}: "
                      f"{d['linha'][:120]})")
            if not a.sem_envio:
                print(f"\nenviado pro ntfy: {'sim' if r['enviado'] else 'não'}")
        return 0

    if a.comando == "sombra":
        from agente import sombra as sb
        r = sb.rodar(a.modo, a.pasta, colher_noticias=not a.sem_noticias, forcar=a.forcar)
        if a.json:
            print(json.dumps(r, ensure_ascii=False, indent=1, default=str))
        elif r.get("gravado"):
            print(f"opinião de {r['dia']} gravada em {r['arquivo']} (nunca será executada):")
            for o in r["linha"]["opinioes"]:
                print(f"  {o['moeda']}: {o['acao']} (confiança {o['confianca']})")
                for motivo in o["motivos"]:
                    print(f"      - {motivo}")
        else:
            print(f"nada gravado: {r.get('motivo')}")
        return 0 if r.get("gravado") else 1

    if a.comando == "avaliar":
        from agente import avaliar as av
        r = av.avaliar()
        if a.json:
            print(json.dumps(r, ensure_ascii=False, indent=1, default=str))
        else:
            for l in av.texto(r):
                print(l)
        return 0

    return 2


if __name__ == "__main__":
    sys.exit(main())
