"""
AGENTE DE IA do Geo-Trader — um ANALISTA, nunca um operador.

O que ele faz, em duas pontas:

  RELATÓRIO (uma vez por dia, pelo timer): lê as métricas que o Python calculou, lê as manchetes
  do dia e pede ao modelo local (Ollama) um texto curto em português, que vai pro celular;

  CONSULTA (quando o BOT pergunta): um servidor em 127.0.0.1 que recebe as métricas de uma moeda,
  junta as manchetes do dia, pergunta ao modelo e devolve "comprar", "vender" ou "esperar" com
  confiança e motivos. Quem começa a conversa é sempre o bot — daqui não sai pergunta nenhuma,
  e muito menos ordem. A conversa fica gravada em agente/dados/consultas.jsonl pra ser comparada,
  meses depois, com o que a regra dos 200 dias fez.

O que ele NÃO pode fazer, por construção:

  - mandar ordem: nenhum módulo daqui importa `Mercado`, `executar_compra`, `executar_venda`,
    `credenciais`, `ler_pem` nem qualquer rota privada do ccxt. A leitura de mercado é a
    `agente.leitura`, que só tem velas e preço, sem chave nenhuma;
  - escrever no estado do bot: o `estado_tendencia_<modo>.json` é aberto só pra leitura, e o
    serviço de consulta nem isso faz (ele só recebe números por HTTP);
  - saber o que a regra decidiu: a consulta só aceita os campos do `fatos.py` (preço, variação de
    7 e 30 dias, volume). Campo de fora recusa o pedido;
  - acreditar em notícia: manchete é texto de terceiro e pode trazer prompt injection. Ela entra
    no prompt marcada como DADO, e TODA saída do modelo é validada (schema + conferência dos
    números) antes de virar relatório ou opinião.

    python -m agente relatorio      métricas + manchetes -> texto curto -> ntfy
    python -m agente consulta       sobe o serviço do cérebro (POST /consulta) em 127.0.0.1
    python -m agente avaliar        o placar das consultas antigas contra o que o preço fez
    python -m agente metricas       só as métricas, em JSON (sem IA)
    python -m agente noticias       só as manchetes de hoje (sem IA)
"""
