from .. import penalties
from ..rules import DEFAULT_RULES
from .base import Module


class NeedsDecay(Module):
    """Needs grow a little every step (agents get hungrier, more tired, ...).

    ``rates`` maps need name -> amount added per step. Sleep doesn't grow
    while the agent is resting (see Rest).
    """

    def __init__(self, rates=None):
        self.rates = {**DEFAULT_RULES.rates, **(rates or {})}

    def on_step(self, agent, world):
        rules = world.rules
        housing = rules.housing_enabled
        for need, rate in self.rates.items():
            if need == "sleep" and agent.sleeping:
                continue
            if need == "shelter" and housing:
                # A house meets shelter every day; the homeless' shelter grows fast (housing.py).
                if agent.home is not None:
                    agent.shelter = max(0.0, agent.shelter - rules.house_relief)
                    continue
                if rate > 0:
                    rate = max(rate, rules.homeless_shelter_rate)
            if need == "boredom" and rules.free_leisure_relief > 0:
                rate -= rules.free_leisure_relief                      # free leisure (rest, friends, walks)
            elif need == "health" and rules.health_recovery > 0 and all(
                    getattr(agent, n) < rules.seek_threshold for n in ("hunger", "thirst", "shelter")
                    if n in rules.consumer_needs or n == "shelter" and housing):
                rate = -rules.health_recovery                          # fed, watered and housed: the body heals
            grown = getattr(agent, need) + rate * (penalties.growth_factor(agent, need, rules) if rate > 0 else 1)
            setattr(agent, need, max(0.0, grown))
        if agent.recent_fun:                                # what it had lately fades over about a month
            fade = 1 - 1 / rules.month_steps
            agent.recent_fun = {g: u * fade for g, u in agent.recent_fun.items() if u * fade > 1e-3}
        # Unmet needs (penalties.py): slower walking, and days spent too sick to work.
        agent.speed_factor = penalties.speed_factor(agent, rules)
        if rules.need_penalties_enabled and "health" in rules.consumer_needs and agent.health >= penalties.CRITICAL:
            agent.critical_health_days += 1
        else:
            agent.critical_health_days = 0

    def to_dict(self):
        return {"rates": self.rates}
