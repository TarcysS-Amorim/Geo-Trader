#!/usr/bin/env python3
"""
(4) AVISOS — erro no envio não altera o estado nem a decisão.

Sobe um servidor de ntfy **falso** em 127.0.0.1 (http.server da biblioteca padrão), aponta o
avisos.py pra ele e confere que compra, venda e erro chegam. Depois desliga o servidor e roda a
mesma rodada de novo: as ordens, a carteira e o arquivo de estado têm que sair idênticos.

Nenhum teste daqui sai da máquina: porta sorteada em 127.0.0.1, sem rede.
"""
import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pandas as pd

import avisos
from testes.comum import (TENDENCIA, Caixa, MercadoFalso, MercadoQuebrado, dia_de_cada_decisao,
                          quieto, sem_aporte, sintetico, tv)


class ServidorFalso:
    """ntfy de mentira: guarda tudo que recebe e responde 200."""

    def __init__(self):
        caixa = self.recebidos = []

        class Alca(BaseHTTPRequestHandler):
            def do_POST(self):
                n = int(self.headers.get("Content-Length") or 0)
                caixa.append(json.loads(self.rfile.read(n).decode("utf-8")))
                self.send_response(200)
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"ok")

            def log_message(self, *a):
                pass

        self.srv = ThreadingHTTPServer(("127.0.0.1", 0), Alca)
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}"

    def __enter__(self):
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        return self

    def desligar(self):
        self.srv.shutdown()
        self.srv.server_close()

    def __exit__(self, *a):
        try:
            self.desligar()
        except Exception:
            pass


def aviso_para(url, topico="bot200d-teste", modo="papel", log=None):
    return avisos.Avisos(modo, log=log, config={"topico": topico, "url": url, "timeout_s": 5})


class TesteAvisos(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.dias, cls.dados = sintetico()
        cls.dia_compra, cls.dia_venda = dia_de_cada_decisao(cls.dados, cls.dias)

    # ------------------------------------------------------------- chegam?
    def test_compra_venda_e_erro_chegam(self):
        with ServidorFalso() as srv:
            av = aviso_para(srv.url)
            with Caixa(), sem_aporte():
                d1 = self.dia_compra + pd.Timedelta(days=1)
                quieto(tv.rodar, "papel", mercado=MercadoFalso(self.dados, d1), hoje=d1, aviso=av)
                d2 = self.dia_venda + pd.Timedelta(days=1)
                quieto(tv.rodar, "papel", mercado=MercadoFalso(self.dados, d2), hoje=d2, aviso=av)
                quieto(tv.rodar, "papel", mercado=MercadoQuebrado(self.dados, d2), hoje=d2, aviso=av)
            titulos = [m["title"] for m in srv.recebidos]
        self.assertTrue(any(t.startswith("compra ") for t in titulos), f"sem aviso de compra: {titulos}")
        self.assertTrue(any(t.startswith("venda ") for t in titulos), f"sem aviso de venda: {titulos}")
        self.assertTrue(any(t.startswith("erro na rodada") for t in titulos), f"sem aviso de erro: {titulos}")
        ordem = next(m for m in srv.recebidos if m["title"].startswith("compra "))
        for campo in ("moeda:", "ação:", "preço:", "valor:", "modo:"):
            self.assertIn(campo, ordem["message"], f"falta {campo} na mensagem")

    def test_mensagem_nao_leva_caminho_nem_chave(self):
        with ServidorFalso() as srv:
            av = aviso_para(srv.url)
            with Caixa(), sem_aporte():
                d = self.dia_compra + pd.Timedelta(days=1)
                quieto(tv.rodar, "papel", mercado=MercadoQuebrado(self.dados, d), hoje=d, aviso=av)
            tudo = json.dumps(srv.recebidos, ensure_ascii=False)
        self.assertTrue(srv.recebidos, "o erro não gerou aviso nenhum")
        self.assertNotIn("/home/", tudo, "vazou caminho do sistema no aviso")
        self.assertNotIn(".env", tudo, "vazou o .env no aviso")
        self.assertNotIn("ABCDEF0123456789ABCDEF0123456789ABCD", tudo, "vazou algo com cara de chave")

    # ------------------------------------------------- falha de envio não muda nada
    def _rodada(self, aviso, hoje):
        """Uma rodada isolada; devolve (ordens, carteira, estado no disco)."""
        with Caixa(), sem_aporte():
            mer = MercadoFalso(self.dados, hoje)
            n, estado = quieto(tv.rodar, "papel", mercado=mer, hoje=hoje, aviso=aviso)[0]
            with open(tv.caminho_estado("papel"), encoding="utf-8") as f:
                disco = json.load(f)
        disco.pop("atualizado", None)
        disco.pop("criado", None)
        carteira = {s: round(estado["bolsos"][s]["unidades"], 10) for s in TENDENCIA["moedas"]}
        return [(l, s, str(d), round(v, 8)) for l, s, d, v in mer.ordens], carteira, disco, n

    def test_falha_no_envio_nao_muda_estado_nem_decisao(self):
        hoje = self.dia_compra + pd.Timedelta(days=1)
        srv = ServidorFalso()
        with srv:
            bom = aviso_para(srv.url)
            ordens_ok, carteira_ok, disco_ok, n_ok = self._rodada(bom, hoje)
        # mesmo servidor, agora DESLIGADO: todo envio vai falhar
        ruim = aviso_para(srv.url)
        ordens_ruim, carteira_ruim, disco_ruim, n_ruim = self._rodada(ruim, hoje)

        self.assertEqual(bom.falhas, 0, "o servidor ligado devia ter aceitado os avisos")
        self.assertGreater(bom.enviados, 0, "nada foi enviado com o servidor ligado")
        self.assertGreater(ruim.falhas, 0, "o envio devia ter falhado com o servidor desligado")
        self.assertEqual(ruim.enviados, 0, "enviou aviso com o servidor desligado")
        self.assertEqual(n_ruim, n_ok, "o número de ordens mudou quando o aviso falhou")
        self.assertEqual(ordens_ruim, ordens_ok, "as ordens mudaram quando o aviso falhou")
        self.assertEqual(carteira_ruim, carteira_ok, "a carteira mudou quando o aviso falhou")
        self.assertEqual(disco_ruim, disco_ok, "o arquivo de estado mudou quando o aviso falhou")

    def test_sem_topico_fica_desligado_e_nao_envia(self):
        linhas = []
        with ServidorFalso() as srv:
            av = aviso_para(srv.url, topico="", log=lambda **c: linhas.append(c))
            self.assertFalse(av.anunciar_estado())
            av.compra("BTC/USDT", 1.0, 2.0)
            av.erro("qualquer coisa")
            self.assertEqual(srv.recebidos, [], "mandou aviso sem NTFY_TOPICO")
        self.assertEqual(av.enviados, 0)
        self.assertEqual(linhas, [{"avisos": "desligados", "motivo": "sem NTFY_TOPICO no ambiente"}])

    def test_servidor_que_responde_erro_nao_derruba_nada(self):
        """Resposta 500 do ntfy: conta como falha, registra no log e o bot segue."""
        class Quebra(BaseHTTPRequestHandler):
            def do_POST(self):
                self.send_response(500)
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *a):
                pass

        srv = ThreadingHTTPServer(("127.0.0.1", 0), Quebra)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            linhas = []
            av = aviso_para(f"http://127.0.0.1:{srv.server_address[1]}", log=lambda **c: linhas.append(c))
            self.assertFalse(av.compra("BTC/USDT", 1.0, 2.0))
            self.assertEqual(av.falhas, 1)
            self.assertTrue(any("500" in str(l.get("motivo", "")) for l in linhas), linhas)
        finally:
            srv.shutdown()
            srv.server_close()

    # ------------------------------------------------------------- faxina do texto
    def test_limpar_tira_caminho_chave_e_assinatura(self):
        sujo = ("falhou em /home/fulano/cripto_bot/.env com apiKey=ABC123 e "
                "https://api.binance.com/api/v3/order?signature=deadbeefdeadbeefdeadbeefdeadbeef")
        limpo = avisos.limpar(sujo)
        self.assertNotIn("/home/fulano", limpo)
        self.assertNotIn("ABC123", limpo)
        self.assertNotIn("deadbeefdeadbeefdeadbeefdeadbeef", limpo)
        self.assertIn("<caminho>", limpo)
        self.assertLessEqual(len(limpo), avisos.LIMITE + 1)


if __name__ == "__main__":
    unittest.main()
