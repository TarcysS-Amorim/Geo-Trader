# cripto_bot — a regra dos 200 dias

Um bot que compra e vende BTC e ETH seguindo **uma pergunta só**, uma vez por dia:

> O fechamento de ontem está acima da média dos últimos 200 dias?

Se está, o dinheiro fica na moeda. Se não está, fica em USDT. Mais nada.

Isso é o que sobrou de cinco estratégias mais espertas que foram testadas, medidas e
**reprovadas** — e é por isso que este repositório é mais sobre o processo do que sobre o código:
a parte difícil não foi programar o bot, foi aceitar os números e jogar fora o que não funcionava.

> **Não é recomendação de investimento.** É um projeto de estudo. Cripto é um mercado volátil onde
> perder todo o dinheiro é um desfecho possível; backtest bonito não é promessa de nada, e os
> números aqui vêm de um período específico que pode não se repetir. Se você usar isto, use por
> sua conta e risco, com dinheiro que você pode perder inteiro.

---

## A história: cinco estratégias reprovadas

Cada uma destas parecia boa no papel. Os números são os dos relatórios gerados pelos próprios
backtests, que estão guardados em [`pesquisa/`](pesquisa/README.md) com a saída crua de cada teste.

| # | estratégia | a ideia | o veredito |
|---|---|---|---|
| 1 | **day** | velas de 5 min, comprar queda forte com RSI esgotado | **-4,6%** em 30 dias e **-8,4%** em 90. Taxa de acerto abaixo de 50%, perda concentrada nos degraus mais fundos. Em velas de 5 minutos, o custo come tudo. |
| 2 | **swing** | velas de 1h, mesma ideia mais devagar, com escada de compras | **+2,6%** em 180 dias, **0,0%** em 365, **-17,8%** em 730 (pior queda -28,8%). Num ano dá +1,4%, no outro -21,5%: isso não é regra, é sorte de janela. |
| 3 | **suporte** | só projetos grandes, só encostado numa zona que já segurou o preço antes | Negativa em **todos** os períodos: -3,7% / -11,9% / -14,5%. Acerto de 30%. O suporte quebra mais do que segura. |
| 4 | **rompimento** | o contrário: comprar força, quando o preço rompe a máxima de 20/55 dias com volume | A que mais prometeu: **+36,1%** em 2025. E **-0,4%**, **-2,0%**, **-8,2%** nos três anos anteriores; trocando "as 20 maiores de hoje" por uma lista fixa de majors, virou **-25,5%** em 2023. O ganho era viés de sobrevivência. |
| 5 | **hold** (do bot antigo) | comprar e segurar com comitê, notícias, escada e stop | **+83,0%** em 1500 dias — contra **+209,2%** de simplesmente comprar BTC e segurar. Ganhou dinheiro **perdendo feio pra não fazer nada**. |

O bot que rodava essas cinco coisas tinha comitê de decisão, leitura de notícias por IA, nota de
fundamentos, escada de compras, detector de fundo, stop móvel e filtro de maré. Nada disso
sobreviveu ao teste de "isso é melhor do que não fazer nada?".

### O que passou

Depois dos cinco, as regras foram refeitas do zero em velas **diárias**, com sinal no fechamento
do dia D e ordem na abertura de D+1, taxa de 0,1% nas duas pontas, caixa rendendo zero. Sete
estratégias, seis períodos, BTC e ETH — a bateria inteira está em
[`pesquisa/resultados4/RESULTADOS4.md`](pesquisa/resultados4/RESULTADOS4.md):

| estratégia | TOTAL 2022→2026: retorno sobre o aportado / pior queda |
|---|---|
| R1 comprar e segurar *(referência)* | -13,4% / -68,9% |
| R2 aporte semanal *(referência)* | +7,3% / -53,5% |
| H1 aporte no medo | +10,2% / -51,3% |
| **H2 média de 200 dias** | **+136,5% / -30,3%** |
| **H3 aporte + média de 200 dias** | **+48,5% / -27,3%** |
| S1 tartaruga | -18,7% / -54,3% |
| S2 tartaruga com ATR | +38,1% / -39,4% |

A **H2** foi a única que ganhou das duas referências em retorno **e** em pior queda ao mesmo
tempo. Ano a ano fez -8,1% / +72,0% / +65,1% / -9,9% / -1,4%: nos anos de queda perdeu pouco
(2022: -8,1% contra -65,9% de comprar e segurar) e nos de alta acompanhou boa parte da subida.

É ela que o `tendencia_viva.py` roda de verdade. A **H3** é o aporte semanal, ligado no modo papel.

---

## Como a regra funciona

Cada moeda tem um **bolso** de dinheiro só dela — hoje BTC e ETH, com metade do capital cada um.
Uma vez por dia, para cada bolso:

```
        fechamento de ONTEM  >  média dos últimos 200 dias ?
                 │                              │
                sim                            não
                 │                              │
        bolso 100% na moeda            bolso 100% em USDT
```

- Se a resposta não mudou desde ontem, **o bot não faz nada e vai embora**.
- Ele só manda ordem no dia em que o preço **cruza** a média, para um lado ou para o outro.
- Na prática são poucas operações por ano: o bot passa os períodos de alta comprado e os de queda
  em dinheiro.

A média de 200 dias é lenta **de propósito**. Ela ignora sustos de uma semana e só muda de lado
quando a tendência muda de verdade. O preço disso é que o bot sempre entra um pouco depois do
fundo e sai um pouco depois do topo — e é isso mesmo, ele não tenta adivinhar.

No **modo papel** existe ainda o aporte da H3: 20 USDT toda segunda-feira, divididos entre os
bolsos. Se a moeda estiver abaixo da média, esse dinheiro fica esperando em USDT no bolso dela e
só é investido quando o preço voltar pra cima da média.

### Por que não dá pra rodar duas vezes sem querer

A decisão do bot é um **estado** ("este bolso tem que estar comprado"), não um evento ("compre
agora"). Quando ele acorda, olha como o bolso está e só manda ordem se estiver diferente do que
deveria. Rodar de novo no mesmo dia — ou dez vezes — não repete nada, porque na segunda vez o
bolso já está do jeito certo. O aporte semanal tem uma trava separada, pela data da segunda-feira.

Por isso o programa **roda uma vez e termina**: ele foi feito pra ser agendado, não pra ficar
ligado.

---

## Arquitetura

```
  timer do systemd (00:10 UTC, logo depois de a vela diária fechar)
            │
            ▼
   tendencia_viva.py  ──►  sinal_tendencia.py   (a regra, num lugar só)
            │                      ▲
            │                      └──────────  pesquisa/longo_prazo.py (o backtest)
            │                                   os dois chamam a MESMA função
            ├──►  ccxt ──► Binance              (velas públicas; ordens só em demo/real)
            ├──►  estado_tendencia_<modo>.json   (os bolsos; troca atômica, nunca pela metade)
            ├──►  log_tendencia_<modo>.txt       (uma linha por decisão)
            ├──►  operacoes_tendencia_<modo>.csv (uma linha por ordem)
            └──►  avisos.py ──► ntfy ──► celular (compra, venda, erro)

  painel.py  ──► lê o estado + o journal + velas públicas ──► http://127.0.0.1:8765
                 (só leitura: não decide, não ordena, não grava, não vê chave)
```

| arquivo | pra quê |
|---|---|
| `sinal_tendencia.py` | **a regra**, isolada: média de 200 dias e a decisão comprado/USDT |
| `tendencia_viva.py` | o bot: lê estado, decide, executa, registra e avisa |
| `config.py` | os ajustes: moedas, fatias, capital por modo, aporte, avisos |
| `avisos.py` | notificação no celular pelo ntfy (só `urllib`) |
| `painel.py` | painel web local, somente leitura |
| `testes/` | unittest offline: idempotência, equivalência, sem futuro e avisos |
| `flake.nix`, `nix/` | pacote, devShell e o módulo NixOS `services.tendencia-bot` |
| `pesquisa/` | as cinco estratégias reprovadas e as quatro baterias de backtest |

**Uma só fonte da verdade.** A decisão mora em `sinal_tendencia.py` e é chamada tanto pelo bot ao
vivo quanto pelo backtest. Não existe "a regra do backtest" e "a regra do bot" — existe a regra. O
teste de equivalência confere isso toda vez que roda.

### O que garante que ele não se engana sozinho

```fish
nix-shell --run "python -m unittest discover -s testes -t ."
```

15 testes, **sem rede nenhuma**, com dados fixos, em uns 9 segundos:

1. **idempotência** — a 2ª e a 3ª execução do mesmo dia geram zero ordens, o arquivo de estado não
   muda e o aporte de segunda não entra duas vezes;
2. **equivalência** — num replay dia a dia de 500 dias, a decisão e a carteira do bot batem com as
   da H2 do backtest em todos os dias;
3. **não olhar o futuro** — estragar os dados a partir de um dia qualquer não muda nenhuma decisão,
   ordem ou carteira anterior àquele dia; e a vela de hoje, que ainda está aberta, é sempre jogada
   fora (a decisão de hoje só usa o fechamento de ontem pra trás);
4. **avisos** — com um servidor de ntfy falso em `127.0.0.1`, compra, venda e erro chegam; com o
   servidor desligado, as ordens, a carteira e o arquivo de estado saem **idênticos** aos da rodada
   em que o aviso funcionou.

Os dados são os 900 dias de BTC e ETH congelados em `testes/dados_fixos/`, versionados de
propósito: o teste dá o mesmo resultado hoje e daqui a um ano.

---

## Segurança

Este é um programa que fica sozinho com acesso a dinheiro. As decisões de segurança importam tanto
quanto a estratégia:

**O painel só existe em `127.0.0.1`.** O endereço está travado no `painel.py` e não é opção do
módulo NixOS. Ninguém na sua rede local enxerga a porta. Pra ver do celular, túnel SSH:
`ssh -L 8765:127.0.0.1:8765 fulano@IP-DO-BOT`. O painel também não recebe o arquivo de ambiente:
ele nunca vê chave de API, e não grava nada.

**A chave de API só pode comprar e vender.** No modo real o bot consulta as permissões da chave na
Binance e **se recusa a rodar** se ela tiver permissão de saque. Se a chave não estiver travada por
IP, ele avisa — e a recomendação é travar no IP da sua casa. Sem permissão de saque e com IP
travado, uma chave roubada não leva o dinheiro embora.

**A chave privada fica fora do repositório.** No modo real dá pra usar uma chave **Ed25519** em vez
do segredo HMAC: o bot recebe o caminho de um `.pem` e **recusa rodar** se esse arquivo estiver
dentro da pasta do projeto (chave em pasta de git é chave vazada, mais cedo ou mais tarde) ou se a
permissão passar de 600. O arquivo é lido uma vez, na hora de montar a exchange, e não é guardado
em lugar nenhum.

**Os avisos não carregam segredo.** A mensagem que vai pro celular tem moeda, ação, preço, valor e
modo — e só. Texto de erro passa por uma faxina que troca caminhos do sistema por `<caminho>` e
apaga `apiKey=`, `secret=`, assinaturas e sequências com cara de chave, porque quem souber o nome
do tópico do ntfy lê os seus avisos. Falhar um aviso nunca derruba o bot nem muda uma decisão: todo
envio está dentro de um `try/except` com 10 segundos de timeout, e sai **depois** de a ordem já
estar executada e registrada.

**O que nunca entra no git:** `.env`, `*.pem`, `*.key`, estado, logs, csv de ordens e caches de
dados — tudo no `.gitignore`. O histórico inteiro foi varrido com `gitleaks`: nenhum segredo. O
serviço roda com `NoNewPrivileges`, `PrivateTmp`, `ProtectSystem=strict` e só escreve na pasta de
trabalho.

**A trava de parada.** `touch PARAR_TENDENCIA` faz a próxima execução vender tudo, voltar pra USDT
e desligar a estratégia. Pra religar: apague o arquivo e rode com `--religar`.

---

## Como rodar

### Rápido, sem instalar nada

```fish
cd ~/cripto_bot
nix-shell --run "python tendencia_viva.py papel --status"   # mostra tudo, não opera
nix-shell --run "python tendencia_viva.py papel"            # decide e executa (uma vez)
nix-shell --run "python painel.py"                          # http://127.0.0.1:8765
```

Opções do bot: `--status` (não opera) · `--seco` (decide e mostra, não envia) · `--religar` ·
`--teste-aviso` (só manda uma notificação de teste) · `demo --teste-ordem` (compra 10 USDT de BTC e
vende em seguida, só pra testar o caminho das ordens).

Arquivos que ele escreve: `estado_tendencia_<modo>.json` (os bolsos), `log_tendencia_<modo>.txt`
(uma linha por decisão) e `operacoes_tendencia_<modo>.csv` (uma linha por ordem).

### Com o flake

O `flake.nix` fixa o nixpkgs numa revisão: o que builda hoje builda igual daqui a um ano. Este
sistema não tem flakes ligados, daí o `--extra-experimental-features` em todo comando. O flake só
enxerga arquivo que está no git — depois de criar ou mexer em arquivo, `git add` antes de buildar.

```fish
cd ~/cripto_bot
nix --extra-experimental-features 'nix-command flakes' flake check
nix --extra-experimental-features 'nix-command flakes' build .#default
./result/bin/tendencia-bot papel --status
```

| saída do flake | o que é |
|---|---|
| `packages.default` | `tendencia-bot` e `tendencia-painel`, com o Python do `nix/python-env.nix` dentro |
| `devShells.default` | o mesmo ambiente do `shell.nix` (que continua funcionando sem flakes) |
| `nixosModules.default` | o módulo `services.tendencia-bot` (`nix/modulo.nix`) |

O `flake check` roda a bateria de `testes/` dentro do sandbox e avalia o módulo num NixOS de
mentira, montando as units de verdade.

### Deixar agendado (NixOS)

No `configuration.nix`:

```nix
{ config, pkgs, ... }:
let bot = builtins.getFlake "git+file:///home/fulano/cripto_bot";
in {
  imports = [ ./hardware-configuration.nix bot.nixosModules.default ];

  services.tendencia-bot = {
    enable = true;
    user = "fulano";                                # o seu usuário
    diretorio = "/home/fulano/cripto_bot";          # onde ficam estado, log e csv
    modo = "papel";                                 # papel | demo | real
    horario = "*-*-* 00:10:00 UTC";                 # logo depois de a vela diária fechar
    arquivoAmbiente = "/home/fulano/.config/tendencia-bot/ambiente";
    painel.enable = true;                           # painel em http://127.0.0.1:8765
  };
}
```

O módulo não tem usuário nem caminho `/home` escrito dentro dele: tudo vem das opções. O serviço do
bot é **oneshot** — o timer acorda ele uma vez por dia, ele decide, executa e sai; com
`Persistent = true`, se o PC estiver desligado na hora, ele roda assim que ligar.

```fish
sudo nixos-rebuild switch --option extra-experimental-features "nix-command flakes"
systemctl list-timers tendencia-bot.timer
journalctl -u tendencia-bot -n 30 --no-pager
```

### A ordem certa: papel → demo → real

1. **papel** — preço de verdade, ordem de mentira, com escorregão de 0,05%. Não precisa de chave.
   Deixe rodando alguns dias e confira o `log_tendencia_papel.txt`.
2. **demo** — ordens de verdade no Binance Demo Mode, com saldo de mentira
   (`BINANCE_DEMO_KEY`/`BINANCE_DEMO_SECRET`). Use `--teste-ordem` uma vez antes de confiar no
   automático.
3. **real** — dinheiro de verdade, limitado a `TENDENCIA["capital"]["real"]`. Exige
   `BOT_CONFIRMO_RISCO="EU ASSUMO O RISCO"` e **recusa chave de API com permissão de saque**.
   Comece com pouco.

### O arquivo de ambiente

Fora do repositório, com `chmod 600`:

```
# Binance, modo demo
BINANCE_DEMO_KEY=...
BINANCE_DEMO_SECRET=...

# Binance, modo real — jeito antigo (HMAC)
BINANCE_KEY=...
BINANCE_SECRET=...

# ...ou jeito novo (Ed25519): o .pem fica FORA da pasta do projeto, com chmod 600
BINANCE_PEM=/home/fulano/.chaves/binance_bot.pem

BOT_CONFIRMO_RISCO=EU ASSUMO O RISCO

# avisos no celular (sem isto, ficam desligados)
NTFY_TOPICO=algo-comprido-e-inventado
NTFY_URL=https://ntfy.sh
```

Gerar o par Ed25519 e pegar a chave pública pra colar na Binance:

```fish
mkdir -p ~/.chaves
chmod 700 ~/.chaves
nix-shell -p openssl --run "openssl genpkey -algorithm ed25519 -out ~/.chaves/binance_bot.pem"
chmod 600 ~/.chaves/binance_bot.pem
nix-shell -p openssl --run "openssl pkey -in ~/.chaves/binance_bot.pem -pubout"
```

Ao criar a API key na Binance, escolha o tipo **Ed25519**, cole a chave pública, marque **só**
"Enable Spot Trading" e trave por IP. Quem assina é o próprio ccxt (em `binance.py`, o `sign()` vê
que o *secret* tem `PRIVATE KEY` e é curto, e assina com `eddsa`), usando a biblioteca
`cryptography` que já vem no ambiente — não precisa instalar nada.

---

## Avisos no celular

Quando o bot compra, vende ou dá erro na rodada (inclusive quando morre com uma exceção não
tratada), chega uma notificação pelo [ntfy](https://ntfy.sh). Instale o app, assine um tópico de
nome comprido e inventado, ponha `NTFY_TOPICO` no arquivo de ambiente e teste:

```fish
nix-shell --run "python tendencia_viva.py papel --teste-aviso"
```

Sem `NTFY_TOPICO` os avisos ficam desligados e o bot só escreve `avisos=desligados` no log.

## Painel web

Uma página local pra **olhar** a estratégia rodando. Não decide nada, não manda ordem, não grava
estado, não lê chave: tudo que ela faz é ler o que já existe e desenhar.

```fish
nix-shell --run "python painel.py"            # http://127.0.0.1:8765
nix-shell --run "python painel.py --porta 8766"
```

É uma página só, com CSS e JS dentro dela (sem CDN, sem arquivo externo), que se atualiza sozinha a
cada 60 s. Mostra o patrimônio e o retorno, um card por moeda (preço, média, distância até a média,
quanto falta em USDT pra cruzar, estado do bolso), o gráfico de cada moeda em SVG puro com as
compras e vendas marcadas, e a tabela das últimas 30 rodadas lidas do journal. Os números do
mercado saem das mesmas funções do `--status`, com cache de 60 s; se a Binance falhar, a página
mostra o último dado bom com o aviso "desatualizado" em vez de quebrar.

Conferir que ele só responde aqui dentro (o segundo comando tem que falhar):

```fish
ss -ltn "sport = :8765"
curl -s -m 4 http://(ip -4 addr show scope global | string match -rg 'inet (\S+)/' | head -1):8765/
```

---

## Limitações, honestamente

- **O backtest é otimista por construção.** Ele usa BTC e ETH, que são as moedas grandes *de
  hoje* — a lista de "moedas grandes" de 2022 tinha nomes que já sumiram. Isso é viés de
  sobrevivência e não tem como ser corrigido olhando pra trás.
- **Cinco anos é pouco.** 2022 a 2026 é um ciclo e meio de cripto. A regra dos 200 dias é famosa
  justamente por funcionar em mercados com tendência longa; num mercado de lado por anos, ela
  compra caro e vende barato repetidamente ("serrote").
- **O resultado do papel não é o resultado real.** Falta o livro de ofertas, falta liquidez, falta
  a ordem que não executa no preço que você viu. O escorregão de 0,05% do modo papel é um chute.
- **Não existe stop.** A regra só sai quando a média é cruzada. Uma queda de 40% em três dias é
  absorvida inteira.
- **O bot depende da Binance estar de pé** no minuto em que o timer dispara. Se a API falhar, ele
  registra o erro, avisa e vai embora — a decisão fica pro dia seguinte.
- **Nada disso é recomendação de investimento.** Veja o aviso lá em cima; ele vale de novo aqui.

## Licença

[MIT](LICENSE) — Tarcys, 2026.
