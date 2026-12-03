# Módulo NixOS da regra dos 200 dias. Não tem usuário nem caminho /home escrito em lugar nenhum:
# tudo vem das opções abaixo.
#
#   services.tendencia-bot.enable = true;
#   services.tendencia-bot.user = "fulano";
#   services.tendencia-bot.diretorio = "/home/fulano/cripto_bot";
#   services.tendencia-bot.modo = "papel";            # papel | demo | real
#   services.tendencia-bot.horario = "*-*-* 00:10:00 UTC";
#   services.tendencia-bot.painel.enable = true;
#   services.tendencia-bot.agente.enable = true;      # o analista de IA, depois da rodada
#
# O serviço do bot é ONESHOT: o timer acorda ele uma vez por dia, ele decide, executa e sai.
# O painel é SÓ LEITURA e de propósito NÃO recebe o arquivo de ambiente com as chaves.
#
# O AGENTE é outro oneshot, disparado DEPOIS do bot: ele lê as métricas, pede um resumo ao
# modelo local e manda o relatório pro celular. Ele nunca manda ordem (veja agente/__init__.py).
# Este módulo NÃO liga o Ollama: quem faz isso é o `services.ollama` do NixOS, e ele tem que
# escutar só em 127.0.0.1. Sem Ollama no ar, o agente manda o relatório só com as contas.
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
    };
  };

  config = mkIf cfg.enable {
    systemd.services.tendencia-bot = {
      description = "estratégia da média de 200 dias (${cfg.modo})";
      wants = [ "network-online.target" ];
      after = [ "network-online.target" ];
      environment = {
        PYTHONUNBUFFERED = "1";
        TZ = "UTC";                                   # a vela diária da Binance fecha em UTC
      };
      serviceConfig = {
        Type = "oneshot";                             # roda, faz o que tem que fazer e sai
        User = cfg.user;
        Group = cfg.group;
        WorkingDirectory = cfg.diretorio;
        ExecStart = "${cfg.pacote}/bin/tendencia-bot ${cfg.modo}";
        TimeoutStartSec = 600;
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

    systemd.timers.tendencia-bot = {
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
        # relatório e opinião sombra, nesta ordem; o "-" deixa o segundo rodar mesmo se o
        # primeiro falhar, porque são independentes
        ExecStart = [
          "${cfg.pacote}/bin/tendencia-agente relatorio --modo ${cfg.modo}"
          "-${cfg.pacote}/bin/tendencia-agente sombra --modo ${cfg.modo}"
        ];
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
