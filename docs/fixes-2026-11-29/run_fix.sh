#!/bin/bash
# Re-test after the fixes: 2-year stability (3 seeds) and monetary transmission (rate fixed 0% vs 15%).
cd "$(dirname "$0")"
run() { python scen3.py "$1" "$2" "$3" "$4" > "f_$1.json"; }
run default_s11 11 720 '{}' &
run default_s12 12 720 '{}' &
run default_s13 13 720 '{}' &
run rate_0 11 540 '{"taylor_enabled":false,"gov_min_rate":0}' &
wait
run rate_15 11 540 '{"taylor_enabled":false,"gov_min_rate":0.000388}' &
wait
