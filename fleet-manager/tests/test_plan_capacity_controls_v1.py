"""Task 3.1 controls for caller-supplied capacity summaries."""
import dataclasses
import unittest

import test_plan_apply_v1 as fixtures
from fleet_manager.plan import CapacityImpact


class TestPlanCapacityControls(unittest.TestCase):
    def test_capacity_values_and_change_order_are_immutable_and_typed(self):
        change = (fixtures._assign_change(),)
        for values in ((True, 1), (-1, 1), (1, False), (1, -1)):
            with self.subTest(values=values), self.assertRaises(fixtures.PlanError):
                CapacityImpact(host_id="ci-host-a", before_free=values[0], after_free=values[1])
        with self.assertRaises(fixtures.PlanError):
            fixtures.Plan(plan_id=fixtures.plan_id_for(1, change), base_revision=1, changes=list(change),
                   impacts=(), resulting_revision=2)
        with self.assertRaises(fixtures.PlanError):
            fixtures.Plan(plan_id=fixtures.plan_id_for(1, change), base_revision=1, changes=change,
                   impacts=(object(),), resulting_revision=2)
        with self.assertRaises(fixtures.ApplyError):
            fixtures.IdempotencyLedger(capacity_receipts=[])
        with self.assertRaisesRegex(fixtures.PlanError, "change 0 is not a Change"):
            fixtures.build_plan(fixtures._state(), [object()])

    def test_planner_edit_and_direct_document_are_not_authoritative(self):
        plan = fixtures.build_plan(fixtures._state(), [fixtures._assign_change()])
        forged = dataclasses.replace(
            plan,
            impacts=(CapacityImpact(host_id="ci-host-a", before_free=20, after_free=19),),
        )
        self.assertEqual(forged.document(), plan.document())
        with self.assertRaises(fixtures.PlanError):
            plan.document(state=fixtures._assign(fixtures._state()))
        change = (fixtures._assign_change(),)
        direct = fixtures.Plan(
            plan_id=fixtures.plan_id_for(1, change), base_revision=1, changes=change,
            impacts=(CapacityImpact(host_id="ci-host-a", before_free=20, after_free=19),),
            resulting_revision=2,
        )
        with self.assertRaises(fixtures.PlanError):
            direct.document()

    def test_apply_recomputes_missing_and_refuses_wrong_reordered_inconsistent(self):
        state = fixtures._state(
            hosts=[
                fixtures._host_doc(),
                fixtures._host_doc(host_id="ucs04", labels={"host": "ucs04"}),
            ]
        )

        def change(assignment_id, host_id):
            return fixtures.Change(
                kind=fixtures.ChangeKind.ASSIGN,
                subject=assignment_id,
                parameters=(
                    ("assignment_id", assignment_id),
                    ("request_id", "req-1"),
                    ("pool_id", "phase1-linux"),
                    ("host_id", host_id),
                ),
            )

        changes = (change("a-1", "ci-host-a"), change("a-2", "ucs04"))
        genuine = fixtures.build_plan(state, changes)
        impact = type(genuine.impacts[0])
        cases = {
            "missing": (),
            "partial": (genuine.impacts[0],),
            "wrong": (
                impact(host_id="ci-host-a", before_free=20, after_free=19),
                genuine.impacts[1],
            ),
            "wrong_host": (
                impact(host_id="ucs99", before_free=2, after_free=1),
                genuine.impacts[1],
            ),
            "reordered": tuple(reversed(genuine.impacts)),
            "inconsistent": tuple(
                impact(
                    host_id=x.host_id,
                    before_free=x.before_free,
                    after_free=x.after_free + 1,
                )
                for x in genuine.impacts
            ),
        }
        for label, impacts in cases.items():
            with self.subTest(label=label):
                candidate = fixtures.Plan(
                    plan_id=genuine.plan_id,
                    base_revision=1,
                    changes=changes,
                    impacts=impacts,
                    resulting_revision=3,
                )
                if label == "missing":
                    self.assertEqual(
                        fixtures._apply(state, candidate, key="capacity-missing").state.revision,
                        3,
                    )
                else:
                    with self.assertRaises(fixtures.ApplyRefused) as caught:
                        fixtures._apply(state, candidate, key="capacity-" + label)
                    self.assertIn("capacity impact", str(caught.exception))

    def test_stale_replay_rejects_forged_or_legacy_receipts_without_mutation(self):
        plan = fixtures.build_plan(fixtures._state(), [fixtures._assign_change()])
        first = fixtures._apply(fixtures._state(), plan)
        forged = fixtures.Plan(
            plan_id=plan.plan_id, base_revision=plan.base_revision, changes=plan.changes,
            impacts=(CapacityImpact(host_id="ci-host-a", before_free=20, after_free=19),),
            resulting_revision=plan.resulting_revision,
        )
        with self.assertRaises(fixtures.ApplyRefused) as caught:
            fixtures._apply(first.state, forged, ledger=first.ledger)
        self.assertIn("capacity receipt", str(caught.exception))
        self.assertEqual(first.state.revision, 2)
        self.assertEqual(first.ledger.entries, (("deploy-1", plan.plan_id, 2),))
        legacy = fixtures.IdempotencyLedger(entries=first.ledger.entries)
        verified_retry = fixtures._apply(fixtures._state(), plan, ledger=legacy)
        self.assertTrue(verified_retry.replayed)
        with self.assertRaises(fixtures.ApplyRefused) as caught:
            fixtures._apply(first.state, plan, ledger=legacy)
        self.assertIn("capacity receipt", str(caught.exception))
        direct_change = (fixtures._assign_change("a-direct"),)
        direct_plan = fixtures.Plan(
            plan_id=fixtures.plan_id_for(1, direct_change),
            base_revision=1,
            changes=direct_change,
            impacts=(),
            resulting_revision=2,
        )
        direct_first = fixtures._apply(fixtures._state(), direct_plan, key="direct")
        altered_base = fixtures._state(hosts=[fixtures._host_doc(slots=4)])
        with self.assertRaises(fixtures.ApplyRefused) as caught:
            fixtures._apply(altered_base, direct_plan, ledger=direct_first.ledger, key="direct")
        self.assertIn("authoritative capacity", str(caught.exception))

    def test_direct_plan_with_omitted_rows_retries_at_same_state(self):
        state = fixtures._state()
        change = (fixtures._assign_change(),)
        plan = fixtures.Plan(plan_id=fixtures.plan_id_for(1, change), base_revision=1,
                      changes=change, impacts=(), resulting_revision=2)
        first = fixtures._apply(state, plan)
        retry = fixtures._apply(state, plan, ledger=first.ledger)
        self.assertTrue(retry.replayed)
        self.assertEqual(retry.ledger.entries, first.ledger.entries)

    def test_direct_plan_with_omitted_rows_replays_after_state_advances(self):
        state = fixtures._state()
        change = (fixtures._assign_change(),)
        plan = fixtures.Plan(plan_id=fixtures.plan_id_for(1, change), base_revision=1,
                      changes=change, impacts=(), resulting_revision=2)
        first = fixtures._apply(state, plan)
        replay = fixtures._apply(first.state, plan, ledger=first.ledger)
        self.assertTrue(replay.replayed)
        self.assertEqual(replay.resulting_revision, first.resulting_revision)


if __name__ == "__main__":
    unittest.main()
