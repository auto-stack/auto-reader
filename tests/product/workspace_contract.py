"""Required observable legs for READER-009; root presence is never acceptance.

This module admits results, not screenshots or unverified declarations. The
producers must perform the real UI actions and independent readbacks described
by the Plan. A synthetic green input only tests the admission gate itself.
"""
from collections import Counter


PROFILES = frozenset({'vue', 'vm'})
OUTCOMES = frozenset({'PASS', 'FAIL', 'GAP', 'not_run', 'environment_error'})

LEGS = {
    'W-01': ('reference-identity', 'reference-isolation', 'reference-offline'),
    'W-02': (
        'backend', 'import-txt', 'original-path-label', 'managed-bytes',
        'legacy-text-epub-refused', 'import-epub-path', 'epub-bytes-identity',
        'duplicate-refused', 'malformed-refused', 'named-refusals', 'queue-per-book',
        'picker-mixed-batch', 'picker-duplicate-bad', 'picker-cancel',
        'inflight-cancel', 'small-batch-budget', 'binary-transport-suite',
    ),
    'W-03': (
        'epub-cover-extracted', 'cover-bytes', 'user-cover-bytes', 'cover-refusals',
        'metadata-override', 'override-clear-cover-clear', 'source-untouched',
        'picker-png', 'picker-jpeg', 'picker-webp', 'picker-cancel',
        'metadata-edit-cancel', 'metadata-save-restart', 'cover-write-recovery',
    ),
    'W-04': (
        'valid-1000-fixture', 'grid-full-library', 'list-full-library',
        'query-full-oracle', 'natural-title-asc', 'natural-title-desc',
        'added-asc', 'added-desc', 'recent-asc', 'recent-desc',
        'combined-filter', 'stable-same-title', 'page-boundaries',
        'cold-load-budget', 'warm-query-budget', 'warm-sort-budget',
        'warm-filter-budget', 'empty-library', 'no-match', 'load-error',
    ),
    'W-05': ('group-create-rename', 'group-delete-keeps-books', 'tags-state',
             'membership', 'restart-identities'),
    'W-06': ('select-filtered-all-pages', 'batch-group', 'batch-tag',
             'batch-status', 'batch-remove-restore', 'batch-cancel',
             'batch-failure-recovery'),
    'W-07': ('real-selection-save', 'edit-revisit', 'delete-revisit',
             'save-reselect', 'return-library-preserves-state'),
    'W-08': ('wide-keyboard-focus', 'narrow-keyboard-focus', 'ime-composition',
             'system-accessibility', 'wide-geometry', 'narrow-geometry'),
    'W-09': ('host-family-mode-roundtrip', 'solarized-light',
             'reading-shell-theme-independent', 'theme-restart'),
    'W-10': ('corrupt-named-refusal', 'empty-file-named', 'recovery-after-fix',
              'unknown-version-preserved', 'write-failure-preserved',
              'cache-loss-rebuild', 'original-annotation-identities'),
    'W-11': tuple(f'S{s:02d}-{width}-{mode}' for s in range(1, 13)
                  for width in ('wide', 'narrow') for mode in ('light', 'dark')),
    'W-12': ('old-reader-gate', 'epub-gate', 'theme-gate', 'new-workspace-gate',
              'occupied-port', 'missing-case-red-restore',
              'duplicate-case-red-restore', 'wrong-cohort-red-restore',
              'data-mutation-red-restore', 'full-required-set'),
}
REQUIRED_LEAVES = frozenset(f'{root}.{leg}' for root, legs in LEGS.items() for leg in legs)

# A result from another executable, engine, reference or dependency group cannot
# close a leg merely because the Reader commit happens to be unchanged.
COHORT_FIELDS = frozenset({
    'reader_source', 'auto_sha256', 'ui_tool_sha256', 'dependencies',
    'engine_identity', 'reference_identity', 'verification_config',
})


def validate_cases(records, profile):
    """Return (ok, findings, not_run_count), with exact, unique required leaves."""
    findings = []
    if profile not in PROFILES:
        findings.append(('profile', str(profile), 'expected vue or vm'))
    counts = Counter(r.get('case') for r in records)
    for case in sorted(REQUIRED_LEAVES - counts.keys()):
        findings.append(('missing', case, 'required observable leg absent'))
    for case, count in counts.items():
        if case not in REQUIRED_LEAVES:
            findings.append(('undeclared', str(case), 'not in required leaf manifest'))
        if count != 1:
            findings.append(('duplicate', str(case), str(count)))
    not_run = 0
    for r in records:
        outcome = r.get('outcome')
        if outcome == 'not_run':
            not_run += 1
        if outcome not in OUTCOMES:
            findings.append(('invalid_outcome', str(r.get('case')), str(outcome)))
        elif outcome != 'PASS':
            findings.append((outcome, str(r.get('case')), str(r.get('detail', ''))[:240]))
        if r.get('profile') != profile:
            findings.append(('wrong_profile', str(r.get('case')), str(r.get('profile'))))
    return not findings, findings, not_run


def validate_report(report, expected_cohort, profile):
    """Validate a complete report against independently resolved current identity."""
    records = report.get('records', [])
    ok, findings, not_run = validate_cases(records, profile)
    if report.get('profile') != profile:
        findings.append(('wrong_profile', 'report', str(report.get('profile'))))
    for name in sorted(COHORT_FIELDS):
        expected = expected_cohort.get(name)
        actual = report.get('cohort', {}).get(name)
        if not expected or actual != expected:
            findings.append(('wrong_cohort', name, 'missing or unequal current identity'))
    if set(report.get('cohort', {})) != COHORT_FIELDS:
        findings.append(('cohort_shape', 'report', 'unexpected or missing identity fields'))
    return not findings, findings, not_run
