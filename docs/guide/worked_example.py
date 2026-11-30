"""The numbers behind the guide's worked price example: a settled default game (200 people, seed 11) on the day
players take over. Prints each good's cost build-up; copy the water line into EX in build_guide.py.

    python docs/guide/worked_example.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from simulation.rules import Rules
from simulation.world import World

rules = Rules()
rules.agents = 200
world = World(seed=11, rules=rules)
world.spawn_random_agents()
world.settle()
prices = world._dep_prices or world.current_prices()
posted = world.current_prices()
print(f"wage {world.labor.wage:.2f}   machinery {prices['machinery']:.2f}   construction {prices['construction']:.2f}")
for g in ("water", "grain", "food"):
    rate = world.depreciation_per_step(g) + world.government.effective_return(world.rules, g, planned=True)
    print(f"{g}: productivity {world.productivity_now[g]:.3f}, jobs/share {world.asset_jobs(g, 1.0):.3f}, "
          f"output/share {world.asset_output(g, 1.0):.3f}, labour/unit {world.labor.wage / world.productivity_now[g]:.2f}, "
          f"inputs {world.input_cost(g, prices):.2f}, build cost {world.build_cost_money(g, prices):.0f}, "
          f"wear + planned return {rate * 360:.4f}/year, capital/unit {world.capital_cost_per_unit(g, prices):.2f}, "
          f"markup {world.price_multiplier[g]:.3f}, inventory {world.stock_factor[g]:.3f}, price {posted[g]:.2f}")
