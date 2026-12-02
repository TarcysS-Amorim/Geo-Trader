#!/usr/bin/env bash
# Roda a bateria de backtests, um de cada vez. Deve rodar DENTRO do nix-shell.
#   nix-shell --run "bash resultados/scripts/rodar.sh"
# Cada linha: nome_do_teste modo dias variante(base|<nome>)
cd "$(dirname "$0")/../.." || exit 1
RAIZ="$PWD"
ERROS="resultados/erros.txt"
[ -f "$ERROS" ] || : > "$ERROS"

TESTES=(
  "day_30 day 30 base"
  "day_90 day 90 base"
  "swing_180 swing 180 base"
  "swing_365 swing 365 base"
  "swing_730 swing 730 base"
  "suporte_180 suporte 180 base"
  "suporte_365 suporte 365 base"
  "suporte_730 suporte 730 base"
  "hold_1500 hold 1500 base"
  "swing_730_2degraus swing 730 swing_730_2degraus"
  "swing_730_tudo swing 730 swing_730_tudo"
  "suporte_730_conf2 suporte 730 suporte_730_conf2"
  "suporte_730_conf8 suporte 730 suporte_730_conf8"
  "suporte_730_tudo suporte 730 suporte_730_tudo"
)

SO=("$@")

for linha in "${TESTES[@]}"; do
  set -- $linha
  NOME=$1; MODO=$2; DIAS=$3; VAR=$4
  if [ ${#SO[@]} -gt 0 ]; then
    ACHOU=0
    for q in "${SO[@]}"; do [ "$q" = "$NOME" ] && ACHOU=1; done
    [ $ACHOU -eq 0 ] && continue
  fi
  DEST="resultados/$NOME"
  mkdir -p "$DEST"
  echo "=== [$(date '+%F %T')] $NOME (modo=$MODO dias=$DIAS variante=$VAR) ==="

  # 1) restaura o config original e aplica SO a troca desse teste
  if ! python resultados/scripts/trocar.py "$VAR" > "$DEST/config_troca.txt" 2>&1; then
    cat "$DEST/config_troca.txt"
    echo "$NOME: FALHA ao aplicar a troca do config -- teste pulado" >> "$ERROS"
    cat "$DEST/config_troca.txt" >> "$ERROS"
    python resultados/scripts/trocar.py --restaurar >/dev/null 2>&1
    continue
  fi
  cat "$DEST/config_troca.txt"
  diff config.py config.py.original > "$DEST/config_diff.txt" || true
  cp config.py "$DEST/config_usado.py"

  # 2) limpa saidas antigas pra nunca copiar resultado de outro teste
  rm -f "backtest_$MODO.csv" "treino_backtest_$MODO.txt"

  # 3) roda o backtest
  set +e
  python -u backtest.py "$MODO" "$DIAS" > "$DEST/saida.txt" 2>&1
  CODIGO=$?
  echo "codigo de saida: $CODIGO" >> "$DEST/saida.txt"
  tail -n 12 "$DEST/saida.txt"
  if [ $CODIGO -ne 0 ]; then
    echo "$NOME: backtest terminou com codigo $CODIGO" >> "$ERROS"
    tail -n 20 "$DEST/saida.txt" >> "$ERROS"
  fi

  # 4) guarda os artefatos
  [ -f "backtest_$MODO.csv" ] && cp "backtest_$MODO.csv" "$DEST/" || echo "$NOME: backtest_$MODO.csv nao foi gerado" >> "$ERROS"
  [ -f "treino_backtest_$MODO.txt" ] && cp "treino_backtest_$MODO.txt" "$DEST/" || echo "$NOME: treino_backtest_$MODO.txt nao foi gerado" >> "$ERROS"
  echo "$NOME concluido em $(date '+%F %T')"
done

# 5) restaura o config no fim
python resultados/scripts/trocar.py --restaurar
if diff config.py config.py.original; then echo "CONFIG IDENTICO AO ORIGINAL"; else echo "ATENCAO: config.py DIFERENTE do original"; fi
echo "=== BATERIA TERMINADA $(date '+%F %T') ==="
