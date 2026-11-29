#!/bin/bash
# Calibration test: saving elasticity 1 and slower inventory price moves (1%/day), 540 days.
cd "$(dirname "$0")"
run() { python scen3.py "$1" "$2" "$3" "$4" > "t_$1.json"; }
T='"interest_saving_elasticity":1,"stock_adjust_speed":0.01'
run s11 11 540 "{$T}" &
run s13 13 720 "{$T}" &
run r0 11 540 "{$T,\"taylor_enabled\":false,\"gov_min_rate\":0}" &
run r15 11 540 "{$T,\"taylor_enabled\":false,\"gov_min_rate\":0.000388}" &
wait
