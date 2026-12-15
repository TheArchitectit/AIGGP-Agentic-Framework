"""Plan bindings in memory against disposable synthetic Git history only."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_corruption_reviews as fixtures
import review_controller as controller


class ReviewPlan(unittest.TestCase):
    def setUp(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1')
        isolated = patch.dict(os.environ, env, clear=True)
        isolated.start()
        self.addCleanup(isolated.stop)
        case = self.case = fixtures.CommitReviews()
        self.addCleanup(case.doCleanups)
        case.setUp()
        case.subject = 'github:review.invalid:1234'
        case.grant['subject_ref'] = case.subject
        case.provision([case.grant])
        self.now = datetime.now(timezone.utc).replace(microsecond=0)
        self.catalog = case.documents[fixtures.cr.CATALOG]
        # Never let the fixture's prebuilt binding stand in for the planner output.
        del case.documents[case.binding_path]
        self.event = controller.Run(case.subject, case.root, case.base, case.head)
        self.decision = controller.Decision(
            case.subject, case.base, case.head, sha256(self.catalog).hexdigest(),
            case.grant['exception_id'], case.grant['approving_authority'],
            self.now + timedelta(minutes=30),
        )

    def plan(self, **changes):
        inputs = dict(event=self.event, decision=self.decision, catalog=self.catalog,
                      now=self.now, lifetime=timedelta(minutes=5))
        return controller.plan(**{**inputs, **changes})

    def plan_catalog(self, catalog, **changes):
        # Pin the *new* bytes so rejection cannot be attributed to a stale digest.
        decision = replace(self.decision, catalog_sha256=sha256(catalog).hexdigest())
        return self.plan(decision=decision, catalog=catalog, **changes)

    def catalog_for(self, *records):
        return json.dumps({'api_version': fixtures.cr.CATALOG_TYPE, 'exceptions': records}).encode()

    # spec: scan-review-plan-01, scan-review-plan-02
    def test_in_memory_binding_requires_explicit_review_and_fails_after_revocation(self):
        case = self.case
        result = self.plan()
        self.assertIsInstance(result.binding, bytes)
        self.assertEqual(result.binding_name, case.binding_path.name)
        case.documents[case.binding_path] = result.binding
        code, output = case.scan(reviewed=False)
        self.assertEqual(code, 1, output)
        self.assertIn('example.txt:1: substitution flip', output)
        self.assertNotIn('EXCEPTION-ADVISORY', output)
        code, output = case.scan()
        self.assertEqual(code, 0, output)
        self.assertIn('VIOLATED EXCEPTION-ADVISORY example.txt:1', output)
        self.assertIn(self.decision.exception_id, output)
        revoked = self.catalog_for()
        case.documents[fixtures.cr.CATALOG] = revoked
        code, output = case.scan()
        self.assertEqual(code, 2, output)
        self.assertNotIn('EXCEPTION-ADVISORY', output)
        with self.assertRaises(ValueError):
            self.plan_catalog(revoked)

    def test_no_checkout_or_document_changes_on_success_or_failure(self):
        def snapshot():
            return {p: p.read_bytes() if p.is_file() else None
                    for p in self.case.root.parent.rglob('*')}

        before = snapshot()
        documents = self.case.documents.copy()
        with patch.object(fixtures.cr, 'read_protected', side_effect=AssertionError('protected read')):
            self.plan()
            self.assertEqual(snapshot(), before)
            with self.assertRaises(ValueError):
                self.plan_catalog(self.catalog_for())
            self.assertEqual(snapshot(), before)
        self.assertEqual(self.case.documents, documents)

    # spec: scan-review-plan-01
    def test_decision_must_match_event_raw_digest_grant_and_authority(self):
        for key, value in (
            ('subject_ref', 'github:github.com:999'), ('base', 'a' * 40), ('head', 'b' * 40),
            ('catalog_sha256', '0' * 64), ('exception_id', 'other-001'),
            ('approved_by', 'another-controller'),
        ):
            with self.subTest(field=key), self.assertRaises(ValueError):
                self.plan(decision=replace(self.decision, **{key: value}))
        with self.assertRaises(ValueError):
            self.plan(catalog=self.catalog + b' ')
        with self.assertRaises(ValueError):
            self.plan_catalog(self.catalog_for(dict(self.case.grant, subject_ref='github:github.com:999')))

    def test_real_subject_rejected_even_when_every_input_agrees(self):
        subject = 'github:github.com:1234'
        catalog = self.catalog_for(dict(self.case.grant, subject_ref=subject))
        decision = replace(self.decision, subject_ref=subject, catalog_sha256=sha256(catalog).hexdigest())
        with self.assertRaises(ValueError):
            self.plan(event=replace(self.event, subject_ref=subject), decision=decision, catalog=catalog)

    def test_additional_grant_and_self_approval_rejected(self):
        extra = dict(self.case.grant, exception_id='extra', subject_ref='github:other.invalid:77')
        with self.assertRaises(ValueError):
            self.plan_catalog(self.catalog_for(self.case.grant, extra))
        with self.assertRaises(ValueError):
            self.plan_catalog(self.catalog_for(dict(self.case.grant, owner=self.decision.approved_by)))

    def test_short_commit_ids_rejected_even_when_decision_agrees(self):
        for field in ('base', 'head'):
            short = {field: getattr(self.event, field)[:12]}
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.plan(event=replace(self.event, **short), decision=replace(self.decision, **short))

    def test_checkout_head_drift_rejects_previously_valid_event(self):
        self.plan()
        self.case.git('commit', '--allow-empty', '-qm', 'advance checkout')
        with self.assertRaises(ValueError):
            self.plan()

    def test_unrelated_path_in_same_range_blocks_planning(self):
        case = self.case
        (case.root / 'second.txt').write_text('ordinary addition\n')
        case.git('add', 'second.txt')
        case.git('commit', '-qm', 'unrelated addition')
        head = case.git('rev-parse', 'HEAD')
        with self.assertRaisesRegex(ValueError, 'only the reviewed path'):
            self.plan(event=replace(self.event, head=head), decision=replace(self.decision, head=head))

    def test_matching_label_and_decision_cannot_authorize_arbitrary_bytes(self):
        case = self.case
        (case.root / case.path).write_text('another synthetic payload, not the approved fixture\n')
        case.git('commit', '-qam', 'different payload')
        head = case.git('rev-parse', 'HEAD')
        blob = case.git('rev-parse', head + ':' + case.path)
        fp = case.grant['finding_fingerprint']
        kind, old, _, line = fp['violation_key'].split(':')
        changed = dict(fp, violation_key=':'.join((kind, old, blob, line)))
        catalog = self.catalog_for(dict(case.grant, finding_fingerprint=changed))
        decision = replace(self.decision, head=head, catalog_sha256=sha256(catalog).hexdigest())
        with self.assertRaisesRegex(ValueError, 'not a synthetic fixture blob'):
            self.plan(event=replace(self.event, head=head), decision=decision, catalog=catalog)

    def test_exact_ordered_blobs_and_detected_line_required(self):
        grant = self.case.grant
        fp = grant['finding_fingerprint']
        kind, old, new, line = fp['violation_key'].split(':')
        for before, after, number in (
            (new, old, line), ('a' * 40, new, line), (old, 'b' * 40, line), (old, new, '2'),
        ):
            key = ':'.join((kind, before, after, number))
            changed = dict(grant, finding_fingerprint=dict(fp, violation_key=key))
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.plan_catalog(self.catalog_for(changed))

    def test_duplicate_catalog_and_nested_keys_rejected_even_if_identical(self):
        for field in ('api_version', 'exception_id', 'violation_key'):
            obj = json.loads(self.catalog)
            if field != 'api_version':
                obj = obj['exceptions'][0]
            if field == 'violation_key':
                obj = obj['finding_fingerprint']
            entry = json.dumps({field: obj[field]})[1:-1].encode()
            self.assertEqual(self.catalog.count(entry), 1)
            duplicate = self.catalog.replace(entry, entry + b',' + entry)
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.plan_catalog(duplicate)

    # spec: scan-review-plan-02
    def test_expiry_uses_earliest_limit_including_lifetime_boundaries(self):
        for seconds, decision, grant in ((1, 60, 90), (900, 901, 902), (90, 30, 60), (90, 60, 30)):
            with self.subTest(lifetime=seconds, decision=decision, grant=grant):
                end = self.now + timedelta(seconds=grant)
                record = dict(self.case.grant, expires_at=end.isoformat().replace('+00:00', 'Z'))
                catalog = self.catalog_for(record)
                approval = replace(self.decision, expires_at=self.now + timedelta(seconds=decision),
                                   catalog_sha256=sha256(catalog).hexdigest())
                result = self.plan(catalog=catalog, decision=approval, lifetime=timedelta(seconds=seconds))
                binding = json.loads(result.binding)
                self.assertEqual(datetime.fromisoformat(binding['issued_at'].replace('Z', '+00:00')), self.now)
                expiry = datetime.fromisoformat(binding['expires_at'].replace('Z', '+00:00'))
                self.assertEqual(expiry, self.now + timedelta(seconds=min(seconds, decision, grant)))

    def test_invalid_lifetime_naive_clock_and_expired_inputs(self):
        for seconds in (-1, 0, 0.5, 901):
            with self.subTest(seconds=seconds), self.assertRaises(ValueError):
                self.plan(lifetime=timedelta(seconds=seconds))
        with self.assertRaises(ValueError):
            self.plan(now=self.now.replace(tzinfo=None))
        for end in (self.now, self.now - timedelta(seconds=1)):
            with self.subTest(decision=end), self.assertRaises(ValueError):
                self.plan(decision=replace(self.decision, expires_at=end))
            expired = dict(self.case.grant, expires_at=end.isoformat().replace('+00:00', 'Z'))
            with self.subTest(grant=end), self.assertRaises(ValueError):
                self.plan_catalog(self.catalog_for(expired))


if __name__ == '__main__':
    unittest.main()
