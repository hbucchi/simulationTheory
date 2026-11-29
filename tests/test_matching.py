"""Job search and matching: jobs last, separations and layoffs, job seekers find jobs at a rate that rises with
tightness, public jobs go through the same search."""
import unittest

from simulation import World
from simulation.labor import GOV_EMPLOYER, can_hire_public
from simulation.rules import GOODS, Rules
from tests.classic import CALM

EMPTY = {g: 0 for g in GOODS}


def world(**rules):
    return World(seed=1, rules=Rules.from_dict({"assets": EMPTY, "starting_banks": 0, "investing_enabled": False,
                                                "gov_policies": [], **rules}))


class MatchTests(unittest.TestCase):
    def setUp(self):
        self.w = world()
        self.lab = self.w.labor
        self.people = [self.w.create_agent(needs=CALM, money=0, inventory=EMPTY) for _ in range(200)]
        for p in self.people:
            p.offered = 1.0

    def stats(self, wanted=0.0):
        s = self.lab._empty_stats()
        s["wanted"] = wanted
        return s

    def test_on_the_first_day_everyone_starts_with_a_job_offer(self):
        found = self.lab.match_workers(self.w, self.people, self.stats())
        self.assertEqual(len(found), 200)

    def test_job_finding_rises_with_tightness_and_is_capped(self):
        self.lab.jobs_started = True
        rules = self.w.rules
        self.lab.last_vacancies = 0.0
        s = self.stats()
        self.assertEqual(self.lab.match_workers(self.w, self.people, s), set())   # no vacancies, no jobs
        self.assertEqual(s["job_finding_month"], 0.0)
        self.lab.last_vacancies = 50.0                                             # 1 vacancy per 4 seekers
        s = self.stats()
        self.lab.match_workers(self.w, self.people, s)
        self.assertAlmostEqual(s["tightness"], 0.25)
        self.assertAlmostEqual(s["job_finding_month"], rules.job_finding_month * 0.5)
        self.lab.last_vacancies = 1e6
        s = self.stats()
        self.lab.match_workers(self.w, self.people, s)
        self.assertEqual(s["job_finding_month"], rules.job_finding_max_month)

    def test_a_share_of_jobs_ends_each_month(self):
        self.lab.jobs_started = True
        self.lab.last_vacancies = 0.0
        boss = self.w.create_agent(needs=CALM, money=0, inventory=EMPTY)
        for p in self.people:
            p.employer_id = boss.id
        ended = 0
        for _ in range(self.w.rules.month_steps):
            s = self.stats()
            self.lab.match_workers(self.w, [p for p in self.people if p.employer_id is not None], s)
            ended += s["separations"]
        self.assertGreater(ended, 0)
        self.assertLess(ended, 200 * self.w.rules.job_separation_month * 3)       # about 2% a month


class GameTests(unittest.TestCase):
    def test_unemployment_comes_from_search_in_a_running_economy(self):
        w = World(seed=3, rules=Rules.from_dict({"agents": 60, "settle_days": 0}))
        w.spawn_random_agents()
        for _ in range(60):
            w.step()
        held = sum(1 for a in w.agents if a.employer_id is not None)
        self.assertGreater(held, 0)
        L = w.labor.stats
        for key in ("vacancies", "job_seekers", "tightness", "job_finding_month", "separations", "layoffs"):
            self.assertIn(key, L)

    def test_public_jobs_go_through_the_same_search(self):
        w = world()
        seeker, lucky, own, busy, idle = (w.create_agent(needs=CALM, money=0, inventory=EMPTY) for _ in range(5))
        own.employer_id = GOV_EMPLOYER
        busy.employer_id = idle.employer_id = 999
        matched, kept = {lucky}, {busy}
        self.assertFalse(can_hire_public(seeker, matched, kept))     # still searching
        self.assertTrue(can_hire_public(lucky, matched, kept))       # found a job today
        self.assertTrue(can_hire_public(own, matched, kept))         # a public worker
        self.assertFalse(can_hire_public(busy, matched, kept))       # working for its employer today
        self.assertTrue(can_hire_public(idle, matched, kept))        # its employer has no work today
        self.assertTrue(can_hire_public(seeker, None))               # (no matching: anyone)


if __name__ == "__main__":
    unittest.main()
