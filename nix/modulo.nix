# Módulo NixOS da regra dos 200 dias. Não tem usuário nem caminho /home escrito em lugar nenhum:
# tudo vem das opções abaixo.
#
#   services.tendencia-bot.enable = true;
#   services.tendencia-bot.user = "fulano";
#   services.tendencia-bot.diretorio = "/home/fulano/cripto_bot";
#   services.tendencia-bot.modo = "papel";            # papel | demo | real
#   services.tendencia-bot.horario = "*-*-* 00:10:00 UTC";
#   services.tendencia-bot.painel.enable = true;
#
# O serviço do bot é ONESHOT: o timer acorda ele uma vez por dia, ele decide, executa e sai.
# O painel é SÓ LEITURA e de propósito NÃO recebe o arquivo de ambiente com as chaves.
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
        Arquivo com as variáveis de ambiente (chaves da Binance, NTFY_TOPICO...), no formato
        `CHAVE=valor`. Só o bot recebe; o painel nunca. Se o arquivo não existir, o serviço roda
        mesmo assim — é o que permite o modo papel sem chave nenhuma.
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
        EnvironmentFile = lib.mkIf (cfg.arquivoAmbiente != null) "-${cfg.arquivoAmbiente}";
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
