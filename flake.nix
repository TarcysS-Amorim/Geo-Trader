{
  description = "Bot da regra dos 200 dias (BTC e ETH) + painel web local";

  # nixpkgs FIXADO numa revisão: o que builda hoje builda igual daqui a um ano.
  # Pra atualizar de propósito: nix --extra-experimental-features 'nix-command flakes' flake update
  inputs.nixpkgs.url = "github:NixOS/nixpkgs/f1e5c356f35d07e7b71a6b5e6c9338e0b029e0c0";

  outputs = { self, nixpkgs }:
    let
      sistemas = [ "x86_64-linux" "aarch64-linux" ];
      porSistema = f: nixpkgs.lib.genAttrs sistemas (sistema: f nixpkgs.legacyPackages.${sistema});
    in
    {
      # ---------------------------------------------------------------- pacote
      packages = porSistema (pkgs: rec {
        tendencia-bot = pkgs.callPackage ./nix/pacote.nix {
          python = import ./nix/python-env.nix { inherit pkgs; };
          fonte = self;                       # a cópia do repositório que o flake enxerga
        };
        default = tendencia-bot;
      });

      # ---------------------------------------------------------------- nix develop / nix-shell
      # O shell.nix continua funcionando sozinho (nix-shell, sem flakes); aqui ele é reaproveitado.
      # É dele que vêm o Python do bot e o `ollama` (só CPU) que o agente de IA usa pra
      # desenvolver e testar. Em produção quem liga o Ollama é o NixOS (services.ollama), não
      # este flake: o módulo do bot nunca sobe modelo nenhum.
      devShells = porSistema (pkgs: {
        default = import ./shell.nix { inherit pkgs; };
      });

      # ---------------------------------------------------------------- módulo NixOS
      nixosModules.default = { ... }: {
        imports = [ ./nix/modulo.nix ];
        nixpkgs.overlays = [ self.overlays.default ];
      };
      nixosModules.tendencia-bot = self.nixosModules.default;

      overlays.default = final: _prev: {
        tendencia-bot = final.callPackage ./nix/pacote.nix {
          python = import ./nix/python-env.nix { pkgs = final; };
          fonte = self;
        };
      };

      # ---------------------------------------------------------------- nix flake check
      checks = porSistema (pkgs: {
        # 1) os testes do projeto, dentro do sandbox (são offline de propósito)
        testes = pkgs.runCommand "tendencia-bot-testes"
          {
            nativeBuildInputs = [ (import ./nix/python-env.nix { inherit pkgs; }) ];
          } ''
          cp -r ${self}/. fonte
          chmod -R u+w fonte
          cd fonte
          export HOME=$TMPDIR
          python -m unittest discover -s testes -t . -v 2>&1 | tee $TMPDIR/saida
          mkdir -p $out
          cp $TMPDIR/saida $out/saida-dos-testes.txt
        '';

        # 2) o módulo NixOS avalia e gera as units esperadas, sem usuário nem caminho fixo
        modulo = (nixpkgs.lib.nixosSystem {
          system = pkgs.stdenv.hostPlatform.system;
          modules = [
            self.nixosModules.default
            ({ ... }: {
              boot.loader.grub.enable = false;
              fileSystems."/" = { device = "/dev/null"; fsType = "ext4"; };
              system.stateVersion = "25.05";
              services.tendencia-bot = {
                enable = true;
                user = "fulano";
                diretorio = "/var/lib/tendencia-bot";
                modo = "papel";
                painel.enable = true;
                agente.enable = true;          # o analista de IA, com o timer das 21:30
              };
            })
          ];
        }).config.system.build.toplevel;
      });
    };
}
