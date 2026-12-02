#!/usr/bin/env bash
# Bateria 3 (modo rompimento, 5 periodos). Um teste de cada vez, em sequencia.
#   nix-shell --run "bash resultados3/scripts/rodar.sh [nomes...]"
# Sem argumentos roda tudo; com argumentos roda so os testes pedidos.
cd "$(dirname "$0")/../.." || exit 1
RES=resultados3
ERROS="$RES/erros.txt"
[ -f "$ERROS" ] || : > "$ERROS"
MODO=rompimento

declare -A INI=( [P2022]=2022-01-01 [P2023]=2023-01-01 [P2024]=2024-01-01 [DEV]=2025-01-01 [VAL]=2026-01-01 )
declare -A FIM=( [P2022]=2022-12-31 [P2023]=2023-12-31 [P2024]=2024-12-31 [DEV]=2025-12-31 [VAL]=2026-11-28 )

TESTES=(base majors majors_mare base_taxa2)
SO=("$@")

for TESTE in "${TESTES[@]}"; do
  if [ ${#SO[@]} -gt 0 ]; then
    ACHOU=0; for q in "${SO[@]}"; do [ "$q" = "$TESTE" ] && ACHOU=1; done
    [ $ACHOU -eq 0 ] && continue
  fi
  PERIODOS=$(python - "$TESTE" <<'PY'
import sys; sys.path.insert(0, "resultados3/scripts")
from trocar import TESTES; print(" ".join(TESTES[sys.argv[1]][2]))
PY
)
  for PERIODO in $PERIODOS; do
    A=${INI[$PERIODO]}; B=${FIM[$PERIODO]}
    NOME="${TESTE}_${PERIODO}"
    DEST="$RES/$NOME"
    mkdir -p "$DEST"
    echo "=== [$(date '+%F %T')] $NOME (modo=$MODO $A a $B) ==="

    # 1) restaura o backup e aplica SO a troca desse teste, conferindo com script
    if ! python resultados3/scripts/trocar.py "$TESTE" > "$DEST/config_troca.txt" 2>&1; then
      cat "$DEST/config_troca.txt"
      { echo "$NOME: FALHA ao aplicar a troca do config -- teste pulado"; cat "$DEST/config_troca.txt"; } >> "$ERROS"
      python resultados3/scripts/trocar.py --restaurar >/dev/null 2>&1
      continue
    fi
    if ! python resultados3/scripts/conferir.py "$TESTE" >> "$DEST/config_troca.txt" 2>&1; then
      cat "$DEST/config_troca.txt"
      { echo "$NOME: FALHA na conferencia do config -- teste pulado"; cat "$DEST/config_troca.txt"; } >> "$ERROS"
      python resultados3/scripts/trocar.py --restaurar >/dev/null 2>&1
      continue
    fi
    cat "$DEST/config_troca.txt"
    diff config.py.base3 config.py > "$DEST/config_diff.txt" || true
    cp config.py "$DEST/config_usado.py"

    # 2) limpa saidas antigas pra nunca copiar resultado de outro teste
    rm -f "backtest_$MODO.csv" "treino_backtest_$MODO.txt"

    # 3) roda
    python -u backtest.py "$MODO" --inicio "$A" --fim "$B" > "$DEST/saida.txt" 2>&1
    CODIGO=$?
    echo "codigo de saida: $CODIGO" >> "$DEST/saida.txt"
    sed -n "/^\[$MODO\]/,\$p" "$DEST/saida.txt"
    [ $CODIGO -ne 0 ] && { echo "$NOME: backtest terminou com codigo $CODIGO"; tail -n 20 "$DEST/saida.txt"; } >> "$ERROS"

    # 4) guarda os artefatos
    if [ -f "backtest_$MODO.csv" ]; then cp "backtest_$MODO.csv" "$DEST/"; else echo "$NOME: backtest_$MODO.csv nao foi gerado" >> "$ERROS"; fi
    if [ -f "treino_backtest_$MODO.txt" ]; then cp "treino_backtest_$MODO.txt" "$DEST/"; else echo "$NOME: treino_backtest_$MODO.txt nao foi gerado (nenhuma operacao?)" >> "$ERROS"; fi
    echo "$NOME concluido em $(date '+%F %T')"
  done
done

python resultados3/scripts/trocar.py --restaurar
if diff config.py config.py.base3 >/dev/null; then echo "CONFIG IDENTICO AO ORIGINAL"; else echo "ATENCAO: config.py DIFERENTE do original"; fi
echo "=== BATERIA TERMINADA $(date '+%F %T') ==="
