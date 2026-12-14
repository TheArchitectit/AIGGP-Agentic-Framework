# Change: Tenant-scoped fleet evidence contract

## Why
A monitoring heartbeat is not a complete runner roster or a proof that CI passed.

## What Changes
Define the provider-ci-evidence contract, owner milestones and negative controls for MSP and ISP deployments. This plan is **BEHAVIOR-PENDING**. It is not approval for customer data, live deployment or credential changes.

## Impact
Companion package: `missioncontrol/openspec/changes/design-provider-tenancy`. This repository owns its enforcement, data lifecycle, UI and test receipts. No code, config, database or CI workflow changes.

## Review state
Draft, not accepted or implemented. Review the [design](design.md), [sprint plan](sprint-plan.md), [tasks](tasks.md) and [repository connectivity map](../../../README.md#msp-and-isp-ecosystem--proposed-connectivity). Draft IDs are intentionally excluded from implementation coverage until reviewed.
