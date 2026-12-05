# Round 3 triage, U3 (cli, graph, narration)
- F2 fixed: the Chatterbox voice is released in a finally, so a failed scene no longer leaves it on the GPU.
- F4 fixed: a fault other than a stop sets the run status to failed and writes its performance record, then re-raises.
- F1 deferred: needs stepwise_project_service.mark_changed changed too (outside these files). Rest deferred. Renames: none.
