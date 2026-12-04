# Módulo NixOS da regra dos 200 dias. Não tem usuário nem caminho /home escrito em lugar nenhum:
# tudo vem das opções abaixo.
#
#   services.tendencia-bot.enable = true;
#   services.tendencia-bot.user = "fulano";
#   services.tendencia-bot.diretorio = "/home/fulano/cripto_bot";
#   services.tendencia-bot.modo = "papel";            # papel | demo | real
#   services.tendencia-bot.horario = "*-*-* 00:10:00 UTC";
#   services.tendencia-bot.painel.enable = true;
#   services.tendencia-bot.agente.enable = true;      # o analista de IA + o serviço de consulta
#   services.tendencia-bot.ia.nivel = "sombra";       # desligado | sombra  (freio ainda não)
#
# QUATRO UNIDADES, e só uma delas chega perto de dinheiro:
#
#   tendencia-bot ......... ONESHOT no timer: decide, executa e sai. É o único que recebe as
#                           chaves da Binance (arquivoAmbiente);
#   tendencia-consulta .... o CÉREBRO: um servidor em 127.0.0.1 que o bot pergunta antes de
#                           decidir. Fica de pé, reinicia sozinho, não recebe arquivo de
#                           ambiente nenhum e só pode escrever na pasta das manchetes;
#   tendencia-agente ...... ONESHOT no timer das 21:30: o relatório diário pro celular. Recebe
#                           só o arquivoAvisos (o tópico do ntfy), nunca as chaves;
#   painel-bot ............ o painel web, SÓ LEITURA, sem arquivo de ambiente.
#
# Nenhum deles, fora o primeiro, tem como mandar ordem (veja agente/__init__.py e o teste
# testes/test_agente_sem_poder.py). Este módulo NÃO liga o Ollama: quem faz isso é o
# `services.ollama` do NixOS, e ele tem que escutar só em 127.0.0.1. Sem Ollama no ar, o
# relatório sai só com as contas e a consulta falha — e o bot segue a regra.
{ config, lib, pkgs, ... }:

let
  cfg = config.services.tendencia-bot;
  inherit (lib) mkEnableOption mkOption mkIf types;
in
{
  options.services.tendencia-bot = {
    enable = mkEnableOption "o bot da regra dos 200 dias (média de 200 dias em BTC e ETH)";

    pacote = mkOption {
      type = types.package;
      default = pkgs.tendencia-bot;
      defaultText = lib.literalExpression "pkgs.tendencia-bot";
      description = "Pacote com os programas tendencia-bot e tendencia-painel.";
    };

    user = mkOption {
      type = types.str;
      example = "fulano";
      description = ''
        Usuário que roda o bot. Precisa existir e precisa poder escrever em `diretorio`.
        O módulo não cria usuário nenhum.
      '';
    };

    group = mkOption {
      type = types.str;
      default = "users";
      description = "Grupo do serviço.";
    };

    rodarBot = mkOption {
      type = types.bool;
      default = true;
      description = ''
        Se o serviço e o timer do BOT existem nesta máquina. Deixe `false` numa máquina que só
        hospeda o cérebro (o serviço de consulta) e o relatório: lá não há chave nem estado, e
        um segundo bot rodando em modo papel só confundiria o histórico.
      '';
    };

    diretorio = mkOption {
      type = types.str;
      example = "/home/fulano/cripto_bot";
      description = ''
        Pasta de trabalho: é onde ficam o estado dos bolsos (`estado_tendencia_<modo>.json`), o
        log e o csv das ordens. Tem que existir e ser do usuário acima.
      '';
    };

    modo = mkOption {
      type = types.enum [ "papel" "demo" "real" ];
      default = "papel";
      description = ''
        papel = preço real e ordem de mentira (não precisa de chave);
        demo  = ordens de verdade no Binance Demo Mode;
        real  = dinheiro de verdade (exige as chaves e BOT_CONFIRMO_RISCO no arquivo de ambiente).
      '';
    };

    horario = mkOption {
      type = types.str;
      default = "*-*-* 00:10:00 UTC";
      example = "*-*-* 00:10:00 UTC";
      description = ''
        Quando o timer dispara, no formato `OnCalendar` do systemd. O padrão é logo depois de a
        vela diária da Binance fechar (00:00 UTC). Confira com `systemd-analyze calendar "..."`.
      '';
    };

    arquivoAmbiente = mkOption {
      type = types.nullOr types.str;
      default = null;
      example = "/home/fulano/.config/tendencia-bot/ambiente";
      description = ''
        Arquivo com as variáveis de ambiente do BOT (chaves da Binance, BOT_CONFIRMO_RISCO...),
        no formato `CHAVE=valor`. Só o bot recebe: o painel, o agente e o serviço de consulta
        nunca. Se o arquivo não existir, o serviço roda mesmo assim — é o que permite o modo
        papel sem chave nenhuma.

        O tópico do ntfy NÃO mora mais aqui: ele tem arquivo próprio (`arquivoAvisos`).
      '';
    };

    arquivoAvisos = mkOption {
      type = types.nullOr types.str;
      default = null;
      example = "/home/fulano/.config/tendencia-bot/avisos";
      description = ''
        Arquivo com o tópico do ntfy, e SÓ com ele:

        ```
        NTFY_TOPICO=algo-comprido-e-inventado
        NTFY_URL=https://ntfy.sh
        ```

        Existe pra o agente poder mandar o relatório pro celular sem receber as chaves da
        Binance junto. Antes o agente carregava o `arquivoAmbiente` inteiro só por causa do
        `NTFY_TOPICO`; agora ele carrega este, que não tem segredo de exchange nenhum.

        Sem este arquivo o agente roda igual e o relatório simplesmente não vai pro celular.
        O bot (que avisa compra e venda) recebe os dois arquivos.
      '';
    };

    painel = {
      enable = mkEnableOption "o painel web local (somente leitura) da estratégia";

      porta = mkOption {
        type = types.port;
        default = 8765;
        description = ''
          Porta do painel web. Ele escuta SEMPRE em 127.0.0.1 (está travado no painel.py): pra
          ver do celular, faça um túnel SSH em vez de abrir a porta pra rede.
        '';
      };
    };

    agente = {
      enable = mkEnableOption ''
        o agente de IA ANALISTA: todo dia, depois da rodada do bot, ele lê as métricas e as
        manchetes, escreve um relatório curto no celular e registra uma opinião em "modo sombra"
        que NUNCA é executada. Ele não tem acesso a chave de API nem a nenhuma função que mande
        ordem. Precisa de um Ollama no ar (services.ollama); sem ele, o relatório sai só com as
        contas, sem IA'';

      horario = mkOption {
        type = types.str;
        default = "*-*-* 21:30:00";
        example = "*-*-* 21:30:00";
        description = ''
          Quando o agente roda, no formato `OnCalendar` do systemd. O padrão é 21:30 no fuso da
          MÁQUINA (sem sufixo de fuso, o systemd usa o horário local) — vinte minutos depois da
          rodada do bot, pra ele já ter o estado do dia gravado. Com a máquina no horário de
          Brasília, o bot roda às 00:10 UTC (= 21:10 local) e o agente às 21:30 local, no mesmo
          dia UTC. Em outro fuso, ajuste este valor ou use um horário com sufixo "UTC".
          Confira com `systemd-analyze calendar "..."`.
        '';
      };

      modelo = mkOption {
        type = types.str;
        default = "qwen3.5:4b";
        example = "qwen2.5:3b";
        description = ''
          Modelo que o Ollama deve usar (precisa estar baixado: `ollama pull <modelo>`).
          A comparação entre os candidatos está em pesquisa/agente/RESULTADO_MODELOS.md.
        '';
      };

      ollamaUrl = mkOption {
        type = types.str;
        default = "http://127.0.0.1:11434";
        description = ''
          Onde o Ollama escuta. Deixe em 127.0.0.1: um Ollama aberto pra rede é um jeito fácil
          de alguém de fora mandar o seu computador gerar o que quiser.
        '';
      };

      timeoutSegundos = mkOption {
        type = types.int;
        default = 900;
        description = ''
          Quanto esperar o modelo responder. Num i5 antigo sem AVX2 uma rodada leva minutos:
          por isso o padrão é folgado.
        '';
      };

      threads = mkOption {
        type = types.int;
        default = 4;
        description = "Quantos núcleos entregar ao modelo (o HEIMDALL tem 4).";
      };

      arquivoPerfil = mkOption {
        type = types.nullOr types.str;
        default = null;
        example = "/home/fulano/.config/tendencia-bot/perfil.md";
        description = ''
          Caminho do PERFIL DO INVESTIDOR: um texto seu com o objetivo, o prazo, a tolerância a
          risco e os princípios que você não quer quebrar. O serviço de consulta lê este arquivo
          e põe o conteúdo num bloco próprio do prompt, antes das métricas e das manchetes.

          SÓ o serviço de consulta recebe o caminho — o bot, o painel e o relatório não.

          O arquivo tem que ficar FORA de `diretorio` (há uma assertion cobrando isso): ele é
          pessoal e aquela pasta é um repositório git. Guarde em algo como
          `~/.config/tendencia-bot/perfil.md`, com `chmod 600`.

          Limites, todos tratados sem derrubar nada: arquivo inexistente, ilegível ou com mais de
          6.000 caracteres fazem a consulta seguir SEM perfil, com o motivo no log. O perfil nunca
          é cortado pela metade.

          O QUE NÃO PODE IR NELE: saldo, posição, estado do bot, média de 200 dias ou qualquer
          pista da decisão da regra. O cérebro não pode saber o que a regra decidiu — é disso que
          depende o placar do modo sombra valer alguma coisa.

          Editar o arquivo não exige reiniciar o serviço (ele relê quando a data de modificação
          muda), mas MUDA o `prompt_id` e recomeça a contagem do critério do freio.
        '';
      };
    };

    # ---------------------------------------------------------------- cérebro e braços
    ia = {
      nivel = mkOption {
        type = types.enum [ "desligado" "sombra" "freio" ];
        default = if cfg.agente.enable then "sombra" else "desligado";
        defaultText = lib.literalExpression ''"sombra" quando agente.enable, senão "desligado"'';
        example = "sombra";
        description = ''
          O que o bot faz com a opinião da IA, ANTES de decidir:

          `desligado` — nem pergunta. O bot é exatamente o de antes da IA existir.

          `sombra` — pergunta, grava a conversa em `agente/dados/consultas.jsonl` e IGNORA a
          resposta. A decisão final é sempre a da regra dos 200 dias. É o padrão quando o agente
          está ligado, e é assim que se junta histórico honesto pra, meses depois, saber se
          valeria a pena ouvir.

          `freio` — a única interferência permitida: um "comprar" da regra vira "esperar" quando
          a IA diz "esperar" com confiança acima de `freioConfiancaMinima`. Ela nunca cria compra
          nem venda. Está escrito e testado, mas este módulo AINDA NÃO ACEITA este nível: antes
          disso, o critério de pesquisa/agente/CRITERIO.md tem que ser atingido.
        '';
      };

      consultaPorta = mkOption {
        type = types.port;
        default = 8766;
        description = ''
          Porta do serviço de consulta. Ele escuta SEMPRE em 127.0.0.1 (travado no
          agente/servidor.py): pra perguntar de outra máquina, use túnel SSH ou VPN com o
          firewall liberando só o IP do bot nesta porta.
        '';
      };

      consultaUrl = mkOption {
        type = types.str;
        default = "http://127.0.0.1:${toString cfg.ia.consultaPorta}/consulta";
        defaultText = lib.literalExpression ''"http://127.0.0.1:''${consultaPorta}/consulta"'';
        example = "http://maquina-do-cerebro:8766/consulta";
        description = ''
          Onde o BOT vai perguntar. Na mesma máquina, o padrão serve. Com o bot numa máquina e o
          cérebro em outra, aponte pro endereço da máquina do cérebro.
        '';
      };

      consultaTimeoutSegundos = mkOption {
        type = types.int;
        default = 600;
        description = ''
          Quanto o bot espera por moeda. Num i5 antigo sem GPU uma resposta leva de 4 a 9
          minutos, então o padrão é folgado. O `TimeoutStartSec` do serviço do bot é calculado
          a partir daqui, com folga pras duas moedas.
        '';
      };

      consultaPastaDados = mkOption {
        type = types.str;
        default = "${cfg.diretorio}/agente/dados";
        defaultText = lib.literalExpression ''"''${diretorio}/agente/dados"'';
        description = ''
          Onde o serviço de consulta grava as manchetes do dia. É o ÚNICO caminho em que ele tem
          permissão de escrever: o estado do bot, o log e o csv das ordens ficam fora do
          `ReadWritePaths` dele. O módulo cria a pasta se não existir.
        '';
      };

      freioConfiancaMinima = mkOption {
        type = types.float;
        default = 0.8;
        description = ''
          Só vale no nível `freio`: a IA precisa dizer "esperar" com confiança ACIMA disto pra
          segurar uma compra da regra.
        '';
      };
    };
  };

  config = mkIf cfg.enable {
    assertions = [
      {
        # O perfil do investidor é pessoal e a pasta do bot é um repositório git. Juntar as duas
        # coisas é esperar que um `git add -A` distraído publique o arquivo.
        assertion = cfg.agente.arquivoPerfil == null
          || !(lib.hasPrefix (cfg.diretorio + "/") cfg.agente.arquivoPerfil
               || cfg.agente.arquivoPerfil == cfg.diretorio);
        message = ''
          services.tendencia-bot.agente.arquivoPerfil
          ("${toString cfg.agente.arquivoPerfil}") está dentro de
          services.tendencia-bot.diretorio ("${cfg.diretorio}").

          Aquela pasta é um repositório git, e o perfil do investidor é um arquivo pessoal: mais
          cedo ou mais tarde ele entraria num commit. Guarde fora dali, por exemplo em
          ~/.config/tendencia-bot/perfil.md com chmod 600.
        '';
      }
      {
        # O freio existe no código e nos testes, mas ainda não pode ser ligado em produção:
        # antes disso é preciso atingir o critério de pesquisa/agente/CRITERIO.md (6 meses de
        # consultas limpas, 5 casos de freio e a simulação não terminando pior que a regra pura).
        assertion = cfg.ia.nivel != "freio";
        message = ''
          services.tendencia-bot.ia.nivel = "freio" ainda não é aceito por este módulo.

          O freio (transformar um "comprar" da regra em "esperar" quando a IA diz esperar com
          confiança alta) está escrito e testado, mas desligado de propósito. Pra liberar, o
          critério escrito ANTES de ver os dados precisa ser atingido — leia
          pesquisa/agente/CRITERIO.md e rode `python -m agente avaliar`, que diz "critério
          atingido" ou "ainda não", e por quê.

          Por enquanto use "sombra" (pergunta, grava e ignora) ou "desligado".
        '';
      }
    ];

    # Não é erro: é o arranjo de duas máquinas (o bot aqui, o cérebro lá). Mas é o tipo de coisa
    # que também acontece por esquecimento, e aí o bot pergunta todo dia pra uma porta fechada.
    warnings = lib.optional (cfg.rodarBot && cfg.ia.nivel != "desligado" && !cfg.agente.enable) ''
      services.tendencia-bot.ia.nivel = "${cfg.ia.nivel}" com agente.enable = false: este
      computador não sobe o serviço de consulta. Confira que ia.consultaUrl
      ("${cfg.ia.consultaUrl}") aponta pra a máquina onde o agente roda. Se não houver ninguém
      escutando ali, o bot segue a regra dos 200 dias e registra o motivo em toda rodada — que é
      o comportamento certo, mas provavelmente não é o que você queria.
    '';

    systemd.services.tendencia-bot = mkIf cfg.rodarBot {
      description = "estratégia da média de 200 dias (${cfg.modo})";
      wants = [ "network-online.target" ];
      after = [ "network-online.target" ]
        ++ lib.optional cfg.agente.enable "tendencia-consulta.service";
      environment = {
        PYTHONUNBUFFERED = "1";
        TZ = "UTC";                                   # a vela diária da Binance fecha em UTC
        NIVEL_IA = cfg.ia.nivel;
        CONSULTA_URL = cfg.ia.consultaUrl;
        CONSULTA_TIMEOUT_S = toString cfg.ia.consultaTimeoutSegundos;
        FREIO_CONFIANCA_MIN = toString cfg.ia.freioConfiancaMinima;
      };
      serviceConfig = {
        Type = "oneshot";                             # roda, faz o que tem que fazer e sai
        User = cfg.user;
        Group = cfg.group;
        WorkingDirectory = cfg.diretorio;
        ExecStart = "${cfg.pacote}/bin/tendencia-bot ${cfg.modo}";
        # a rodada normal leva segundos; com a IA ligada ela espera UMA consulta POR MOEDA, e
        # no i5 do HEIMDALL cada uma leva minutos. Daí a conta: duas consultas + 300 s de folga
        # pro resto da rodada (velas, ordens, resumo).
        TimeoutStartSec =
          if cfg.ia.nivel == "desligado" then 600
          else 2 * cfg.ia.consultaTimeoutSegundos + 300;
        # o "-" na frente diz ao systemd pra não falhar se o arquivo não existir
        EnvironmentFile = map (a: "-${a}")
          (lib.filter (a: a != null) [ cfg.arquivoAmbiente cfg.arquivoAvisos ]);
        NoNewPrivileges = true;
        PrivateTmp = true;
        ProtectSystem = "strict";
        ProtectHome = "read-only";
        ReadWritePaths = [ cfg.diretorio ];
        ProtectKernelTunables = true;
        ProtectControlGroups = true;
        RestrictSUIDSGID = true;
        LockPersonality = true;
      };
    };

    systemd.timers.tendencia-bot = mkIf cfg.rodarBot {
      description = "dispara a estratégia da média de 200 dias em ${cfg.horario}";
      wantedBy = [ "timers.target" ];
      timerConfig = {
        OnCalendar = cfg.horario;
        Persistent = true;                            # PC desligado na hora? roda quando ligar
        RandomizedDelaySec = 120;                     # não bate na API no segundo exato
        Unit = "tendencia-bot.service";
      };
    };

    # ------------------------------------------------------------------ agente de IA (analista)
    systemd.services.tendencia-agente = mkIf cfg.agente.enable {
      description = "agente analista do bot da média de 200 dias (${cfg.modo})";
      wants = [ "network-online.target" ];
      after = [ "network-online.target" "tendencia-bot.service" ];
      environment = {
        PYTHONUNBUFFERED = "1";
        TZ = "UTC";
        AGENTE_MODELO = cfg.agente.modelo;
        OLLAMA_URL = cfg.agente.ollamaUrl;
        AGENTE_TIMEOUT_S = toString cfg.agente.timeoutSegundos;
        AGENTE_THREADS = toString cfg.agente.threads;
      };
      serviceConfig = {
        Type = "oneshot";
        User = cfg.user;
        Group = cfg.group;
        WorkingDirectory = cfg.diretorio;
        # SÓ o relatório. A opinião do dia saiu daqui: quem pergunta é o bot, na hora de
        # decidir (ver consulta_ia.py). Duas opiniões no mesmo dia, vindas de lugares
        # diferentes, estragariam o placar do `avaliar`.
        ExecStart = "${cfg.pacote}/bin/tendencia-agente relatorio --modo ${cfg.modo}";
        # o agente recebe SÓ o arquivo do ntfy (é por ele que o relatório chega no celular).
        # As chaves da Binance ficam no arquivoAmbiente, que nunca chega aqui.
        EnvironmentFile = lib.mkIf (cfg.arquivoAvisos != null) "-${cfg.arquivoAvisos}";
        TimeoutStartSec = cfg.agente.timeoutSegundos * 3;
        NoNewPrivileges = true;
        PrivateTmp = true;
        ProtectSystem = "strict";
        ProtectHome = "read-only";
        ReadWritePaths = [ cfg.diretorio ];
        ProtectKernelTunables = true;
        ProtectControlGroups = true;
        RestrictSUIDSGID = true;
        LockPersonality = true;
      };
    };

    systemd.timers.tendencia-agente = mkIf cfg.agente.enable {
      description = "dispara o agente analista em ${cfg.agente.horario}";
      wantedBy = [ "timers.target" ];
      timerConfig = {
        OnCalendar = cfg.agente.horario;
        Persistent = true;
        RandomizedDelaySec = 120;
        Unit = "tendencia-agente.service";
      };
    };

    # ------------------------------------------------------------------ cérebro (consulta)
    # Sobe junto com a máquina e fica de pé: é o bot que decide quando perguntar, e ele pergunta
    # na hora da rodada. O serviço NÃO recebe arquivo de ambiente nenhum — nem as chaves da
    # Binance, nem o tópico do ntfy — e a única pasta em que ele pode escrever é a das manchetes.
    systemd.tmpfiles.rules = lib.mkIf cfg.agente.enable [
      "d ${cfg.ia.consultaPastaDados} 0750 ${cfg.user} ${cfg.group} -"
    ];

    systemd.services.tendencia-consulta = mkIf cfg.agente.enable {
      description = "serviço de consulta do agente (o cérebro; 127.0.0.1:${toString cfg.ia.consultaPorta})";
      wantedBy = [ "multi-user.target" ];
      wants = [ "network-online.target" ];
      after = [ "network-online.target" "ollama.service" ];
      environment = {
        PYTHONUNBUFFERED = "1";
        TZ = "UTC";
        AGENTE_MODELO = cfg.agente.modelo;
        OLLAMA_URL = cfg.agente.ollamaUrl;
        AGENTE_TIMEOUT_S = toString cfg.agente.timeoutSegundos;
        AGENTE_THREADS = toString cfg.agente.threads;
        AGENTE_DADOS = cfg.ia.consultaPastaDados;
      } // lib.optionalAttrs (cfg.agente.arquivoPerfil != null) {
        AGENTE_PERFIL = cfg.agente.arquivoPerfil;     # só o cérebro recebe o perfil
      };
      serviceConfig = {
        Type = "simple";
        User = cfg.user;
        Group = cfg.group;
        WorkingDirectory = cfg.diretorio;
        # o serviço escuta só em 127.0.0.1 — isso está travado no agente/servidor.py
        ExecStart = "${cfg.pacote}/bin/tendencia-agente consulta "
          + "--porta ${toString cfg.ia.consultaPorta} "
          + "--dados ${cfg.ia.consultaPastaDados}";
        Restart = "always";
        RestartSec = 10;
        # de propósito SEM EnvironmentFile: o cérebro não vê chave nem tópico do ntfy
        NoNewPrivileges = true;
        PrivateTmp = true;
        ProtectSystem = "strict";
        ProtectHome = "read-only";
        ReadWritePaths = [ cfg.ia.consultaPastaDados ];   # só as manchetes do dia
        # a leitura do perfil, e só dela: o "-" na frente deixa o serviço subir mesmo antes de
        # o arquivo existir. Nada aqui afrouxa o resto — o ProtectSystem continua "strict" e a
        # única coisa que ele pode ESCREVER continua sendo a pasta das manchetes.
        ReadOnlyPaths = lib.optional (cfg.agente.arquivoPerfil != null)
          "-${cfg.agente.arquivoPerfil}";
        ProtectKernelTunables = true;
        ProtectControlGroups = true;
        RestrictSUIDSGID = true;
        LockPersonality = true;
      };
    };

    systemd.services.painel-bot = mkIf cfg.painel.enable {
      description = "painel web da estratégia da média de 200 dias (${cfg.modo}, somente leitura)";
      wantedBy = [ "multi-user.target" ];
      wants = [ "network-online.target" ];
      after = [ "network-online.target" ];
      environment.PYTHONUNBUFFERED = "1";
      serviceConfig = {
        Type = "simple";
        User = cfg.user;
        Group = cfg.group;
        WorkingDirectory = cfg.diretorio;
        # de propósito SEM EnvironmentFile: o painel não usa (nem deve ver) chave de API
        # o painel escuta só em 127.0.0.1 — isso está travado no painel.py, não é opção
        ExecStart = "${cfg.pacote}/bin/tendencia-painel ${cfg.modo} --porta ${toString cfg.painel.porta}";
        Restart = "always";
        RestartSec = 10;
        NoNewPrivileges = true;
        PrivateTmp = true;
        ProtectSystem = "strict";
        ProtectHome = "read-only";
        ReadOnlyPaths = [ cfg.diretorio ];            # o painel só lê
        ProtectKernelTunables = true;
        ProtectControlGroups = true;
        RestrictSUIDSGID = true;
        LockPersonality = true;
      };
    };
  };
}
