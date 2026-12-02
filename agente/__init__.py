"""
AGENTE DE IA do Geo-Trader — um ANALISTA, nunca um operador.

O que ele faz: lê as métricas que o Python calculou, lê as manchetes do dia, pede ao modelo local
(Ollama) um relatório curto em português e uma opinião "sombra" por moeda. O relatório vai pro
celular; a opinião fica guardada em agente/dados/sombra.jsonl pra ser comparada, meses depois,
com o que a regra dos 200 dias fez.

O que ele NÃO pode fazer, por construção:

  - mandar ordem: nenhum módulo daqui importa `Mercado`, `executar_compra`, `executar_venda`,
    `credenciais`, `ler_pem` nem qualquer rota privada do ccxt. A leitura de mercado é a
    `agente.leitura`, que só tem velas e preço, sem chave nenhuma;
  - escrever no estado do bot: o `estado_tendencia_<modo>.json` é aberto só pra leitura;
  - acreditar em notícia: manchete é texto de terceiro e pode trazer prompt injection. Ela entra
    no prompt marcada como DADO, e TODA saída do modelo é validada (schema + conferência dos
    números) antes de virar relatório ou opinião.

    python -m agente relatorio      métricas + manchetes -> texto curto -> ntfy
    python -m agente sombra         opinião do dia por moeda -> dados/sombra.jsonl
    python -m agente avaliar        compara as opiniões antigas com o que o preço fez
    python -m agente metricas       só as métricas, em JSON (sem IA)
    python -m agente noticias       só as manchetes de hoje (sem IA)
"""
