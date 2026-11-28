#!/bin/bash
# Session-3 evidence runs (4 at a time). Output: s3_<name>.json
cd "$(dirname "$0")"
run() { python scen3.py "$1" "$2" "$3" "$4" > "s3_$1.json"; }
NOB='"savings_to_bonds":false'
CIRC='"surplus_public_works":1,"surplus_transfers":1'
run default 11 270 '{}' &
run bonds_off 11 270 "{$NOB}" &
run recirculate 11 270 "{$CIRC}" &
run bonds_off_s12 12 270 "{$NOB}" &
wait
# Monetary transmission: same economy (bonds off), Taylor rule off, rate fixed low vs high.
run rate_0 11 270 "{$NOB,\"taylor_enabled\":false,\"gov_min_rate\":0}" &
run rate_15 11 270 "{$NOB,\"taylor_enabled\":false,\"gov_min_rate\":0.000388}" &
# Fiscal multiplier: same economy, plus a cash transfer of 20,000 a month to the poorest 30%.
run fiscal_plus 11 270 "{$NOB,\"gov_policies\":[{\"name\":\"Food and water safety net\",\"kind\":\"cash\",\"audience\":\"cant_afford\",\"distribution\":\"neediest\",\"budget\":0},{\"kind\":\"cash\",\"audience\":\"low_income\",\"share\":0.3,\"budget\":20000}]}" &
run bonds_off_long 11 720 "{$NOB}" &
wait
