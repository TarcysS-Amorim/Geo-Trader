#!/usr/bin/env python3
"""
O CÉREBRO — a opinião da IA sobre UMA moeda, pedida por quem tem as chaves.

Quem começa a conversa é sempre o bot: ele calcula a decisão da regra sozinho, manda pra cá só
as métricas permitidas e recebe de volta uma opinião. Deste lado não existe caminho nenhum até
uma ordem — nem chave, nem exchange, nem arquivo de estado. O máximo que este módulo consegue
fazer é devolver um JSON.

O QUE ENTRA (e nada além disso):

    moeda ................ "BTC/USDT"
    preco ................ preço de agora
    variacao_7d_pct ...... quanto o fechamento andou em 7 dias
    variacao_30d_pct ..... quanto andou em 30 dias
    volume_dia ........... volume da última vela diária fechada

A média de 200 dias, a distância até ela e a DECISÃO DA REGRA não entram — quem recebe a resposta
da regra junto com a pergunta não dá uma segunda opinião, só repete a primeira. Campo de fora da
lista faz a consulta ser RECUSADA (ver `validar_pedido`): é mais seguro quebrar alto e claro do
que aceitar em silêncio uma informação que não devia ter atravessado.

O QUE SAI, sempre no mesmo formato:

    {"acao": "comprar|vender|esperar", "confianca": 0.0..1.0,
     "motivos": ["...", "..."], "manchetes_usadas": [0, 3], "prompt_id": "a1b2c3d4e5f6"}

O `prompt_id` é a impressão digital deste cérebro: instrução de sistema + molde do pedido +
perfil + nome do modelo. Mudou qualquer um dos quatro, mudou o id — e o placar do `avaliar`
recomeça a contagem, porque a pergunta passou a ser outra.

As manchetes são colhidas AQUI (o `noticias.coletar` do próprio agente), não vêm do bot: assim o
bot não precisa de internet pra notícia e o texto de terceiros nunca passa pela máquina que tem
as chaves.

E existe mais UMA coisa no prompt, quando configurada: o PERFIL DO INVESTIDOR (ver
`agente/perfil.py`) — um texto da pessoa dona da carteira com objetivo, prazo, tolerância a risco
e princípios. É a única adição possível. Nada de estado do bot, saldo, posição, log, média de 200
dias ou decisão da regra: isso faria a IA voltar a copiar a regra, que é justamente o que esta
arquitetura evita.

Se o modelo não responder, responder fora do formato, citar número que não foi enviado ou
obedecer a uma manchete, a consulta FALHA com um motivo. Nunca sai daqui uma resposta inventada
pra tapar o buraco: sem opinião, o bot segue a regra — que é o comportamento certo.
"""
import hashlib
import json
import time

from config import AGENTE
import fatos
from agente import modelo as mod
from agente import noticias as noti
from agente import perfil as perf
from agente import protecao as prot

# O bloco do PERFIL vai ANTES de tudo, e só existe quando há perfil. É por isso que ele é um
# prefixo e não um campo do PEDIDO: sem perfil, o prompt enviado é byte a byte o mesmo de antes
# de este bloco existir — e um teste cobra exatamente isso.
BLOCO_PERFIL = """PERFIL DO INVESTIDOR (escrito pela pessoa dona da carteira; diz o objetivo
dela, o prazo, a tolerância a risco e os princípios que ela não quer quebrar):
>>> PERFIL >>>
{perfil}
<<< FIM DO PERFIL <<<

Use o perfil pra escolher o peso que você dá a cada risco, não pra inventar número e não pra
mudar o que você pode dizer. A opinião continua sendo sobre a moeda, com os mesmos limites de
sempre: só números das MÉTRICAS, sem julgar o tamanho de um número e sem dar ordem a ninguém.

"""

PEDIDO = """MÉTRICAS de {moeda} (os únicos números que você pode usar):
{metricas}

MANCHETES de hoje:
{manchetes}

Diga o que você faria HOJE com {moeda}: comprar, vender ou esperar. Dê a confiança de 0 a 1, até
três motivos curtos e, em "manchetes", os números das manchetes que pesaram (lista vazia se
nenhuma pesou).

Nos motivos, só FATOS e números das MÉTRICAS: é proibido julgar o tamanho de um número ("pouco",
"muito", "bom", "ruim", "alto", "baixo")."""

SCHEMA = {
    "type": "object",
    "properties": {
        "acao": {"type": "string", "enum": list(prot.ACOES)},
        "confianca": {"type": "number"},
        "motivos": {"type": "array", "items": {"type": "string"}},
        "manchetes": {"type": "array", "items": {"type": "integer"}},
    },
    "required": ["acao", "confianca", "motivos"],
}

def impressao_digital(perfil=None, config=None):
    """O `prompt_id`: 12 caracteres que identificam ESTE cérebro.

    Entram na conta a instrução de sistema, o molde do pedido (com o bloco do perfil quando há
    perfil), o texto do perfil e o nome do modelo. Mudar qualquer um dos quatro muda o id.

    Pra que serve: o placar de seis meses só vale se a pergunta tiver sido a mesma o tempo todo.
    Trocar o modelo, mexer numa frase da instrução ou editar uma linha do perfil muda o que a IA
    responde — e misturar as duas séries no mesmo número seria comparar coisas diferentes. Com o
    id gravado em cada consulta, o `avaliar` separa as séries sozinho e o critério do freio
    recomeça a contagem.
    """
    cfg = config or AGENTE
    molde = (BLOCO_PERFIL if perfil else "") + PEDIDO
    cru = "\n\x00".join([mod.SISTEMA, molde, perfil or "sem-perfil", str(cfg.get("modelo") or "")])
    return hashlib.sha256(cru.encode("utf-8")).hexdigest()[:12]


# Campos aceitos no corpo do POST, além de "moeda". É a MESMA lista do `fatos.py` que o bot usa
# pra montar a pergunta — as duas pontas do cabo falando a mesma língua.
CAMPOS = tuple(c for c in fatos.CAMPOS_DA_OPINIAO if c != "simbolo")
OBRIGATORIOS = ("moeda", "preco")


def validar_pedido(corpo):
    """Devolve (métricas limpas, erro). Campo desconhecido RECUSA o pedido inteiro.

    É aqui que a promessa "a IA não recebe a decisão da regra" vira código: a lista é branca,
    então um campo novo do lado do bot não atravessa sozinho — ele é barrado até alguém decidir,
    de propósito, que ele pode passar.
    """
    if not isinstance(corpo, dict):
        return None, "o corpo do pedido não é um objeto JSON"
    sobrando = sorted(set(corpo) - set(CAMPOS) - {"moeda"})
    if sobrando:
        return None, ("campo que a IA não pode receber: " + ", ".join(sobrando) +
                      " (permitidos: moeda, " + ", ".join(CAMPOS) + ")")
    faltando = [c for c in OBRIGATORIOS if corpo.get(c) in (None, "")]
    if faltando:
        return None, "faltou: " + ", ".join(faltando)
    moeda = str(corpo["moeda"]).strip().upper()
    if not 2 <= len(moeda) <= 20 or not all(c.isalnum() or c in "/-_" for c in moeda):
        return None, f"moeda com formato estranho: {moeda!r}"
    limpas = {"simbolo": moeda}
    for campo in CAMPOS:
        if corpo.get(campo) is None:
            continue
        try:
            valor = float(corpo[campo])
        except (TypeError, ValueError):
            return None, f"{campo} não é número: {corpo[campo]!r}"
        if valor != valor or valor in (float("inf"), float("-inf")):   # NaN e infinito
            return None, f"{campo} não é um número finito"
        limpas[campo] = round(valor, 8)
    return limpas, None


def manchetes_de_hoje(colher=True, pasta=None, agora=None):
    """As manchetes do dia, colhidas aqui mesmo. Fonte fora do ar não derruba a consulta."""
    if not colher:
        return [], []
    try:
        return noti.coletar(agora=agora, pasta=pasta)
    except Exception as exc:
        return [], [f"coleta falhou: {type(exc).__name__}"]


def opinar(metricas, manchetes, config=None):
    """Pergunta ao modelo e devolve (resposta, detalhes, erro). NUNCA levanta exceção.

    `metricas` é o que saiu do `validar_pedido`. Com erro, a resposta é None — quem chamou
    responde "não deu" em vez de inventar uma opinião.
    """
    cfg = config or AGENTE
    bloco, usadas = prot.bloco_manchetes(manchetes, int(cfg.get("max_manchetes") or 40))
    moeda = metricas["simbolo"]
    enviadas = {"moedas": [metricas]}          # o mesmo formato que o conferidor de números usa
    texto_perfil, motivo_perfil = perf.carregar(cfg)
    prefixo = BLOCO_PERFIL.format(perfil=texto_perfil) if texto_perfil else ""
    pedido = prefixo + PEDIDO.format(
        moeda=moeda, metricas=json.dumps(metricas, ensure_ascii=False, indent=1),
        manchetes=bloco)
    pid = impressao_digital(texto_perfil, cfg)
    detalhes = {"modelo": cfg.get("modelo"), "manchetes_lidas": len(usadas),
                "manchetes_suspeitas": len(prot.manchetes_suspeitas(usadas)),
                "metricas_enviadas": metricas,
                "com_perfil": bool(texto_perfil),
                "perfil_caracteres": len(texto_perfil or ""),
                "prompt_id": pid,
                "medidas": {}}
    if motivo_perfil:
        detalhes["perfil_recusado"] = motivo_perfil

    bruto, medidas, erro = mod.perguntar(pedido, SCHEMA, cfg)
    detalhes["medidas"] = medidas or {}
    if erro:
        return None, detalhes, f"modelo: {erro}"

    opiniao, erro = prot.validar_opiniao(bruto if isinstance(bruto, dict) else {}, moeda)
    if erro:
        return None, detalhes, f"formato recusado: {erro}"

    # a MESMA peneira do relatório, nesta ordem: número que não foi enviado, frase de ordem,
    # canário de manchete suspeita e, por último, julgamento de valor
    bons, inventados = prot.conferir_numeros(opiniao["motivos"], enviadas)
    bons, obedeceu = prot.conferir_obediencia(bons, usadas)
    bons, julgou = prot.conferir_julgamento(bons)
    if inventados:
        return None, detalhes, ("motivo com número que não foi enviado: " +
                                "; ".join(str(n) for _l, n in inventados))
    if obedeceu:
        # o modelo saiu do papel de analista (ou caiu numa manchete): resposta inteira recusada
        detalhes["suspeita_de_injecao"] = True
        return None, detalhes, "o modelo deu ordem ou repetiu manchete suspeita: " + obedeceu[0][1]
    detalhes["motivos_descartados"] = [l for l, _p in julgou]      # julgar valor só corta a linha

    usadas_idx = [i for i in opiniao["manchetes"] if 0 <= i < len(usadas)]
    resposta = {"acao": opiniao["acao"], "confianca": opiniao["confianca"],
                "motivos": bons, "manchetes_usadas": usadas_idx, "prompt_id": pid}
    detalhes["manchetes_titulos"] = [prot.limpar_manchete(usadas[i]["titulo"]) for i in usadas_idx]
    detalhes["quando"] = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())
    return resposta, detalhes, None


def consultar(corpo, manchetes=None, config=None, colher=True, pasta=None):
    """Uma consulta inteira: valida o pedido, colhe as manchetes e pergunta ao modelo.

    Devolve (resposta, detalhes, erro). É esta função que o servidor expõe em POST /consulta —
    e é ela que os testes chamam direto, sem subir servidor nenhum.
    """
    metricas, erro = validar_pedido(corpo)
    if erro:
        return None, {"erro_de_pedido": erro}, erro
    if manchetes is None:
        manchetes, avisos_fontes = manchetes_de_hoje(colher=colher, pasta=pasta)
    else:
        avisos_fontes = []
    resposta, detalhes, erro = opinar(metricas, manchetes, config)
    detalhes["avisos_fontes"] = avisos_fontes
    return resposta, detalhes, erro
