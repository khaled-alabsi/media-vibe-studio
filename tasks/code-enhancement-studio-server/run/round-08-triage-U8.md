# Round 8 triage, U8 (model_server, youtube and audit scripts)
- F4 fixed: a mistyped .txt description path stops the upload instead of becoming the video's description.
- F5 fixed: an unknown or missing command prints the usage; only `upload` uploads, and the privacy word is checked.
- F2, F3 deferred (need the callers' waiting time and the header limits decided with tests). Rest deferred. No test covers the script; it parses and prints its usage. Renames: none.
