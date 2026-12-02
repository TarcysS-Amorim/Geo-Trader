#!/usr/bin/env python3
"""
AVISOS NO CELULAR, pelo ntfy (https://ntfy.sh) — só com a biblioteca padrão (urllib).

O bot manda uma notificação quando COMPRA, quando VENDE e quando dá ERRO na rodada (inclusive
quando ele morre com uma exceção não tratada). Instale o app ntfy no celular, assine o tópico e
pronto; não precisa de conta nem de chave.

LIGAR: basta ter NTFY_TOPICO no ambiente (no .env, que o serviço systemd já carrega).

    NTFY_TOPICO=bot200d-algo-comprido-e-inventado
    NTFY_URL=https://ntfy.sh          # opcional; o padrão já é esse

Sem NTFY_TOPICO os avisos ficam desligados e o bot só registra isso no log — nada quebra.

TRÊS REGRAS QUE ESTE ARQUIVO NÃO PODE QUEBRAR:

1. aviso nenhum pode derrubar o bot nem mudar uma decisão: TODO envio está dentro de um
   try/except que no pior caso devolve False;
2. nada de segredo ou de caminho do sistema sai daqui: a mensagem é montada campo a campo
   (moeda, ação, preço, valor, modo) e o texto de erro passa pelo `limpar()` antes de sair;
3. o envio espera no máximo AVISOS["timeout_s"] segundos (10) e desiste.

O tópico do ntfy é público pra quem souber o nome: por isso a mensagem fala de preço e valor,
mas nunca de chave de API, de saldo total da conta ou de caminho de arquivo.
"""
import json
import os
import re
import urllib.error
import urllib.request

from config import AVISOS, C

# --- faxina do texto que vem de exceção (pode trazer caminho, URL com assinatura, chave...) ---
_CAMINHO = re.compile(r"(?:/[A-Za-z0-9_.+-]+){2,}/?")          # /home/..., /nix/store/..., ...
_SEGREDO = re.compile(r"(?i)(api[-_]?key|secret|signature|token|password|senha|pem)"
                      r"\s*[=:]\s*[^\s,;&)\"']+")
_LONGO = re.compile(r"\b[A-Za-z0-9]{32,}\b")                   # cara de chave/assinatura
_QUERY = re.compile(r"(https?://[^\s?]+)\?[^\s]*")             # tira a query string da URL
LIMITE = 300                                                   # caracteres por mensagem de erro
LIMITE_RELATORIO = 1200                                        # caracteres do relatório do agente


def limpar(texto, limite=LIMITE):
    """Tira do texto o que não pode ir pro celular: caminhos do sistema, chaves e assinaturas."""
    t = str(texto).replace("\r", " ")
    t = _QUERY.sub(r"\1?<omitido>", t)
    t = _SEGREDO.sub(lambda m: m.group(1) + "=<omitido>", t)
    t = _LONGO.sub("<omitido>", t)
    t = _CAMINHO.sub("<caminho>", t)
    t = " ".join(t.split())
    return t[:limite] + ("…" if len(t) > limite else "")


def limpar_linhas(texto, por_linha=400, total=LIMITE_RELATORIO):
    """A mesma faxina, mas preservando as quebras de linha (o relatório do agente tem várias)."""
    linhas = [limpar(l, por_linha) for l in str(texto).splitlines()]
    t = "\n".join(l for l in linhas if l)
    return t[:total] + ("…" if len(t) > total else "")


def _numero(v, casas=2):
    return "—" if v is None else f"{float(v):,.{casas}f}".replace(",", " ")


class Avisos:
    """Um por execução do bot. `log` é a função que registra no log do bot (opcional)."""

    def __init__(self, modo, log=None, config=None):
        cfg = AVISOS if config is None else config
        self.modo = modo
        self.url = (cfg.get("url") or "https://ntfy.sh").rstrip("/")
        self.topico = (cfg.get("topico") or "").strip()
        self.timeout = float(cfg.get("timeout_s") or 10)
        self._log = log or (lambda **campos: None)
        self.enviados = 0
        self.falhas = 0

    # ---------------------------------------------------------------- básico
    @property
    def ligado(self):
        return bool(self.topico)

    def anunciar_estado(self):
        """Uma linha no log dizendo se os avisos estão ligados. Chamada uma vez por rodada."""
        if self.ligado:
            self._log(avisos="ligados", motivo="NTFY_TOPICO definido")
        else:
            self._log(avisos="desligados", motivo="sem NTFY_TOPICO no ambiente")
        return self.ligado

    def _mandar(self, titulo, texto, prioridade=3, etiquetas=()):
        """Faz o POST no ntfy. NUNCA levanta exceção: devolve True/False."""
        if not self.ligado:
            return False
        corpo = {"topic": self.topico, "title": titulo, "message": texto,
                 "priority": int(prioridade), "tags": list(etiquetas)}
        pedido = urllib.request.Request(
            self.url, data=json.dumps(corpo).encode("utf-8"), method="POST",
            headers={"Content-Type": "application/json", "User-Agent": "cripto-bot-200d"})
        try:
            with urllib.request.urlopen(pedido, timeout=self.timeout) as r:
                codigo = int(r.status)
        except Exception as exc:                       # rede fora, servidor fora, DNS, timeout...
            self.falhas += 1
            self._log(aviso="falhou", motivo=limpar(f"{type(exc).__name__}: {exc}"))
            return False
        if 200 <= codigo < 300:
            self.enviados += 1
            return True
        self.falhas += 1
        self._log(aviso="falhou", motivo=f"resposta {codigo} do servidor de avisos")
        return False

    # ---------------------------------------------------------------- eventos do bot
    def _ordem(self, acao, moeda, preco, valor, etiqueta):
        base = C["moeda_base"]
        texto = (f"moeda: {moeda}\n"
                 f"ação: {acao}\n"
                 f"preço: {_numero(preco)} {base}\n"
                 f"valor: {_numero(valor)} {base}\n"
                 f"modo: {self.modo}")
        return self._mandar(f"{acao} {moeda} ({self.modo})", texto, 3, [etiqueta])

    def compra(self, moeda, preco, valor):
        return self._ordem("compra", moeda, preco, valor, "chart_with_upwards_trend")

    def venda(self, moeda, preco, valor):
        return self._ordem("venda", moeda, preco, valor, "chart_with_downwards_trend")

    def erro(self, texto, moeda=None):
        corpo = (f"moeda: {moeda}\n" if moeda else "") + f"erro: {limpar(texto)}\nmodo: {self.modo}"
        return self._mandar(f"erro na rodada ({self.modo})", corpo, 4, ["rotating_light"])

    def relatorio(self, texto, titulo=None):
        """O relatório diário do agente de IA. O texto chega aqui já validado pelo agente
        (formato conferido e números conferidos); aqui ele só passa pela mesma faxina de sempre,
        pra garantir que nenhum caminho ou chave escape pro celular."""
        return self._mandar(titulo or f"relatório do dia ({self.modo})",
                            limpar_linhas(texto), 3, ["bar_chart"])

    def teste(self):
        """O --teste-aviso: manda uma notificação e não mexe em mais nada."""
        return self._mandar(f"teste de aviso ({self.modo})",
                            "Se esta mensagem chegou no seu celular, os avisos do bot da regra "
                            f"dos 200 dias estão funcionando.\nmodo: {self.modo}",
                            3, ["white_check_mark"])


def de_ambiente(modo, log=None):
    """Avisos montados com o que está no ambiente agora (útil pra testes e pro --teste-aviso)."""
    return Avisos(modo, log=log, config={"topico": os.getenv("NTFY_TOPICO", AVISOS["topico"]),
                                         "url": os.getenv("NTFY_URL", AVISOS["url"]),
                                         "timeout_s": AVISOS["timeout_s"]})
