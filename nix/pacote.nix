# O pacote: os dois programas que rodam em produção, já com o Python certo embutido.
#
#   tendencia-bot ..... a regra dos 200 dias (tendencia_viva.py)
#   tendencia-painel .. o painel web só-leitura (painel.py)
#
# Os dois gravam/leem no diretório ATUAL (estado, log, csv), então quem chama escolhe a pasta de
# trabalho — é o que o módulo em nix/modulo.nix faz com o WorkingDirectory do systemd.
{ lib, stdenvNoCC, makeWrapper, python, fonte }:

stdenvNoCC.mkDerivation {
  pname = "tendencia-bot";
  version = "1.0.0";
  src = fonte;

  nativeBuildInputs = [ makeWrapper ];
  dontConfigure = true;
  dontBuild = true;

  installPhase = ''
    runHook preInstall

    mkdir -p $out/share/tendencia-bot $out/bin
    cp config.py sinal_tendencia.py avisos.py tendencia_viva.py painel.py \
       $out/share/tendencia-bot/

    # o Python põe a pasta do script no sys.path sozinho: os imports entre eles funcionam
    makeWrapper ${python}/bin/python $out/bin/tendencia-bot \
      --add-flags $out/share/tendencia-bot/tendencia_viva.py
    makeWrapper ${python}/bin/python $out/bin/tendencia-painel \
      --add-flags $out/share/tendencia-bot/painel.py

    runHook postInstall
  '';

  meta = {
    description = "Bot da regra dos 200 dias (média móvel de 200 dias em BTC e ETH) e seu painel web local";
    mainProgram = "tendencia-bot";
    license = lib.licenses.mit;
    platforms = lib.platforms.linux;
  };
}
