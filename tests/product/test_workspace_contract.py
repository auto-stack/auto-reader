"""Controlled gate mutations, not product acceptance results."""
import copy
import unittest

from workspace_contract import COHORT_FIELDS, REQUIRED_LEAVES, validate_report


class WorkspaceAdmission(unittest.TestCase):
    def setUp(self):
        self.cohort = {name: f'fixed-{name}' for name in COHORT_FIELDS}
        self.green = dict(profile='vue', cohort=self.cohort,
                          records=[dict(case=case, outcome='PASS', profile='vue')
                                   for case in sorted(REQUIRED_LEAVES)])

    def check_red_then_restored(self, mutate, finding):
        red = copy.deepcopy(self.green)
        mutate(red)
        ok, findings, _ = validate_report(red, self.cohort, 'vue')
        self.assertFalse(ok)
        self.assertIn(finding, {f[0] for f in findings})
        self.assertEqual(validate_report(self.green, self.cohort, 'vue'), (True, [], 0))

    def test_one_pass_per_root_is_insufficient(self):
        self.check_red_then_restored(
            lambda r: r.update(records=[dict(case=f'W-{n:02d}.fake-root-presence',
                                             outcome='PASS', profile='vue')
                                       for n in range(1, 13)]), 'missing')

    def test_missing_leaf(self):
        self.check_red_then_restored(lambda r: r['records'].pop(), 'missing')

    def test_duplicate_leaf(self):
        self.check_red_then_restored(lambda r: r['records'].append(r['records'][0]), 'duplicate')

    def test_zero_selection(self):
        self.check_red_then_restored(lambda r: r.update(records=[]), 'missing')

    def test_gap_not_run_environment_fail_and_unknown_are_red(self):
        for outcome, finding in [('GAP', 'GAP'), ('not_run', 'not_run'),
                                 ('environment_error', 'environment_error'),
                                 ('FAIL', 'FAIL'), ('skipped', 'invalid_outcome')]:
            with self.subTest(outcome=outcome):
                self.check_red_then_restored(
                    lambda r: r['records'][0].update(outcome=outcome), finding)

    def test_record_profile_mismatch(self):
        self.check_red_then_restored(
            lambda r: r['records'][0].update(profile='vm'), 'wrong_profile')

    def test_every_identity_dimension_matters(self):
        for name in COHORT_FIELDS:
            with self.subTest(name=name):
                self.check_red_then_restored(
                    lambda r: r['cohort'].update({name: 'another-build'}), 'wrong_cohort')

    def test_empty_expected_identity_cannot_bless_missing_evidence(self):
        for name in COHORT_FIELDS:
            expected = dict(self.cohort, **{name: ''})
            self.assertFalse(validate_report(self.green, expected, 'vue')[0])


if __name__ == '__main__':
    unittest.main()
