# Change: Repair the protected-store smoke payload

## Why

Job 152100075725 at 974c191 failed before the isolated evaluator could demonstrate the expected verdict. Its hand-picked image omitted the reporter and scope dependencies. The failure probe also expected a subject allowlist that the fixture did not create.

## What Changes

Package the reporter, scope walker and canonical digest implementation; run the evaluator from the disposable subject with an explicit empty allowlist. Exercise the packaged CLI on synthetic Git ranges without accessing a real policy store.

## Impact

Adds a smoke requirement to the active reviewed-corruption-transitions capability. No change to production authority, policy, scanner semantics, invocation defaults or CI isolation. No deployment or acceptance decision.
