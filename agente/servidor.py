#!/usr/bin/env python3
"""
SERVIÇO DE CONSULTA — o cérebro atrás de um POST, escutando só em 127.0.0.1.

    python -m agente consulta                 sobe em 127.0.0.1:8766
    python -m agente consulta --porta 8799

    POST /consulta   {"moeda": "BTC/USDT", "preco": 60049.76,
                      "variacao_7d_pct": -2.3, "variacao_30d_pct": -8.1,
                      "volume_dia": 1234.5}

    200  {"acao": "esperar", "confianca": 0.8, "motivos": [...],
          "manchetes_usadas": [0, 3], "prompt_id": "a1b2c3d4e5f6", "detalhes": {...}}
    400  {"erro": "campo que a IA não pode receber: media200"}
    502  {"erro": "modelo: TimeoutError..."}         (o modelo não respondeu ou respondeu torto)

    GET  /saude      {"ok": true, "modelo": "...", "ollama": "0.40.3",
                      "prompt_id": "a1b2c3d4e5f6", "com_perfil": true}

TRÊS COISAS QUE ESTE SERVIDOR NÃO FAZ, e não é por acaso:

1. não carrega o arquivo de ambiente. Nenhuma variável da Binance e nenhum NTFY_TOPICO passam
   por aqui — ele não importa o `avisos` e não manda notificação nenhuma. O relatório diário, que
   precisa do tópico do ntfy, é outro serviço (ver nix/modulo.nix);
2. não escreve no diretório do bot. A única coisa que ele grava são as manchetes do dia, na pasta
   de dados do agente (`--dados`), que no systemd é o ÚNICO caminho com permissão de escrita;
3. não devolve resposta inventada. Modelo fora do ar, JSON quebrado, número que não foi enviado
   ou frase de ordem viram erro HTTP com motivo. Sem opinião, o bot segue a regra sozinho —
   é o jeito certo de falhar.

O endereço é 127.0.0.1 e está travado no código, igual ao painel. Pra usar de outra máquina
(o bot num computador, o cérebro em outro), o caminho é um túnel SSH ou uma VPN com firewall
liberando SÓ o IP do bot naquela porta — nunca abrir o servidor pra rede.
"""
import json
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from config import AGENTE, CONSULTA
from agente import cerebro
from agente import modelo as mod
from agente import perfil as perf

ENDERECO = "127.0.0.1"          # NUNCA 0.0.0.0: quem precisa de fora usa túnel/VPN com firewall
CORPO_MAX = 64 * 1024           # 64 KB de pedido já é muito pra cinco números


class Consulta(BaseHTTPRequestHandler):
    server_version = "cerebro-tendencia"
    protocol_version = "HTTP/1.1"
    config = None               # preenchido pelo servir()
    pasta_dados = None

    def responder(self, codigo, corpo):
        dados = json.dumps(corpo, ensure_ascii=False, default=str).encode("utf-8")
        try:
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(dados)
        except (BrokenPipeError, ConnectionResetError):
            # o bot desistiu de esperar (timeout) e fechou a conexão: normal numa máquina lenta,
            # e não é motivo pra encher o journal de traceback
            print(f"{self.address_string()} desistiu antes da resposta", flush=True)

    def _caminho(self):
        return self.path.split("?")[0].rstrip("/") or "/"

    def do_GET(self):
        if self._caminho() == "/saude":
            cfg = self.config or AGENTE
            ok, versao = mod.disponivel(cfg)
            texto_perfil, motivo_perfil = perf.carregar(cfg, log=lambda *a, **k: None)
            corpo = {"ok": bool(ok), "modelo": cfg.get("modelo"), "ollama": versao,
                     "prompt_id": cerebro.impressao_digital(texto_perfil, cfg),
                     "com_perfil": bool(texto_perfil)}
            if motivo_perfil:
                corpo["perfil_recusado"] = motivo_perfil
            return self.responder(200 if ok else 503, corpo)
        self.responder(404, {"erro": "não existe por aqui; o endpoint é POST /consulta"})

    def do_POST(self):
        if self._caminho() != "/consulta":
            return self.responder(404, {"erro": "não existe por aqui; o endpoint é POST /consulta"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return self.responder(400, {"erro": "Content-Length inválido"})
        if n <= 0 or n > CORPO_MAX:
            return self.responder(400, {"erro": f"corpo vazio ou maior que {CORPO_MAX} bytes"})
        try:
            corpo = json.loads(self.rfile.read(n).decode("utf-8"))
        except Exception as exc:
            return self.responder(400, {"erro": f"corpo não é JSON válido ({type(exc).__name__})"})

        comeco = time.time()
        try:
            resposta, detalhes, erro = cerebro.consultar(
                corpo, config=self.config, pasta=self.pasta_dados,
                # os testes desligam a coleta pra não sair da máquina nem tocar na pasta
                # de dados de verdade; em produção isto não é definido e vale o padrão
                colher=bool((self.config or AGENTE).get("colher_noticias", True)))
        except Exception as exc:                        # nada derruba o serviço
            return self.responder(500, {"erro": f"{type(exc).__name__}: {exc}"})
        detalhes["segundos"] = round(time.time() - comeco, 1)
        if erro:
            # 400 = o pedido veio errado; 502 = o modelo é que não cumpriu a sua parte
            codigo = 400 if detalhes.get("erro_de_pedido") else 502
            return self.responder(codigo, {"erro": erro, "detalhes": detalhes})
        self.responder(200, dict(resposta, detalhes=detalhes))

    def log_message(self, formato, *args):       # uma linha curta por pedido, sem poluir
        print(f"{self.address_string()} {formato % args}", flush=True)


def servir(porta=None, config=None, pasta_dados=None, servir_para_sempre=True, quieto=False):
    """Sobe o servidor. Devolve o objeto do servidor (os testes sobem e desligam na mão).

    `porta=0` deixa o sistema escolher uma porta livre — é como os testes sobem o serviço sem
    esbarrar nas portas de produção.
    """
    cfg = config or AGENTE
    porta = int(porta if porta is not None else CONSULTA["porta"])
    corpo = {"config": cfg, "pasta_dados": pasta_dados}
    if quieto:
        corpo["log_message"] = lambda *a, **k: None
    alca = type("ConsultaConfigurada", (Consulta,), corpo)
    servidor = ThreadingHTTPServer((ENDERECO, porta), alca)
    servidor.daemon_threads = True
    if not quieto:
        print(f"serviço de consulta do agente (modelo {cfg.get('modelo')})", flush=True)
        print(f"  http://{ENDERECO}:{servidor.server_address[1]}/consulta   "
              f"(só esta máquina enxerga; Ctrl+C pra sair)", flush=True)
    if not servir_para_sempre:
        return servidor
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nsaindo")
    finally:
        servidor.server_close()
    return servidor


def main(porta=None, pasta_dados=None):
    try:
        servir(porta, pasta_dados=pasta_dados)
    except OSError as exc:
        sys.exit(f"não consegui subir na porta {porta or CONSULTA['porta']}: {exc}")
    return 0
