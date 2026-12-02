# Ambiente de desenvolvimento: o Python do bot + o Ollama (só CPU) pro agente de IA.
# O Ollama entra aqui só pra DESENVOLVER e testar; em produção quem o liga é o NixOS
# (services.ollama), não este projeto — veja MIGRAR.md.
{ pkgs ? import <nixpkgs> {} }:
pkgs.mkShell {
  packages = [
    (import ./nix/python-env.nix { inherit pkgs; })
    pkgs.ollama                 # modelo local; o agente fala com ele por HTTP em 127.0.0.1:11434
    pkgs.tmux
    pkgs.rsync
  ];
}
