# Serviço permanente do bot. Importe no configuration.nix:  imports = [ /home/SEU_USUARIO/cripto_bot/cripto-bot.nix ];
# Troque SEU_USUARIO e o modo (papel / demo / real) abaixo e rode: sudo nixos-rebuild switch
{ pkgs, ... }:
let
  usuario = "SEU_USUARIO";
  modo = "papel";
  pasta = "/home/${usuario}/cripto_bot";
  python = import ../nix/python-env.nix { inherit pkgs; };  # o env fica em ../nix/python-env.nix
in {
  systemd.services.cripto-bot = {
    description = "cripto_bot (${modo})";
    wantedBy = [ "multi-user.target" ];          # liga sozinho no boot
    wants = [ "network-online.target" ];
    after = [ "network-online.target" ];
    startLimitIntervalSec = 600;                 # se falhar 5x em 10 min, para de tentar
    startLimitBurst = 5;
    environment.PYTHONUNBUFFERED = "1";
    serviceConfig = {
      User = usuario;
      WorkingDirectory = pasta;
      EnvironmentFile = "-${pasta}/.env";        # chaves da Binance (opcional no modo papel)
      ExecStart = "${python}/bin/python trader.py ${modo}";
      KillSignal = "SIGINT";                     # parar = pausa limpa, posições ficam salvas
      TimeoutStopSec = 60;
      Restart = "on-failure";                    # caiu por erro? volta em 30s (PARAR não reinicia)
      RestartSec = 30;
      NoNewPrivileges = true;
      PrivateTmp = true;
    };
  };
}
