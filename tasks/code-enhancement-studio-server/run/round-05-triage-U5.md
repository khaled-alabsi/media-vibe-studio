# Round 5 triage, U5 (studio/web: project_model, App, LiveView)
- F1 fixed: Play-all reports each animation against what it last reported, not the stale index of the render that pressed Play.
- F2 fixed: saves queue up, so two saves never carry the same base revision.
- F4 fixed: saveNow saves the newest project and a change plus a save in one tick no longer loses the change.
- F3 deferred (needs DraftDialog check). Rest deferred. Check: page builds and loads with no console error; unit tests are Python-side and unaffected. Renames: none.
