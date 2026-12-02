# Relatório da noite — 2026-11-30

> **Nota de hoje:** este relatório é de 2026-11-29 e descreve o `tendencia-bot.nix`, que **não
> existe mais**: o serviço e o timer agora vêm do módulo `nix/modulo.nix`, pelo flake. O texto
> abaixo ficou como estava, só com o nome de usuário trocado por `<usuario>`.

Trabalho autônomo em `~/cripto_bot`. Objetivo: colocar a regra dos 200 dias (H2/H3 do
`longo_prazo.py`) pra rodar ao vivo, com verificações, agendamento e documentação.

**Resumo:** etapas 1 a 6 **prontas**. As 3 verificações offline passaram, o smoke test com rede
rodou, o pyflakes está limpo nos 11 arquivos `.py` e o `.nix` novo passou no parse. Nada foi
aplicado no sistema e nada rodou em demo ou real.

| Etapa | O quê | Status |
|---|---|---|
| 1 | `tendencia_viva.py` + `sinal_tendencia.py` + `TENDENCIA` no `config.py` | **pronto** |
| 2 | verificações (idempotência, equivalência, sem futuro, pyflakes, smoke) | **pronto** |
| 3 | `tendencia-bot.nix` (oneshot + timer 00:10 UTC, `Persistent=true`) | **pronto** (criado, não aplicado — era o combinado) |
| 4 | README | **pronto** |
| 5 | `MANHA.md` | **pronto** |
| 6 | este relatório | **pronto** |

Commits: `572902d` (1+2), `44cd134` (3), `9387908` (4), `69523b2` (5), e o deste relatório.

---

## Etapa 1 — a estratégia ao vivo

**A mesma função de sinal nos dois lados.** Extraí a regra pra `sinal_tendencia.py`
(`media_longa` e `comprado`) e fiz o `longo_prazo.py` passar a chamá-la. O refactor é de
comportamento idêntico: rodei a bateria inteira depois e a única linha que mudou no
`resultados4/RESULTADOS4.md` foi a da data de geração. O `tendencia_viva.py` chama as mesmas
funções, então as regras não têm como se separar sem a verificação (b) perceber.

**`config.py`** ganhou só o dicionário `TENDENCIA`, exatamente como pedido. Nenhuma outra linha
do arquivo foi tocada.

**Idempotência.** A decisão é um *estado* ("este bolso tem que estar comprado"), não um evento.
Quando o script acorda, compara o estado desejado com o atual e só manda ordem se forem
diferentes. Rodar de novo no mesmo dia não repete nada porque na segunda vez já está igual. O
aporte semanal do papel tem trava própria, pela data da segunda-feira.

**Segurança** (toda vinda do `trader.py`): recusa chave com permissão de saque no modo real
(`sapi_get_account_apirestrictions`), exige `BOT_CONFIRMO_RISCO="EU ASSUMO O RISCO"`, respeita o
mínimo de ordem da Binance (o maior entre `TRAVAS["ordem_min"]` e o `limits.cost.min` do par),
vende só a quantidade que o bot comprou (`min(unidades_do_bot, saldo_livre)`) e nunca gasta mais
que `saldo_livre * 0.98`.

**Uma diferença do enunciado original, de propósito:** o arquivo de parada é o
`PARAR_TENDENCIA`, separado do `PARAR` do `trader.py`, como você pediu nesta versão. Os dois não
se misturam — parar uma estratégia não derruba a outra.

**Opções:** `--status` (mostra tudo, não opera), `--seco` (decide e mostra, não envia),
`--religar` (reativa depois de um `PARAR_TENDENCIA`) e `--teste-ordem` (só demo). **Não rodei o
`--teste-ordem`**, como combinado.

## Etapa 2 — verificações

Saídas completas em `verificacoes_tendencia/`.

### a) Idempotência — passou

```
ok  decisão = comprar (2022-06-03): 1ª execução 2 ordem(ns) em 2 bolso(s), 2ª 0, 3ª 0 -> no máximo 1 ordem por bolso em 3 execuções do mesmo dia
ok  decisão = vender (2021-10-29): 1ª execução 2 ordem(ns) em 2 bolso(s), 2ª 0, 3ª 0 -> no máximo 1 ordem por bolso em 3 execuções do mesmo dia
ok  aporte semanal na segunda 2021-11-01: aportado 1020 -> 1020 (2ª vez no mesmo dia) -> 1020 (terça)
```

Uma observação sobre o enunciado: ele fala em "no máximo 1 ordem", mas a configuração tem **dois**
bolsos (BTC e ETH), então a primeira execução legitimamente manda até 2 ordens — uma por bolso. O
que o teste garante é a propriedade que interessa: **no máximo 1 ordem por bolso**, e a segunda e
a terceira execução do mesmo dia geram **zero**.

Isso também foi confirmado ao vivo: rodei `tendencia_viva.py papel` duas vezes seguidas de verdade
e a segunda não fez nada nem repetiu o aporte (`verificacoes_tendencia/saida_papel_2a_vez.txt`).

### b) Equivalência com a H2 — passou

```
ok  decisão dia a dia: 1000 comparações (2 moedas x 500 dias), 0 divergência(s)
ok  replay de 500 dias (2025-07-19 a 2026-11-30): a carteira do tendencia_viva bateu com a da H2 em todos os dias (0 divergência(s))
    no fim do replay: comprado em nada; estado final da H2: nada
```

São duas conferências: a decisão pura dia a dia, e um replay do script inteiro (com um dublê da
Binance) comparando a **carteira** com a da H2 em cada um dos 500 dias.

### c) Não olhar o futuro — passou

```
ok  quadro_diario: das 6 velas cruas sobraram 5; a última é 2024-03-09 (a de hoje, 2024-03-10, foi jogada fora)
ok  corte 2022-05-16: 0 divergência(s) na decisão pura; 4 ordem(ns) idênticas antes do corte (iguais); carteira na abertura do corte idêntica; depois do corte o futuro estragado realmente mudou as coisas
ok  corte 2022-10-13: 0 divergência(s) na decisão pura; 6 ordem(ns) idênticas antes do corte (iguais); carteira na abertura do corte idêntica; depois do corte o futuro estragado realmente mudou as coisas
ok  corte 2023-03-12: 0 divergência(s) na decisão pura; 8 ordem(ns) idênticas antes do corte (iguais); carteira na abertura do corte idêntica; depois do corte o futuro estragado realmente mudou as coisas
```

O teste também exige que estragar o futuro **mude** alguma coisa depois do corte — senão ele
estaria cego e passaria por acidente.

O ponto mais importante pro bot ao vivo é o primeiro: `quadro_diario` joga fora a vela de hoje,
que ainda está aberta. Rodando às 00:10 UTC, a decisão usa o fechamento de ontem pra trás.

### d) pyflakes — limpo

`python -m pyflakes *.py` nos 11 arquivos (`backtest, config, contexto, longo_prazo, motor,
sinal_tendencia, tecnica, tendencia_viva, teste_sem_futuro, teste_tendencia, trader`): **saída
vazia, código 0**.

### e) Com rede — rodou

`python tendencia_viva.py papel --status`:

```
estratégia da média de 200 dias | modo papel | estado novo (nunca rodou)
  BTC/USDT   fatia 50%
    preço agora .......... 59,889.82
    última vela fechada .. 2026-11-29 fechou em 60,013.02
    média de 200 dias ..... 71,668.84
    fechamento vs média .. -16.26%
    decisão de hoje ...... USDT  (bolso está em USDT)  -> nada a fazer
    bolso ................ 500.00 USDT em caixa + 0.0000000000 BTC = 500.00 USDT
  ETH/USDT   fatia 50%
    preço agora .......... 1,652.74
    última vela fechada .. 2026-11-29 fechou em 1,656.21
    média de 200 dias ..... 2,101.76
    fechamento vs média .. -21.20%
    decisão de hoje ...... USDT  (bolso está em USDT)  -> nada a fazer
    bolso ................ 500.00 USDT em caixa + 0.0000000000 ETH = 500.00 USDT
  TOTAL .................. 1000.00 USDT | aportado 1000.00 | retorno +0.00%
  aporte semanal do papel: 20.00 toda segunda (último: nenhum)
```

`python tendencia_viva.py papel`:

```
data=2026-11-30T02:07:35 | decisao=inicio | motivo=estado novo com 1000.00 USDT em 2 bolso(s)
data=2026-11-30T02:07:35 | decisao=aporte | feito=sim | valor=20.0 | motivo=segunda-feira 2026-11-30
data=2026-11-30T02:07:36 | moeda=BTC/USDT | vela=2026-11-29 | preco=60013.02 | media=71668.84 | alvo=USDT | agora=USDT | decisao=nada | motivo=o bolso já está no estado certo
data=2026-11-30T02:07:36 | moeda=ETH/USDT | vela=2026-11-29 | preco=1656.21 | media=2101.76 | alvo=USDT | agora=USDT | decisao=nada | motivo=o bolso já está no estado certo
data=2026-11-30T02:07:36 | decisao=resumo | ordens=0 | patrimonio=1020.0 | aportado=1020.0 | retorno=+0.00% | bolsos=BTC/USDT: 510.00 (USDT); ETH/USDT: 510.00 (USDT)
```

**Zero ordens, e está certo.** BTC e ETH fecharam ontem bem abaixo da média de 200 dias, então os
dois bolsos ficam em USDT. O aporte de 20 USDT entrou (hoje é segunda em UTC) e ficou esperando em
caixa — é exatamente o que a H3 faz quando a moeda está abaixo da média. Nenhum
`operacoes_tendencia_papel.csv` foi criado, porque não houve ordem.

Na segunda execução seguida, a linha do aporte não aparece e o `aportado` continua 1020.

## Etapa 3 — agendamento

`tendencia-bot.nix`: serviço `Type=oneshot` com o `python-env.nix` da pasta,
`usuario="<usuario>"`, `modo="papel"`, `EnvironmentFile = "-/home/<usuario>/cripto_bot/.env"`
(opcional), mesmo endurecimento
do `cripto-bot.nix` (`User`, `WorkingDirectory`, `NoNewPrivileges`, `PrivateTmp`) e `TZ=UTC`.
Timer `OnCalendar = "*-*-* 00:10:00 UTC"`, `Persistent = true` e `RandomizedDelaySec = 120`.

`nix-instantiate --parse tendencia-bot.nix` passou. **Só criei o arquivo; não apliquei nada** —
sem `sudo`, sem mexer em `/etc/nixos`, sem `nixos-rebuild`.

## Etapas 4 e 5 — documentação

README com uma seção nova explicando a estratégia em linguagem simples, os comandos, o
agendamento, como parar e a ordem papel → demo → real; mais uma seção curta sobre o
`longo_prazo.py`, que tinha ficado sem documentação.

`MANHA.md` com o passo a passo. Os 19 comandos em fish foram conferidos um a um com
`fish -n -c` (lista em `verificacoes_tendencia/manha_comandos_conferidos.txt`); nenhum foi
executado.

---

## Arquivos

**Criados:** `sinal_tendencia.py`, `tendencia_viva.py`, `teste_tendencia.py`, `tendencia-bot.nix`,
`MANHA.md`, `RELATORIO_NOITE.md`, `verificacoes_tendencia/` (6 saídas).

**Alterados:** `config.py` (só o `TENDENCIA` novo), `longo_prazo.py` (passa a usar o
`sinal_tendencia.py`, sem mudar resultado), `README.md`, `.gitignore` (`PARAR_TENDENCIA` e
`log_tendencia_*.txt`), `resultados4/RESULTADOS4.md` (só a data, da re-rodagem).

**Não tocados:** `trader.py`, `motor.py`, `tecnica.py`, `contexto.py`, `backtest.py`,
`cripto-bot.nix` — conferido com `git diff`.

**Gerados pelo smoke test** (ignorados pelo git): `estado_tendencia_papel.json`,
`log_tendencia_papel.txt`.

## O que eu não fiz, e por quê

- **Não apliquei o módulo NixOS.** Precisa de `sudo` e de editar `/etc/nixos` — proibido. O passo 1
  do `MANHA.md` tem as duas linhas exatas.
- **Não rodei demo nem real, e não criei o `.env`.** Proibido. O `--teste-ordem` está pronto e
  testado só no caminho do código; quem dispara é você (passo 4 do `MANHA.md`).
- **Não parei processos.** Não achei o `tmux` instalado nesta máquina (`tmux: comando não
  encontrado`), então não havia sessão `bot` rodando pra eu atrapalhar.

## Pendências que dependem de você

1. Importar o `tendencia-bot.nix` no `configuration.nix` e rodar `sudo nixos-rebuild switch`
   (`MANHA.md`, passo 1).
2. Criar o `.env` com as chaves do demo e rodar o `--teste-ordem` (passos 3 e 4).
3. Decidir quando trocar `modo = "papel"` por `"demo"` (passo 5).
4. **Resolvido por você ou não?** O `config.py` está com `ATIVOS = ["hold"]` desde 22:37 de ontem
   (mudança sua, não minha) e segue **sem commit**, junto com o `config.py.original`,
   o `config.py.base3` e as pastas `resultados2/` e `resultados3/`. Não commitei nada disso porque
   não é meu e você não pediu. Se quiser que entre, é um comando só.
5. Uma observação sobre o que a estratégia está vendo agora: com BTC 16% e ETH 21% abaixo da média
   de 200 dias, ela vai ficar parada em USDT até o preço cruzar pra cima. Isso pode levar semanas
   ou meses. O log vai registrar uma linha por dia dizendo "o bolso já está no estado certo" — é
   sinal de que está funcionando, não de que travou.
