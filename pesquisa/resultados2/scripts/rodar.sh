#!/usr/bin/env bash
# Bateria DEV/VAL, um teste de cada vez. Roda DENTRO do nix-shell:
#   nix-shell --run "bash resultados2/scripts/rodar.sh [nomes...]"
# Sem argumentos roda tudo; com argumentos roda só os <teste>_DEV/<teste>_VAL pedidos.
cd "$(dirname "$0")/../.." || exit 1
ERROS="resultados2/erros.txt"
[ -f "$ERROS" ] || : > "$ERROS"

DEV_INI=2025-01-01; DEV_FIM=2025-12-31
VAL_INI=2026-01-01; VAL_FIM=2026-11-28     # VAL vai até ontem

TESTES=(swing swing_mare suporte suporte_mare romp20 romp20_mare romp55 romp55_mare romp20_conf_mare)
SO=("$@")

for TESTE in "${TESTES[@]}"; do
  if [ ${#SO[@]} -gt 0 ]; then
    ACHOU=0; for q in "${SO[@]}"; do [ "$q" = "$TESTE" ] && ACHOU=1; done
    [ $ACHOU -eq 0 ] && continue
  fi
  MODO=$(python - "$TESTE" <<'PY'
import sys; sys.path.insert(0, "resultados2/scripts")
from trocar import TESTES; print(TESTES[sys.argv[1]][0])
PY
)
  for PERIODO in DEV VAL; do
    if [ "$PERIODO" = DEV ]; then INI=$DEV_INI; FIM=$DEV_FIM; else INI=$VAL_INI; FIM=$VAL_FIM; fi
    NOME="${TESTE}_${PERIODO}"
    DEST="resultados2/$NOME"
    mkdir -p "$DEST"
    echo "=== [$(date '+%F %T')] $NOME (modo=$MODO $INI a $FIM) ==="

    # 1) restaura o original e aplica SÓ a troca desse teste
    if ! python resultados2/scripts/trocar.py "$TESTE" > "$DEST/config_troca.txt" 2>&1; then
      cat "$DEST/config_troca.txt"
      { echo "$NOME: FALHA ao aplicar a troca do config -- teste pulado"; cat "$DEST/config_troca.txt"; } >> "$ERROS"
      python resultados2/scripts/trocar.py --restaurar >/dev/null 2>&1
      continue
    fi
    cat "$DEST/config_troca.txt"
    diff config.py config.py.original > "$DEST/config_diff.txt" || true
    cp config.py "$DEST/config_usado.py"

    # 2) limpa saídas antigas pra nunca copiar resultado de outro teste
    rm -f "backtest_$MODO.csv" "treino_backtest_$MODO.txt"

    # 3) roda
    python -u backtest.py "$MODO" --inicio "$INI" --fim "$FIM" > "$DEST/saida.txt" 2>&1
    CODIGO=$?
    echo "codigo de saida: $CODIGO" >> "$DEST/saida.txt"
    sed -n "/^\[$MODO\]/,\$p" "$DEST/saida.txt"
    [ $CODIGO -ne 0 ] && { echo "$NOME: backtest terminou com codigo $CODIGO"; tail -n 20 "$DEST/saida.txt"; } >> "$ERROS"

    # 4) guarda os artefatos
    if [ -f "backtest_$MODO.csv" ]; then cp "backtest_$MODO.csv" "$DEST/"; else echo "$NOME: backtest_$MODO.csv nao foi gerado" >> "$ERROS"; fi
    if [ -f "treino_backtest_$MODO.txt" ]; then cp "treino_backtest_$MODO.txt" "$DEST/"; else echo "$NOME: treino_backtest_$MODO.txt nao foi gerado" >> "$ERROS"; fi
    echo "$NOME concluido em $(date '+%F %T')"
  done
done

python resultados2/scripts/trocar.py --restaurar
if diff config.py config.py.original; then echo "CONFIG IDENTICO AO ORIGINAL"; else echo "ATENCAO: config.py DIFERENTE do original"; fi
echo "=== BATERIA TERMINADA $(date '+%F %T') ==="
