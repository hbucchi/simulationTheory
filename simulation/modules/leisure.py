from .. import economy
from .base import Module


class Leisure(Module):
    """Spending grows with wealth (personality module): every day an agent with money beyond its
    budget spends lavishness x rules.leisure_rate of that spare money on comfort goods (the
    rules.leisure_needs: entertainment and health by default), buying the good that gives the most
    relief per dollar from sellers within its trading radius, and enjoys it at once. Frugal agents
    (lavishness near 0) barely spend; lavish ones become big customers of the upper industries.
    """

    def on_step(self, agent, world):
        rules = world.rules
        lavish = agent.personality.get("lavishness", 0.0)
        if not rules.personality_enabled or lavish <= 0 or rules.leisure_rate <= 0 or not rules.commerce_enabled:
            return
        if economy.in_danger(agent, rules):
            return
        from .invest import budget_needed
        prices = world.current_prices()
        spare = economy.money_of(agent) - budget_needed(agent, prices, world)
        if spare <= rules.min_investment:
            return
        budget = spare * rules.leisure_rate * lavish * world.spend_factor()   # (saves more when real rates are high)
        radius = rules.trade_radius if rules.trade_radius > 0 else float("inf")
        for need in rules.leisure_needs:
            if need not in rules.consumer_needs or budget <= 0:
                continue
            # Goods by relief per dollar, best first, with the sellers within reach.
            options = []
            for g in rules.goods_for(need):
                price = prices.get(g, 0.0)
                if price <= 0 or rules.relief(g, need) <= 0:
                    continue
                sellers = [s for s in world.spare_table.get(g, {}) if s is not agent and s in world.alive
                           and agent.distance_to(s) <= radius]
                # (its own relief: a good it had a lot of lately pleases less, so it tries another)
                options.append((rules.relief(g, need) * economy.adaptation(agent, need, rules, g) / price,
                                g, price, sellers))
            if not options:
                continue
            options.sort(key=lambda o: -o[0])
            share = budget / len(rules.leisure_needs)
            for rank, (_, good, price, sellers) in enumerate(options):
                # Goods come in whole units: an allowance worth 0.3 of a unit buys one unit on 30% of
                # days, so spending matches the allowance on average (without this, anyone whose
                # allowance was below one unit's price never bought anything, and owners' profits
                # never came back as spending).
                wanted = share / price
                wanted = int(wanted) + (1 if world.rng.random() < wanted - int(wanted) else 0)
                if wanted <= 0:
                    break
                for seller in sorted(sellers, key=agent.distance_to):
                    units = min(wanted, economy.spare(seller, good, rules, world.scarcity))
                    if units <= 0:
                        continue
                    world.leisure_sale(agent, seller, good, units, price)
                    wanted -= units
                    share -= units * price
                    budget -= units * price
                    if wanted <= 0:
                        break
                if wanted <= 0:
                    break
                if rank == 0:
                    # The first choice was sold out: its makers should hear about it (a stock-out),
                    # then the rest of the allowance goes to the next best good on sale.
                    world.unmet(good, wanted)
