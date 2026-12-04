"""Todos os ajustes do bot ficam aqui."""
import os

C = {
    "exchange": "binance",
    "moeda_base": "USDT",
    "taxa": 0.001,                 # 0,1% por compra/venda
    "funding_lotado": 0.0005,      # 0,05% a cada 8h = muita gente alavancada apostando na alta
    # notícias embutidas (plano B quando o HEIMDALL não mandar nada): "lexico", "ollama" ou "claude"
    "ia_noticias": os.getenv("IA_NOTICIAS", "lexico"),
    "ollama_url": os.getenv("OLLAMA_URL", "http://localhost:11434"),
    "ollama_modelo": os.getenv("OLLAMA_MODELO", "qwen2.5:3b"),
    "claude_modelo": os.getenv("CLAUDE_MODELO", "claude-haiku-5-5"),
    "coingecko_key": os.getenv("COINGECKO_API_KEY", ""),
    # pasta onde o HEIMDALL entrega as análises (.txt) por SSH
    "inbox": os.getenv("BOT_INBOX", "inbox"),
    "inbox_validade_h": 2,         # sem arquivo novo há 2h = HEIMDALL fora do ar, usa o plano B
}

TRAVAS = {
    "capital": {"papel": 1000.0, "demo": 1000.0, "real": 50.0},  # USDT que o bot pode usar
    "perda_dia_max": 0.05,     # day+swing perderam 5% do capital no dia -> vende day/swing e para até amanhã
    "max_ops_dia": 30,         # no máximo 30 posições novas por dia
    "perdas_seguidas": 3,      # 3 perdas seguidas...
    "pausa_min": 120,          # ...pausa de 2 horas
    "stop_na_exchange": True,  # deixa um stop de emergência na Binance caso o bot/internet caia
    "ordem_min": 6.0,          # menor compra que o bot faz (a Binance exige ~5 USDT)
    "arquivo_parar": "PARAR",
}

# REGRA DOS 200 DIAS (tendencia_viva.py, as estratégias H2/H3 do longo_prazo.py ao vivo).
# Cada moeda tem um "bolso" de USDT só dela. Se o fechamento diário de ONTEM está acima da média
# de "media" dias, o bolso fica 100% comprado na moeda; se está abaixo, fica 100% em USDT.
#  moedas .................. quanto do capital vai pra cada bolso (as fatias somam 1)
#  media ................... quantos dias da média simples
#  capital ................. USDT que a estratégia pode usar em cada modo
#  aporte_semanal_papel .... no modo papel, aporta isso toda segunda-feira, dividido pelas fatias
#                            (é a H3 do longo_prazo.py); 0 = H2 pura, só o capital inicial
TENDENCIA = {
    "moedas": {"BTC/USDT": 0.5, "ETH/USDT": 0.5},
    "media": 200,
    "capital": {"papel": 1000, "demo": 1000, "real": 50},
    "aporte_semanal_papel": 20,
}

# AVISOS NO CELULAR (avisos.py, pelo ntfy). Ficam DESLIGADOS enquanto NTFY_TOPICO estiver vazio.
#  topico .... nome do tópico no ntfy. É o único segredo: quem souber o nome lê os seus avisos,
#              então use algo comprido e inventado (ex.: "bot200d-k3f9x2"). Vai no .env.
#  url ....... servidor do ntfy; o padrão é o público. Dá pra apontar pra um servidor seu.
#  timeout_s . quanto esperar pelo servidor. Passou disso, o aviso é descartado e o bot segue.
AVISOS = {
    "topico": os.getenv("NTFY_TOPICO", ""),
    "url": os.getenv("NTFY_URL", "https://ntfy.sh"),
    "timeout_s": 10,
}

# AGENTE DE IA (pasta agente/) — um ANALISTA, nunca um operador.
# Ele lê as métricas e as manchetes, escreve o relatório diário e dá uma opinião em "modo sombra"
# que fica gravada e NUNCA é executada. Fala com um modelo local pelo Ollama, por HTTP.
#  modelo ......... qual modelo o Ollama deve usar (veja pesquisa/agente/RESULTADO_MODELOS.md)
#  url ............ onde o Ollama escuta; sempre 127.0.0.1, nunca aberto pra rede
#  timeout_s ...... quanto esperar o modelo pensar. No i5 do HEIMDALL uma rodada demora minutos
#  num_thread ..... núcleos entregues ao modelo (o HEIMDALL tem 4)
#  num_ctx ........ tamanho da janela: as métricas + umas 40 manchetes cabem em 8k
#  max_manchetes .. teto de manchetes por rodada (corta o prompt e o tempo)
#  pasta_dados .... manchetes do dia, lista de vistas e o consultas.jsonl (fora do git)
#  arquivo_perfil . caminho do PERFIL DO INVESTIDOR: um texto seu com objetivo, prazo, tolerância
#                   a risco e princípios. É pessoal e fica FORA do repositório. Vazio = sem
#                   perfil, e aí o prompt é exatamente o mesmo de antes de ele existir. Só o
#                   serviço de consulta lê este arquivo; o bot nunca o abre
AGENTE = {
    "modelo": os.getenv("AGENTE_MODELO", "qwen3.5:4b"),
    "url": os.getenv("OLLAMA_URL", "http://127.0.0.1:11434"),
    "timeout_s": int(os.getenv("AGENTE_TIMEOUT_S", "900")),
    "num_thread": int(os.getenv("AGENTE_THREADS", "4")),
    "num_ctx": 8192,
    "keep_alive": "5m",
    "max_manchetes": 40,
    "pasta_dados": os.getenv("AGENTE_DADOS", "agente/dados"),
    "arquivo_perfil": os.getenv("AGENTE_PERFIL", ""),
}

# CÉREBRO E BRAÇOS (consulta_ia.py) — o que o BOT faz com a opinião da IA.
# Antes de decidir, o bot calcula a decisão da regra sozinho e então pergunta ao serviço de
# consulta o que a IA acha. A IA nunca recebe a decisão da regra (a lista do que vai na pergunta
# está no fatos.py). Sem resposta, com timeout ou com resposta inválida, o bot segue a regra.
#  nivel_ia ............. "desligado" (nem pergunta), "sombra" (pergunta, grava e ignora) ou
#                         "freio" (escrito e testado, mas DESLIGADO: o módulo NixOS não aceita).
#                         O serviço do bot recebe isto do NixOS; o padrão aqui é o mais seguro
#  consulta_url ......... onde o cérebro escuta. Noutra máquina, aponte pra ela (e libere no
#                         firewall DELA só o IP do bot, naquela porta)
#  consulta_timeout ..... segundos de espera por moeda. No HEIMDALL (i5-3470S, sem GPU) uma
#                         resposta leva de 4 a 9 minutos: o padrão é folgado de propósito
#  freio_confianca_min .. o freio só segura uma compra quando a IA disser "esperar" com
#                         confiança ACIMA disto
#  pasta_dados .......... onde fica o consultas.jsonl (o histórico da conversa, fora do git)
IA = {
    "nivel_ia": os.getenv("NIVEL_IA", "desligado"),
    "consulta_url": os.getenv("CONSULTA_URL", "http://127.0.0.1:8766/consulta"),
    "consulta_timeout": int(os.getenv("CONSULTA_TIMEOUT_S", "600")),
    "freio_confianca_min": float(os.getenv("FREIO_CONFIANCA_MIN", "0.8")),
    "pasta_dados": os.getenv("AGENTE_DADOS", "agente/dados"),
}

# SERVIÇO DE CONSULTA (agente/servidor.py) — o "cérebro" que o bot pergunta antes de decidir.
# Ele escuta SÓ em 127.0.0.1 (isso está travado no código, não é opção) e responde a um único
# endpoint, POST /consulta. Não carrega o arquivo de ambiente, não vê chave nenhuma e não manda
# notificação: a única coisa que ele devolve é um JSON com acao, confianca, motivos e
# manchetes_usadas.
#  porta ..... onde o serviço escuta (a 8765 é do painel e a 11434 é do Ollama)
CONSULTA = {
    "porta": int(os.getenv("CONSULTA_PORTA", "8766")),
}
