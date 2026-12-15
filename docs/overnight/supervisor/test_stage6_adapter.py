"""Adversarial allocation fixtures independent of the mapper."""

from copy import deepcopy
from types import SimpleNamespace
import unittest

from stage6_validator import check_allocation


class ConcreteAllocationTests(unittest.TestCase):
    def setUp(self):
        self.problem = SimpleNamespace(edges=[(0, 2, 0), (1, 3, 0)])
        self.mapping = {0: (0, 0), 1: (0, 1), 2: (0, 3), 3: (0, 4)}
        self.witness = {
            "ii": 5, "horizon": 5, "register_count": 4,
            "folded_mapping": {str(n): [pe, t, 0] for n, (pe, t) in self.mapping.items()},
            "allocation": {
                "model": "M_abstract", "status": "PROVEN_FEASIBLE", "proven_feasible": True,
                "allocation": {"0": {"0": 0, "1": 1}},
                "graphs": {"0": {"0": [1], "1": [0]}},
                "live_ranges": {"0": {"0": [0, 3], "1": [1, 4]}},
                "outregs": {"0": 0, "1": 1, "2": -1, "3": -1},
                "assignments": [{"edge": [0, 2, 0], "type": "IR", "pe": 0, "register": 0},
                                {"edge": [1, 3, 0], "type": "IR", "pe": 0, "register": 1}],
            },
        }

    def check(self, witness):
        return check_allocation(self.problem, witness, self.mapping, 5, 4)

    def test_concrete_witness_checks_two_interfering_ir_producers(self):
        self.assertEqual(self.check(self.witness), {"checked_ir_producers": 2, "checked_edge_channels": 2})

    def test_wrong_color_missing_writer_wrong_channel_and_stale_fold_reject(self):
        for operation, expected in (
            (lambda w: w["allocation"]["allocation"]["0"].update({"1": 0}), "overlapping lifetime"),
            (lambda w: w["allocation"]["allocation"]["0"].update({"1": 999}), "register index"),
            (lambda w: w["allocation"]["allocation"]["0"].pop("1"), "producer allocation"),
            (lambda w: w["allocation"]["assignments"][1].update(register=2), "edge-channel assignment"),
            (lambda w: w["folded_mapping"]["0"].__setitem__(1, 4), "folded witness"),
            (lambda w: w["allocation"]["graphs"]["0"].update({"0": []}), "interference evidence"),
        ):
            with self.subTest(expected=expected):
                mutated = deepcopy(self.witness)
                operation(mutated)
                with self.assertRaisesRegex(ValueError, expected):
                    self.check(mutated)


if __name__ == "__main__":
    unittest.main()
