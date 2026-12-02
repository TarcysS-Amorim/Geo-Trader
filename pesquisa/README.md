# pesquisa/ — o que foi testado e reprovado

Tudo nesta pasta está **aposentado**: nenhum arquivo daqui roda em produção. Ficou guardado porque
é o caminho que levou à única regra que passou — a média de 200 dias, que vive na raiz do projeto
(`sinal_tendencia.py` + `tendencia_viva.py`).

Os números abaixo foram **copiados** dos relatórios gerados pelos próprios backtests
(`resultados/RESULTADOS.md`, `resultados2/RESULTADOS2.md`, `resultados3/RESULTADOS3.md`,
`resultados4/RESULTADOS4.md`). Onde o relatório não traz o número, está escrito **a preencher** —
nada aqui foi estimado de cabeça.

## As cinco estratégias reprovadas

| estratégia | período testado | resultado | motivo da reprovação |
|---|---|---|---|
| **day** (`MODOS["day"]`, velas de 5m) | 30 dias (2026Q4) e 90 dias (2026Q3–Q4), em `resultados/` | 30 d: **-4,6%** em 21 operações, 42,9% de acerto, pior queda -5,8%<br>90 d: **-8,4%** em 114 operações, 47,4% de acerto, pior queda -16,0% | Negativa nos dois períodos. Muitas operações, taxa de acerto abaixo de 50% e perdas concentradas nos degraus mais fundos da escada (90 d: 3º degrau = 22 operações, 4,5% de acerto, -101,18 de pnl). Comprar queda em velas de 5 minutos só multiplicou o custo. |
| **swing** (`MODOS["swing"]`, velas de 1h) | 180 / 365 / 730 dias em `resultados/`; DEV 2025 e VAL 2026 em `resultados2/` | 180 d: **+2,6%**, 365 d: **+0,0%**, 730 d: **-17,8%** (320 operações, 41,9% de acerto, pior queda -28,8%)<br>DEV 2025: **-21,5%** (fator 0,55) · VAL 2026: **+1,4%** (fator 1,03) | Só fica de pé no período curto. Em 730 dias perde 17,8% e afunda 28,8%. O resultado muda de sinal conforme o período (DEV -21,5% vs VAL +1,4%), ou seja, não é regra: é sorte de janela. As variantes (2 degraus, tudo de uma vez) pioraram: -18,3% e -19,4%. |
| **suporte** (perfil conservador) | 180 / 365 / 730 dias em `resultados/`; DEV 2025 e VAL 2026 em `resultados2/` | 180 d: **-3,7%**, 365 d: **-11,9%**, 730 d: **-14,5%** (220 operações, 30,0% de acerto)<br>DEV 2025: **-6,5%** · VAL 2026: **-8,6%** | Negativa em **todos** os períodos testados. Taxa de acerto de ~30% com média por operação negativa (-0,89%): o suporte quebra mais do que segura. Nenhuma das variantes (confirmação 2%, 8%, entrada cheia, filtro de maré) virou o sinal. |
| **rompimento** (comprar força) | DEV 2025 e VAL 2026 em `resultados2/`; P2022, P2023, P2024, DEV, VAL em `resultados3/` | `resultados2`, romp55: DEV **+30,3%** (fator 1,94) · VAL **+1,7%** (fator 1,05)<br>`resultados3`, base: P2022 **-0,4%** · P2023 **-2,0%** · P2024 **-8,2%** · DEV **+36,1%** · VAL **+3,1%**<br>com 11 majors: P2023 **-25,5%** · P2024 **+1,2%** · DEV **+3,1%** · VAL **-2,9%** | Foi a que mais prometeu e a que menos se sustentou. O ganho de DEV (+36,1%) **não** se repetiu em nenhum outro ano, e sumiu assim que o universo deixou de ser "as 20 maiores de hoje" (majors: -25,5% em 2023). Com 1 operação em 2022 e dependente da lista de moedas atual, o resultado é viés de sobrevivência, não estratégia. |
| **hold** (`MODOS["hold"]` do `trader.py`) | 1500 dias em `resultados/` | **+83,0%** em 5 operações, 60% de acerto, pior queda **-32,3%** — contra **+209,2%** de só comprar BTC e segurar no mesmo período | Único modo lucrativo, mas **perdeu feio pra não fazer nada**: +83% contra +209,2% do comprar-e-segurar. Toda a complexidade (comitê, notícias, escada, fundo) serviu pra render menos que a referência mais burra possível. |

## O simulador de longo prazo (`longo_prazo.py`, `resultados4/`)

Depois dos cinco modos acima, as regras foram refeitas do zero em velas **diárias**, com sinal no
fechamento do dia D e ordem na abertura de D+1, taxa de 0,1% nas duas pontas. Sete estratégias,
seis períodos (2022 a 2026-11-28), BTC + ETH:

| estratégia | TOTAL 2022→2026 (retorno sobre o aportado / pior queda) | veredito |
|---|---|---|
| R1 `comprar_segurar` (referência) | -13,4% / -68,9% | referência |
| R2 `aporte_semanal` (referência) | +7,3% / -53,5% | referência |
| H1 `aporte_medo` | +10,2% / -51,3% | reprovada: quase igual à R2, com queda de -51,3% |
| **H2 `tendencia200`** | **+136,5% / -30,3%** | **aprovada** — é o `tendencia_viva.py` |
| **H3 `aporte_tendencia`** | **+48,5% / -27,3%** | **aprovada** — é o aporte semanal do modo papel |
| S1 `tartaruga` | -18,7% / -54,3% | reprovada: negativa e com queda pior que a referência |
| S2 `tartaruga_atr` | +38,1% / -39,4% | reprovada: rende menos que a H2 caindo mais |

A H2 foi a única que ganhou das duas referências **em retorno e em pior queda ao mesmo tempo**. Ano
a ano ela fez -8,1% / +72,0% / +65,1% / -9,9% / -1,4%: nos anos de queda perdeu pouco (2022: -8,1%
contra -65,9% do comprar-e-segurar) e nos de alta acompanhou boa parte da subida.

## O que tem nesta pasta

| arquivo | pra quê servia |
|---|---|
| `trader.py` | o bot ao vivo dos cinco modos (day, swing, suporte, rompimento, hold) |
| `backtest.py` | testa um modo no passado com as mesmas regras do `trader.py` |
| `motor.py` | regras de dinheiro: comitê, escada, fundo, saídas, extrato e treino |
| `tecnica.py` | indicadores: tendência, queda, virada, detector de fundo, maré longa |
| `contexto.py` | camadas de contexto (macro, medo/ganância, notícias) + leitor da `inbox/` |
| `config_modos.py` | os ajustes **só** das estratégias reprovadas (saiu do `config.py` da raiz) |
| `teste_sem_futuro.py` | confere, sem rede, que os indicadores do `tecnica.py` não olham o futuro |
| `longo_prazo.py` | o simulador diário das 7 estratégias — ainda usado pelo teste de equivalência |
| `heimdall/noticias.py` | rodava na outra máquina: lia os jornais e mandava a análise pro bot |
| `cripto-bot.nix` | serviço systemd do `trader.py` (substituído pelo módulo `nix/modulo.nix`) |
| `resultados/` … `resultados4/` | as quatro baterias de backtest, com a saída crua de cada teste |

Nada disso é importado pela raiz do projeto. A única ponte que sobrou é o
`longo_prazo.py`, que os testes em `testes/` usam pra conferir que o bot ao vivo decide
exatamente a mesma coisa que o backtest (teste de equivalência).

## Rodar algo daqui (se quiser mexer)

```fish
cd ~/cripto_bot
nix-shell --run "bash -c 'cd pesquisa && python backtest.py swing 180'"
nix-shell --run "bash -c 'cd pesquisa && python teste_sem_futuro.py'"
```

Os arquivos de resultado de cada bateria (`backtest_*.csv`, `treino_backtest_*.txt`) ficam fora do
git — veja o `.gitignore` da raiz.

---

# Apêndice: como o bot antigo funcionava

O texto abaixo veio do README antigo da raiz, de quando as cinco estratégias ainda rodavam. Está
guardado aqui porque descreve o `trader.py` e tudo que girava em volta dele. **Nada disso roda
hoje** — e os comandos valem rodando de dentro de `pesquisa/`.

## Fluxo

1. **Dados ao vivo:** websocket da Binance (preço a cada negócio) + contexto em segundo plano.
2. **Gráfico:** tendência de alta + caiu forte + RSI esgotado começando a virar.
3. **Comitê:** pode vetar (notícia grave, choque geopolítico, cenário ruim, projeto fraco, alavancagem lotada) e ajusta o tamanho da mão.
4. **Escada:** reserva 100% do dinheiro da moeda, compra só um pedaço (20%) e vai comprando mais 20% a cada queda extra.
5. **Fundo:** quando vê pânico (RSI muito baixo + volume explodindo) e a primeira vela de virada perto da mínima, compra **todo o resto**.
6. **Saída:** stop de proteção abaixo do último degrau → depois do fundo, stop logo abaixo da mínima → stop móvel na alta → tempo máximo → notícia grave.

Ninguém sabe o preço mínimo de verdade: o "fundo" é o ponto mais provável segundo esses sinais.

## Perfil conservador (modo `suporte`)

Alternativa ao swing com escada. Só compra quando tudo isto acontece junto:
1. projeto muito consolidado (lista fixa: BTC, ETH, BNB, SOL, XRP, ADA, LINK, LTC, TRX, AVAX, DOT + fundamentos ≥ 0,75);
2. moeda em **tendência de baixa**;
3. preço encostado numa **zona de suporte**: faixa de preço onde a moeda já parou de cair pelo menos 2 vezes no último ano;
4. o suporte reagiu: RSI esgotado virando e vela fechando acima da máxima da anterior;
5. passou pelo comitê global (cenário ≥ -0,3, sem euforia, sem choque, sem notícia grave, BTC não caiu mais de 6% em 72h).

Compra **metade**; a outra metade só se o preço subir 2% (o suporte segurou). Se o suporte quebrar, sai: stop 2% abaixo da zona.
Ligar no lugar do swing: em `pesquisa/config_modos.py`, `ATIVOS = ["suporte", "hold"]`. Testar: `cd pesquisa && python backtest.py suporte 365`.

## Comprar força (modo `rompimento`)

O contrário do swing: em vez de esperar a queda, entra quando o preço **rompe pra cima**. Compra quando:
1. a moeda está em tendência de alta (mesma regra do swing: médias de 50/200 e inclinação positiva);
2. o preço passa do **nível de rompimento** — a maior máxima diária dos últimos 20 dias, contando só
   velas de dias já fechados (a vela anterior de 1h fechou abaixo ou igual ao nível e a atual acima);
3. a vela do rompimento tem **volume ≥ 1,5x** a média das últimas 20 velas;
4. o preço ainda não está **esticado**: no máximo 3% acima do nível.

Entra com **tudo de uma vez** (`escada=dict(fracao=1.0, degraus=1, ...)`; a escada tipo `confirmacao`
também funciona) e segura com stop móvel largo: stop inicial 4 ATR, trailing de 4 ATR depois de +5%,
no máximo 30 dias. Não usa o detector de fundo. Ajustes em `MODOS["rompimento"]["rompimento"]`:
`dias` (tamanho da janela), `volume_min` e `max_esticado`.

Testar: `cd pesquisa && python backtest.py rompimento --inicio 2025-01-01 --fim 2025-03-31`.
Ainda **não** roda ao vivo: pra ligar, coloque `"rompimento"` em `ATIVOS`.

## Filtro de maré longa (`mare_longa`)

Opcional e **desligado em todos os modos** (`mare_longa=False` em `pesquisa/config_modos.py`). Com `mare_longa=True`,
o comitê só deixa abrir posição nova se o **fechamento diário do BTC/USDT do dia anterior** estiver acima
da **média simples de 200 dias**; senão barra com o motivo `btc_abaixo_media_200`. Se não der pra calcular
(histórico curto, erro de rede), também barra. O filtro não mexe em saídas nem em posições já abertas.

O backtest baixa o BTC diário com mais de 200 dias de folga antes do início; o trader recalcula a partir
de velas diárias no máximo 1 vez por hora. A leitura do dia D usa só velas até D-1 (sem olhar o futuro) —
`cd pesquisa && python teste_sem_futuro.py` confere isso com dados inventados, sem rede.

## Comandos

```
nix-shell --run "bash -c 'cd pesquisa && python trader.py papel'"
```
(o `shell.nix` da pasta monta o ambiente) · `cd pesquisa && python trader.py contexto` · `cd pesquisa && python trader.py demo` (precisa `BINANCE_DEMO_KEY`/`SECRET`) · `cd pesquisa && python trader.py real`

Backtest, nos dois formatos (quantos dias pra trás, ou um período fixo):
```
cd pesquisa && python backtest.py swing 180
cd pesquisa && python backtest.py rompimento --inicio 2025-01-01 --fim 2025-03-31
```
Com `--inicio`/`--fim` o teste só abre e fecha operações dentro do intervalo (o `--fim` entra inteiro, até
o fim daquele dia) e o histórico anterior é baixado só pra aquecer os indicadores. Posições ainda abertas
no fim são avaliadas pelo último preço, e a comparação "só comprar BTC e segurar" usa o mesmo intervalo.

Parar vendendo tudo: `touch PARAR`. Ctrl+C só pausa (retoma de onde parou).

**Permanente no NixOS:** `pesquisa/cripto-bot.nix` cria um serviço systemd (liga no boot, volta se cair).
Importe no `configuration.nix` (ele usa o `nix/python-env.nix` da raiz), rode `sudo nixos-rebuild switch` e acompanhe com `journalctl -u cripto-bot -f`.

## Arquivo de treino (`treino_<modo>.txt`)

Uma linha JSON por registro, pronto pro futuro modelo de IA (`pandas.read_json(arquivo, lines=True)`):
- `"tipo": "sinal"` — todo sinal do gráfico, com o retrato do contexto, se foi tomado e, se não, por quê;
- `"tipo": "operacao"` — toda operação fechada: retrato na entrada, degraus, se chegou a 100%, lucro, duração, motivo da saída, quanto chegou a ficar a favor e contra.

O backtest gera `treino_backtest_<modo>.txt` no mesmo formato (milhares de exemplos rápidos).

## HEIMDALL → bot

O HEIMDALL lê G1, CNN, CNN Brasil, CNBC, BBC, Al Jazeera, InfoMoney, CoinDesk, Cointelegraph e Decrypt,
filtra o que importa pro mercado, o modelo local classifica e grava `analise_*.txt`:

```
{"tipo":"resumo","ts":...,"risco_global":-0.3,"choque":false,"texto":"principais manchetes"}
{"tipo":"noticia","ts":...,"fonte":"cnbc","titulo":"...","sent":-0.8,"grave":false,"moedas":[],"tema":"geopolitica","peso":0.9}
```

O rsync entrega em `inbox/` do bot; o bot lê a cada 1 min, move pra `inbox/lidos/` e usa no comitê.
Se o HEIMDALL ficar 2h sem mandar nada, o bot volta pros feeds embutidos.
O bot trata o arquivo como dado: valida cada campo, limita os números e descarta linha estranha.

**Instalar (no HEIMDALL):**
```
ollama pull qwen2.5:3b && ssh-keygen -t ed25519 -f ~/.ssh/heimdall_bot -N "" -C heimdall-bot
```
**Autorizar a chave só pra escrever na inbox** (precisa do pacote `rrsync` na máquina do bot):
```
ssh USUARIO@IP-DO-BOT "mkdir -p ~/cripto_bot/inbox && echo 'command=\"rrsync -wo \$HOME/cripto_bot/inbox\",restrict $(cat ~/.ssh/heimdall_bot.pub)' >> ~/.ssh/authorized_keys"
```
**Agendar a cada 15 min:**
```
(crontab -l 2>/dev/null; echo "*/15 * * * * cd ~/heimdall && HD_DESTINO=USUARIO@IP-DO-BOT: python3 noticias.py >> noticias.log 2>&1") | crontab -
```
Testar sem enviar: `python3 noticias.py --teste` (dentro de `pesquisa/heimdall/`).

## Dinheiro e travas

Capital: papel/demo 1000 USDT de mentira, real 50 USDT (`TRAVAS` no `config.py` da raiz).
A Binance exige ~5 USDT por ordem; cada degrau precisa de pelo menos 6 USDT. Com pouco dinheiro o bot
diminui os degraus automaticamente ou compra tudo de uma vez. A escada completa nos 3 modos precisa de uns 300 USDT.

Travas: perda de 5% no dia → vende day/swing e para até amanhã (hold segue); 30 posições novas/dia;
3 perdas seguidas → pausa 2h; stop de emergência na Binance; recusa chave de API com saque.

