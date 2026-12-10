// A browser test starts the Studio, which must not read this machine's `playbook.local.json`: that file can name real speech
// and transcription servers. The Studio started by the test reads the file named here instead, and there is none.

import os from "node:os";
import path from "node:path";

process.env.MVS_LOCAL_SETTINGS_FILE = path.join(os.tmpdir(), "mvs-tests-no-local-settings.json");
