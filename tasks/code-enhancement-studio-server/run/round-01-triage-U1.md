# Round 1 triage, U1 (studio/server)
- F1 fixed: scene_check_service reads scene["template"], so the tool's page is in the cache key.
- F2 fixed (partly): a last `except Exception` prints the traceback and answers 500. The KeyError arm stays (deferred: needs a request-key reader in every route).
- F3 fixed (partly): `.` and `..` are refused as folder and template names. The project access check on thumbnails is deferred (needs the user in make_thumbnails).
- F4 fixed: SAVE_LOCK around save_project, one side file per thread.
- F20 fixed: CACHE_LOCK around the check cache.
- F5, F6, F7, F8-F19, F21-F25 deferred to later rounds (size/risk); F17 needs src/.
- Renames: none.
