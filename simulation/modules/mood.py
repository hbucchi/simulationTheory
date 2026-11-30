from .. import economy
from .base import Module


class Mood(Module):
    """Long boredom can make an agent depressed.

    Boredom at 1.00 for rules.depression_days days in a row makes it depressed (0 = at once): its
    movement and sleep recovery are multiplied by rules.depression_factor and it works less. It
    recovers once boredom drops below the seek threshold. (In real life about one adult in 20 has
    depression in a year; it takes lasting hardship, not one dull week.) Only attached when the
    rules enable depression.
    """

    def on_step(self, agent, world):
        rules = world.rules
        if agent.boredom >= economy.CRITICAL_LEVEL:
            agent.bored_days = getattr(agent, "bored_days", 0) + 1
        else:
            agent.bored_days = 0
        if not agent.depressed and agent.bored_days > rules.depression_days:
            agent.depressed = True
            world.log(f"{agent.name} became depressed (boredom 1.00 for {rules.depression_days} days): movement and "
                      f"sleep recovery x{rules.depression_factor:g}")
        elif agent.depressed and agent.boredom < rules.seek_threshold:
            agent.depressed = False
            world.log(f"{agent.name} recovered from depression")
