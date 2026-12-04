#!/usr/bin/env python3
"""
A PONTA DO BOT na conversa com a IA — "os braços" perguntando ao "cérebro".

Quem começa a conversa é SEMPRE o bot, e ele começa depois de já saber o que vai fazer: primeiro
a regra dos 200 dias decide sozinha, com os mesmos dados de sempre; só então o bot pergunta à IA
o que ela acha. A IA nunca sabe o que a regra decidiu — o que vai na pergunta é a lista branca do
`fatos.py` (símbolo, preço, variação de 7 e 30 dias, volume), montada por adição.

Não existe aqui nenhum caminho de volta que mande ordem. O máximo que a resposta da IA consegue
fazer, e só no nível "freio", é IMPEDIR uma compra que a regra ia fazer. Ela não compra, não
vende e não muda o estado dos bolsos.

OS TRÊS NÍVEIS

  desligado .. nem pergunta. O bot é exatamente o de antes da IA existir;
  sombra ..... pergunta, grava a resposta e IGNORA. A decisão final é sempre a da regra. É assim
               que se junta histórico honesto pra, meses depois, saber se valeria a pena ouvir;
  freio ...... a ÚNICA interferência permitida: um "comprar" da regra vira "esperar" quando a IA
               diz "esperar" com confiança acima do limite. Nunca o contrário, nunca uma venda,
               nunca uma compra que a regra não pediu. Está escrito, testado e DESLIGADO — o
               módulo NixOS nem aceita este nível por enquanto (ver pesquisa/agente/CRITERIO.md).

QUANDO DÁ ERRADO: serviço fora do ar, timeout, JSON quebrado, resposta fora do formato — o bot
segue a regra e registra o motivo. A IA é um conselho; a regra é o chefe.

O REGISTRO: uma linha por consulta em agente/dados/consultas.jsonl, só de acréscimo. É a única
coisa que este módulo grava, e ele não toca em estado, log nem csv do bot. Cada linha carrega o
`prompt_id` que o cérebro devolveu — a impressão digital da pergunta que foi feita. Mudou o
cérebro (modelo, instrução ou perfil), muda o id, e o placar do `avaliar` recomeça a contagem.
As linhas antigas, sem esse campo, contam como "anterior" e nunca são editadas.
"""
import json
import os
import time
import urllib.error
import urllib.request

from config import AGENTE, IA
import fatos

ARQUIVO = "consultas.jsonl"
NIVEIS = ("desligado", "sombra", "freio")
ACOES = ("comprar", "vender", "esperar")
ACOES_DA_REGRA = ("comprar", "vender", "nada")


# ----------------------------------------------------------------- a pergunta
def acao_da_regra(alvo, tem):
    """O que a regra faria agora: comprar, vender ou nada (o bolso já está no estado certo)."""
    if alvo is None:
        return "nada"
    if alvo and not tem:
        return "comprar"
    if tem and not alvo:
        return "vender"
    return "nada"


def perguntar(simbolo, diario, preco=None, config=None):
    """Manda as métricas permitidas pro /consulta. Devolve (resposta, erro). Nunca levanta.

    O corpo é montado pelo `fatos.da_moeda`: é por construção que a decisão da regra não vai
    junto — ela nem chega a entrar nesta função.
    """
    cfg = config or IA
    metricas = fatos.da_moeda(simbolo, diario, preco)
    url = cfg.get("consulta_url") or IA["consulta_url"]
    pedido = urllib.request.Request(
        url, data=json.dumps(metricas).encode("utf-8"), method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "geo-trader-bot"})
    try:
        with urllib.request.urlopen(pedido, timeout=float(cfg.get("consulta_timeout") or 600)) as r:
            corpo = json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        detalhe = e.read().decode("utf-8", "replace")[:300]
        try:
            detalhe = json.loads(detalhe).get("erro", detalhe)
        except Exception:
            pass
        return metricas, None, f"HTTP {e.code}: {detalhe}"
    except Exception as exc:                      # serviço fora do ar, timeout, DNS, JSON torto
        return metricas, None, f"{type(exc).__name__}: {exc}"
    resposta, erro = validar_resposta(corpo)
    return metricas, resposta, erro


# ----------------------------------------------------------------- a resposta
def validar_resposta(corpo):
    """A SEGUNDA conferência, deste lado do cabo. Devolve (resposta, erro).

    O serviço de consulta já validou tudo isso. Conferir de novo aqui não é desconfiança do
    código do agente: é que o bot é quem tem as chaves, e quem tem as chaves não aceita nada só
    porque veio por um socket. Se a resposta não bater com o formato, ela é jogada fora e a
    regra decide sozinha.
    """
    if not isinstance(corpo, dict):
        return None, "a resposta não é um objeto JSON"
    if corpo.get("erro"):
        return None, str(corpo["erro"])[:300]
    acao = str(corpo.get("acao", "")).lower().strip()
    if acao not in ACOES:
        return None, f"ação desconhecida: {acao!r}"
    try:
        conf = float(corpo.get("confianca"))
    except (TypeError, ValueError):
        return None, "confiança inválida"
    if not 0.0 <= conf <= 1.0:
        return None, f"confiança fora de 0..1: {conf}"
    motivos = [str(x)[:300] for x in (corpo.get("motivos") or []) if str(x).strip()][:4]
    usadas = [int(i) for i in (corpo.get("manchetes_usadas") or []) if isinstance(i, int)][:6]
    # a impressão digital do cérebro que respondeu. Campo novo: resposta sem ele não é recusada
    # (um cérebro antigo noutra máquina continua servindo), só fica sem id.
    pid = "".join(c for c in str(corpo.get("prompt_id") or "") if c.isalnum())[:32] or None
    return {"acao": acao, "confianca": round(conf, 2), "motivos": motivos,
            "manchetes_usadas": usadas, "prompt_id": pid}, None


# ----------------------------------------------------------------- o freio
def aplicar(nivel, acao_regra, resposta, limite=None):
    """Devolve (ação final, motivo). A única mudança possível é comprar -> nada.

    No fim tem uma trava burra de propósito: qualquer resultado que não seja "a ação da regra" ou
    "o freio segurando uma compra" é descartado e a regra volta a valer. Se um dia alguém mexer
    na lógica acima e errar, o erro não vira ordem.
    """
    limite = float(IA["freio_confianca_min"] if limite is None else limite)
    if nivel != "freio" or acao_regra != "comprar" or not resposta:
        return acao_regra, f"nível {nivel}: a decisão é a da regra"
    if resposta["acao"] != "esperar":
        return acao_regra, (f"freio não se aplica: a IA disse {resposta['acao']}, "
                            f"e o freio só segura compra quando ela diz esperar")
    if resposta["confianca"] <= limite:
        return acao_regra, (f"freio não se aplica: confiança {resposta['confianca']} "
                            f"não passa de {limite}")
    final = "nada"
    if final not in ACOES_DA_REGRA or (final != acao_regra and
                                       not (acao_regra == "comprar" and final == "nada")):
        return acao_regra, "freio tentou fazer algo que não pode; a regra vale"   # nunca acontece
    return final, (f"freio: a regra mandava comprar, a IA disse esperar com confiança "
                   f"{resposta['confianca']} (limite {limite})")


# ----------------------------------------------------------------- o registro
def caminho(pasta=None):
    base = pasta or IA.get("pasta_dados") or AGENTE.get("pasta_dados", "agente/dados")
    os.makedirs(base, exist_ok=True)
    return os.path.join(base, ARQUIVO)


def acrescentar(linha, pasta=None):
    """Grava UMA linha no fim do jsonl. Modo 'a': o que já está escrito não é tocado.

    Consulta velha é registro histórico — se der pra editar depois, a comparação de daqui a seis
    meses não vale nada.
    """
    arq = caminho(pasta)
    with open(arq, "a", encoding="utf-8") as f:
        f.write(json.dumps(linha, ensure_ascii=False) + "\n")
    return arq


def ler_tudo(pasta=None):
    """Todas as consultas já gravadas. Linha estragada é pulada, não derruba a leitura.

    O `sombra.jsonl` e o `sombra_v1.jsonl` NÃO entram aqui: eram opiniões de outra arquitetura
    (o agente perguntando sozinho, com a regra dentro do prompt). Misturar as séries seria
    comparar respostas de perguntas diferentes.
    """
    arq = caminho(pasta)
    if not os.path.exists(arq):
        return []
    saida = []
    with open(arq, encoding="utf-8") as f:
        for l in f:
            l = l.strip()
            if not l:
                continue
            try:
                saida.append(json.loads(l))
            except Exception:
                continue
    return saida


# ----------------------------------------------------------------- uma consulta inteira
def consultar(simbolo, diario, acao_regra, modo="papel", preco=None, config=None,
              pasta_dados=None, gravar=True, dia=None):
    """Pergunta, valida, decide e grava. Devolve (ação final, registro).

    NUNCA levanta exceção e NUNCA devolve uma ação que a regra não poderia ter tomado.
    """
    cfg = config or IA
    nivel = str(cfg.get("nivel_ia") or "desligado").lower()
    if nivel not in NIVEIS:
        nivel = "desligado"
    if nivel == "desligado":
        return acao_regra, None                     # não pergunta, não grava, não muda nada

    try:
        metricas, resposta, erro = perguntar(simbolo, diario, preco, cfg)
    except Exception as exc:                        # defesa extra: nada daqui derruba a rodada
        metricas, resposta, erro = fatos.da_moeda(simbolo, diario, preco), None, \
            f"{type(exc).__name__}: {exc}"

    if resposta:
        final, motivo = aplicar(nivel, acao_regra, resposta, cfg.get("freio_confianca_min"))
    else:
        final, motivo = acao_regra, f"sem opinião ({erro}); a decisão é a da regra"

    registro = {
        "data": dia or time.strftime("%Y-%m-%d", time.gmtime()),
        "quando": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime()),
        "modo": modo,
        "moeda": simbolo,
        "nivel": nivel,
        "metricas_enviadas": metricas,
        "resposta": resposta,
        "erro": erro,
        "decisao_regra": acao_regra,
        "decisao_final": final,
        "motivo_final": motivo,
        "prompt_id": (resposta or {}).get("prompt_id"),
        "versao": 2,          # v1 = sem prompt_id; as linhas antigas valem como "anterior"
    }
    if gravar:
        try:
            registro["arquivo"] = acrescentar(registro, pasta_dados)
        except Exception as exc:                    # disco cheio não pode derrubar a rodada
            registro["erro_ao_gravar"] = f"{type(exc).__name__}: {exc}"
    return final, registro
