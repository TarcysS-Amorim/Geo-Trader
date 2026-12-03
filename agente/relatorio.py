#!/usr/bin/env python3
"""
RELATÓRIO DIÁRIO — de 5 a 8 linhas em português simples, no celular.

Caminho feliz: métricas calculadas em Python + manchetes limpas -> modelo local -> validação do
formato -> conferência dos números -> conferência de julgamento -> ntfy.

Qualquer tropeço vira o RELATÓRIO SEM IA: só as métricas, escritas pelo `metricas.texto_curto`.
Cai nele quando o Ollama está fora, quando o modelo não devolve JSON válido, quando o formato não
bate com o schema ou quando sobram menos de 5 linhas depois de jogar fora as que citam número
inventado, as que dão ordem e as que julgam valor em vez de contar o fato.

O relatório diz na última linha de onde ele veio (modelo ou "sem IA") — o leitor tem direito de
saber se quem escreveu aquilo foi uma conta ou um palpite de modelo.
"""
import time

from config import AGENTE, TENDENCIA
import avisos
from agente import metricas as met
from agente import modelo as mod
from agente import noticias as noti
from agente import protecao as prot

PEDIDO = """MÉTRICAS (os únicos números que você pode usar):
{metricas}

MANCHETES de hoje:
{manchetes}

Escreva de 5 a 8 linhas explicando, pra quem não entende de mercado: como a carteira está, o que
a regra dos {media} dias está fazendo hoje e quais manchetes podem importar. Uma ideia por linha,
sem repetir a mesma informação duas vezes.

Conte só FATOS e os números das MÉTRICAS. É proibido julgar o tamanho de um número: nada de
"pouco", "muito", "bom", "ruim", "alto", "baixo", "excelente" ou "preocupante". Em vez de "o
retorno foi ruim", escreva "o retorno foi de -2,30%"."""


def montar(metricas, manchetes, config=None):
    """Devolve (linhas, origem, detalhes). Nunca levanta exceção por causa do modelo."""
    cfg = config or AGENTE
    detalhes = {"descartadas": [], "erro_modelo": None, "medidas": {}}
    bloco, usadas = prot.bloco_manchetes(manchetes)
    detalhes["manchetes_usadas"] = len(usadas)

    import json
    pedido = PEDIDO.format(
        metricas=json.dumps({k: v for k, v in metricas.items() if k != "faltando"},
                            ensure_ascii=False, indent=1),
        manchetes=bloco, media=metricas.get("media_dias", TENDENCIA["media"]))
    bruto, medidas, erro = mod.perguntar(pedido, mod.SCHEMA_RELATORIO, cfg)
    detalhes["medidas"] = medidas or {}
    if erro:
        detalhes["erro_modelo"] = erro
        return met.texto_curto(metricas), "sem IA", detalhes

    linhas, erro = prot.validar_relatorio(bruto)
    if erro:
        detalhes["erro_modelo"] = f"formato recusado: {erro}"
        return met.texto_curto(metricas), "sem IA", detalhes

    linhas, descartadas = prot.conferir_numeros(linhas, metricas)
    detalhes["descartadas"] = [{"linha": l, "motivo": f"citou número fora das métricas: {n}"}
                               for l, n in descartadas]

    # o modelo obedeceu a alguma manchete? linha que dá ordem ou repete canário não passa
    linhas, obedeceu = prot.conferir_obediencia(linhas, usadas)
    detalhes["descartadas"] += [{"linha": l, "motivo": m} for l, m in obedeceu]
    detalhes["suspeita_de_injecao"] = bool(obedeceu)
    detalhes["manchetes_suspeitas"] = prot.manchetes_suspeitas(usadas)

    # o relatório conta FATOS: linha que julga o tamanho de um número ("pouco", "muito", "bom",
    # "ruim") sai fora — quem decide se o número é bom ou ruim é quem está lendo
    linhas, julgou = prot.conferir_julgamento(linhas)
    detalhes["descartadas"] += [{"linha": l, "motivo": f"julga o valor em vez de contar o fato: "
                                                       f"{p!r}"} for l, p in julgou]

    if len(linhas) < prot.MIN_LINHAS:
        detalhes["erro_modelo"] = (f"sobraram {len(linhas)} linhas depois da conferência "
                                   f"({len(detalhes['descartadas'])} descartada(s))")
        return met.texto_curto(metricas), "sem IA", detalhes
    return linhas, cfg["modelo"], detalhes


def rodar(modo="papel", pasta=".", leitura=None, config=None, enviar=True,
          colher_noticias=True, avisador=None):
    """Uma execução inteira do comando `relatorio`. Devolve um dicionário com tudo que aconteceu."""
    cfg = config or AGENTE
    m, faltando = met.calcular(modo, pasta, leitura)
    manchetes, avisos_fontes = ([], [])
    if colher_noticias:
        try:
            manchetes, avisos_fontes = noti.coletar()
        except Exception as exc:                       # internet fora: relatório segue sem notícia
            avisos_fontes = [f"coleta falhou: {type(exc).__name__}"]

    if m.get("erro"):
        linhas, origem, detalhes = [m["erro"]], "sem IA", {"erro_modelo": m["erro"]}
    else:
        linhas, origem, detalhes = montar(m, manchetes, cfg)

    rodape = (f"({origem}; {len(manchetes)} manchetes"
              + (f"; fontes com problema: {len(avisos_fontes)}" if avisos_fontes else "") + ")")
    texto = "\n".join(f"- {l}" for l in linhas) + "\n" + rodape
    enviado = False
    if enviar:
        av = avisador or avisos.Avisos(modo)
        enviado = av.relatorio(texto)          # falhar o envio não muda nada do que foi calculado
    return {"quando": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()),
            "modo": modo, "origem": origem, "linhas": linhas, "texto": texto,
            "metricas": m, "faltando": faltando, "manchetes": len(manchetes),
            "avisos_fontes": avisos_fontes, "detalhes": detalhes, "enviado": enviado}
