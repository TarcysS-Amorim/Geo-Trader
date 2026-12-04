# Critério para ligar o freio

**Escrito em 2026-12-03, antes de existir um único dia de dados.** É essa a graça: um critério
escrito depois de olhar o resultado não é critério, é desculpa. Se um dia esses números mudarem,
que seja com a data e o motivo escritos aqui embaixo, na seção "mudanças", e nunca no mesmo dia
em que alguém foi conferir o placar.

---

## O que é o freio

A regra dos 200 dias decide sozinha. A IA é consultada **depois**, sem saber o que a regra
decidiu, e a única coisa que ela pode fazer é **segurar uma compra**:

| a regra manda | a IA diz | o que acontece |
|---|---|---|
| comprar | esperar, com confiança **acima** de `freioConfiancaMinima` | a compra **não** é feita |
| comprar | qualquer outra coisa | compra normal |
| vender | qualquer coisa | **vende**, sempre |
| nada | qualquer coisa | **nada**, sempre |

O freio nunca cria uma compra, nunca cria uma venda e nunca impede uma venda. As travas fixas do
bot (`PARAR_TENDENCIA`, ordem mínima, saldo livre) valem **depois** disso, em qualquer nível.

Hoje o nível é `sombra`: o bot pergunta, grava a conversa em `agente/dados/consultas.jsonl` e
**ignora** a resposta. O módulo NixOS tem uma `assertion` que recusa o nível `freio` — ligar o
freio exige mexer no código do módulo, de propósito.

---

## Antes das condições: de qual cérebro estamos falando

Cada consulta é gravada com um **`prompt_id`** — doze caracteres do sha256 da instrução de
sistema, do molde do pedido, do perfil do investidor e do nome do modelo. Mudou qualquer um dos
quatro, mudou o id.

**As quatro condições abaixo contam só as consultas do `prompt_id` de agora** (o da consulta mais
recente). Trocar o modelo, mexer numa frase da instrução ou editar uma linha do perfil **recomeça
a contagem do zero**.

Isso é chato de propósito. Um placar de seis meses só quer dizer alguma coisa se a pergunta tiver
sido a mesma o tempo todo; juntar as respostas de dois cérebros diferentes num número só produz
um número que não é de nenhum dos dois. O `avaliar` continua mostrando o histórico de todos os
cérebros, lado a lado — o que ele não faz é somá-los.

As consultas gravadas antes de o `prompt_id` existir contam como um cérebro chamado `anterior`, e
nunca são editadas.

Os números não mudaram com essa regra: continuam 180 dias, 150 dias cobertos, 5 casos de freio e
a simulação não podendo terminar pior. O que mudou é **quais consultas entram na conta**.

## As quatro condições

Todas as quatro, ao mesmo tempo. `python -m agente avaliar` imprime cada uma com `[x]` ou `[ ]`
e termina dizendo **"CRITÉRIO ATINGIDO"** ou **"AINDA NÃO"**.

### 1. Seis meses entre a primeira e a última consulta limpa (180 dias)

Uma consulta é **limpa** quando o serviço respondeu e a resposta passou nas duas validações (a do
serviço e a do bot) — e, agora, quando ela é do `prompt_id` de agora. Consulta que deu timeout, que voltou com JSON quebrado ou que foi recusada
**não conta** — ela mede a saúde da máquina, não a qualidade da opinião.

Seis meses não é um número mágico: é o mínimo pra a amostra atravessar mais de um humor de
mercado. Menos que isso e o placar mede o trimestre, não o modelo.

### 2. Pelo menos 150 dias **com** consulta limpa

A condição 1 sozinha seria contornável com duas consultas separadas por seis meses. Esta aqui
cobra que o período esteja **coberto**: 150 dias de 180 deixa folga pra máquina desligada, queda
de internet e Ollama fora do ar, sem deixar passar um histórico cheio de buraco.

### 3. Pelo menos 5 casos de freio

Um **caso de freio** é um dia em que o freio teria agido: a regra mandando comprar e a IA dizendo
"esperar" com confiança acima do limite. Com menos de cinco, não existe o que avaliar — a
diferença entre as duas simulações seria ruído de uma ou duas decisões.

Cinco ainda é pouco para qualquer conclusão estatística. Ele não está aqui pra provar que o freio
funciona: está pra garantir que a decisão de ligar não seja tomada no escuro.

### 4. A simulação "regra + freio" não pode terminar pior que a "regra pura"

O `avaliar` replica, em cima do histórico gravado, as duas estratégias nos **mesmos dias e nos
mesmos preços**: uma seguindo a regra e outra seguindo a regra com o freio. Se a do freio
terminar com menos, o critério **não** é atingido.

Repare no que esta condição **não** exige: ela não pede que o freio seja melhor. Pede que ele não
tenha sido pior. É uma barra baixa de propósito — o freio existe pra reduzir uma compra ruim em
um mercado caindo, não pra render mais —, e mesmo assim é a condição mais difícil das quatro.

A simulação é uma aproximação e é bom saber de quê: ela usa só o que está no `consultas.jsonl`,
reconstrói o alvo da regra a partir das decisões gravadas (comprar → alvo comprado, vender → alvo
em USDT, nada → o alvo não mudou), ignora os dias anteriores à primeira compra ou venda, cobra a
taxa de cada transação e **não** simula aporte semanal nem escorregão. Ela responde uma pergunta
só, que é exatamente a pergunta desta condição.

---

## O que NÃO está no critério, e por quê

**A taxa de acerto da IA.** O `avaliar` mostra, pra 7, 14 e 30 dias, se a direção do preço deu o
que a IA disse. É informação boa de olhar e péssima de usar como gatilho: com amostra pequena, a
taxa de acerto é a maneira mais fácil de se enganar, e ela convida a mexer no número ("75% era
demais, 60% está bom") até o resultado passar. O que importa pra ligar o freio não é se a IA
"acerta", é se ligar o freio teria piorado o resultado — e isso é a condição 4.

**A concordância com a regra.** Uma IA que concorda com a regra em 100% dos dias é inútil (nunca
freia) e uma que discorda em 100% é ruído. O número é mostrado porque ajuda a entender o que está
acontecendo, mas não é gatilho de nada.

---

## E se o critério for atingido

Atingir o critério **não liga o freio**. Ele só autoriza a conversa. Os passos, nesta ordem:

1. ler as consultas dos casos de freio uma por uma, com o preço do que aconteceu depois;
2. tirar a `assertion` do `nix/modulo.nix` — de propósito ela está lá pra obrigar uma edição
   consciente, não um `enable = true`;
3. ligar o nível `freio` **no modo papel** por mais um mês, comparando o log com a simulação;
4. só então considerar o modo real.

E se em qualquer momento o freio segurar uma compra que teria sido boa, isso aparece no
`avaliar` na rodada seguinte, porque a simulação continua rodando em cima do histórico inteiro.

---

## Mudanças

| data | o que mudou | por quê |
|---|---|---|
| 2026-12-03 | versão original: 180 dias, 150 dias cobertos, 5 casos, simulação não pior | escrito antes do primeiro dia de dados |
| 2026-12-03 | as condições passam a contar só as consultas do `prompt_id` de agora | o perfil do investidor entrou no prompt; sem essa regra, trocar o cérebro no meio do caminho aproveitaria a contagem de um cérebro que não existe mais. Os quatro números continuam os mesmos |
