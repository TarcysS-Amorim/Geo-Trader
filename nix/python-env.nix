# Python do bot com todas as dependências.
# O ccxt não existe no nixpkgs: ele é empacotado aqui direto do PyPI, com versão e hash fixos.
{ pkgs }:
let
  py = pkgs.python3Packages;
  ccxt = py.buildPythonPackage rec {
    pname = "ccxt";
    version = "4.5.92";
    format = "wheel";
    src = pkgs.fetchurl {
      url = "https://files.pythonhosted.org/packages/af/a7/a3716cb6e374dd06d2720a0ef2062c5c9190668416e9bacb2d30b9253823/ccxt-${version}-py3-none-any.whl";
      hash = "sha256-AExKkXZwDfbF1Pj3sv1GkXQwQLcKKBjHr+GtkwIeYtQ=";
    };
    dependencies = [ py.aiohttp py.aiodns py.certifi py.cryptography py.requests py.typing-extensions py.yarl ];
    # o ccxt exige versões exatas das bibliotecas; as do nixpkgs funcionam, então pulamos essa conferência
    dontCheckRuntimeDeps = true;
    pythonImportsCheck = [ "ccxt" "ccxt.pro" ];
  };
in
pkgs.python3.withPackages (p: [ ccxt p.pandas p.numpy p.requests ])
