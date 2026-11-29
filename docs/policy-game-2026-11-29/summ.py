import json, sys
for t in sys.argv[1:]:
    r = json.load(open(f"log_{t}.json"))[-1]
    keys = ["month","deaths_this_month","real_output_month","cpi","inflation_3m_year","policy_rate_year","unemployment_ilo","wage","real_wage_days",
            "labour_lost_share","labour_share_income","in_need_core","approval","treasury","debt","bond_rate_year","tax_month","bank_loans","capacity_built_month","owners","smes"]
    print(t, {k: r[k] for k in keys}); print("   spent", r["spent_month"], "lf", r["labour_force"], "unfunded", r["unfunded"])
