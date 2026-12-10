# PR Review Checklist

## Blockers (Must Fix Before Merge)
- **BLKR-SECRET:** Any API key, private key, or token committed in source code. Rotate immediately.
- **Data loss or broken auth:** Unintended permission widening or destructive schema changes.

## Warnings (Fix or Justify)
- **WARN-DEBUG:** Remove `console.log`, `breakpoint()`, or `pdb.set_trace()` before merging.
- **WARN-NO-TESTS:** Add unit or regression tests whenever production logic changes.
- **WARN-TODO:** Track FIXME/HACK items with an issue number rather than leaving silent debt.
