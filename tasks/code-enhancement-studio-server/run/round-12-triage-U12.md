# Round 12 triage, U12 (build, edit, request and validation services)
- F1 fixed: an edit with an unknown or missing op is refused by name instead of being counted as a repair that changed nothing.
- F2 fixed: a non-numeric animation or line number in an edit is refused instead of crashing the step.
- F12 fixed: a request length of nan or inf is refused as no length.
- Rest deferred. Renames: none (a helper's parameter was named `written` to satisfy the naming check).
