# What each module does (the lab, 2026-11-29)

`modules_200_180.md`: the default economy (200 agents, job matching on), settled start, then 180 days, on seeds 11,
12 and 13, against the same economy with each module switched off (or, for modules off by default, on). Each cell is
the change against the baseline: the mean over the seeds, with the lowest and highest in brackets. Made with
`python scripts/module_impact.py 180 11 12 13` (about 20 minutes on 4 cores); the Lab tab runs the same comparison
on the current game.

## How to read it (the main results)

| Module switched off | What happens | Why |
|---|---|---|
| Commerce | GDP −92%, unemployment +63 pts, serious need +40 pts, 181 deaths | Without trade nobody can buy what they don't make |
| Industries & labour | GDP −100%, serious need +54 pts | Nothing is made; people live on starting stock |
| Government & central bank | GDP **+39%**, serious need **+21 pts**, **133 deaths**, labour share −43 pts, top 10% wealth −30 pts | The government's public works employ about 38% of labour; without them that labour goes to private firms (more output, more profit, more investment), but there is no safety net, and people who can't pay go without and die. A lesson in itself: GDP is not welfare |
| Investing / building | GDP −13%, unemployment +12 pts, investment to 0 | No new plant: the capital-goods industries and their workers have nothing to do |
| Specialization | GDP −19% | Workers learn on the job; without it they stay half as productive |
| Expiry | GDP −18% | Without perishing goods, less needs replacing (less production) |
| Selling surplus | GDP +14%, serious need +1.5 pts | Agents keep more stock to themselves: busier firms, slightly more hardship |
| Housing market | GDP +10%, labour share −8 pts | Homebuilding and rent drop out of the accounts |
| Banks, consumer credit, pricing, stockpiling, death, subsistence | small effects (within ±7% of GDP) | |
| Unmet needs hurt, depression, inheritance, shocks, firm accounts, personality | no effect in 180 days | In a healthy economy nobody's needs reach the level where penalties, depression or deaths start; random shocks are rare; firm accounts are bookkeeping |

Inflation expectations (off by default), switched on: GDP −8%, prices +2 pts.

Caveats: three seeds and 180 days; a module with no effect here may matter in a crisis (penalties, depression,
inheritance), which the lab can test by starting from a crisis setup.
