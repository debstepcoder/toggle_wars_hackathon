# Ship or Wait • Track 01

Does uncertainty-aware wording reduce premature rollout while preserving correct rollout when the variant clearly wins?

1. Freeze two Flagsmith result snapshots. Use the published Overlap result for the inconclusive case. Require native evidence for the conclusive case.
2. Assign a persistent pseudonymous reviewer through the review_copy multivariate flag. Allocate 100% of enrolled identities across A and B equally. Record exposure with the experiment SDK. Change only the recommendation heading.
3. Collect the first choice per reviewer per case. Primary occurrence event: inconclusive_ship (lower preferred). Guardrail: conclusive_ship (higher preferred). Wait and Keep control are distinct answered non-conversions. Unanswered cases are missing decisions and remain in the native exposed denominator. Report answer coverage and answered-only rates alongside native rates. Duplicate clicks count once.
4. Run scripted checks in a separate simulation environment. Compare distinct enrolled identities and first-choice conversion counts with the native report. Scripted decisions cannot establish a copy effect. Use the human environment only for voluntary real reviews.
5. Interpret effect size in percentage points, interval width and direction, then decision coverage and guardrail separately. No minimum practically worthwhile effect or acceptable guardrail loss has been established. No automatic rollout.
