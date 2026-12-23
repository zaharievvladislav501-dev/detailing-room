cd "$(dirname "$0")"; RES=$1; SPP=$2; shift 2
printf '%s\n' "$@" | xargs -P 2 -I{} sh -c "b/bin/python city.py {} $RES $SPP 2 2>&1 | grep -E '##|Error|line [0-9]'"
b/bin/python dn.py $(printf 'c_%s ' "$@") >/dev/null 2>&1; v/bin/python cpost.py "$@"
