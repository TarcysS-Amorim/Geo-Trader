{ pkgs ? import <nixpkgs> {} }:
pkgs.mkShell { packages = [ (import ./nix/python-env.nix { inherit pkgs; }) pkgs.tmux pkgs.rsync ]; }
