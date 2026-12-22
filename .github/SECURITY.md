# Security Policy

## Report a vulnerability privately

Do not open a public issue, pull request or discussion for a security problem. Report it through GitHub's private
vulnerability reporting for this repository:

1. Open the repository's **Security** tab.
2. Choose **Report a vulnerability** (a private security advisory).
3. Describe the problem: what you found, the steps or command that show it, the version or commit, your system, and
   what an attacker could do with it.

We will read the report, ask for details if we need them, and tell you what we decide. Please give us a reasonable
time to fix the problem before you make it public. We credit a reporter in the advisory unless you ask us not to.

## What to report

Examples of what counts:

- Code or a command that runs from a topic, a document, a request folder or a model answer without the user asking
  for it. Scenes of the `custom` kind run model-written Manim code, which a code check and a macOS sandbox
  (`sandbox-exec`) limit. A way around that check or sandbox is a vulnerability. On other systems, remove `custom` from the
  setting `render.allowedTemplates`.
- The studio server (`studio/server/`) letting someone read or change another user's project, or reach it without a
  login. The server listens on every network address by default, and the built-in first user has a placeholder
  password, so run it only on a network you trust or behind a proxy until you set up your own users file.
- A secret (an API key) written to a settings file, a log or a run folder.
- A download of a voice, a model or a library that skips its checksum check.

## What not to report

- A wrong or untrue sentence in a video's narration. Open a normal issue.
- A fault in a third-party model, tool or library. Report it to that project. Tell us too if media-vibe-studio uses it in an
  unsafe way.

## Supported versions

Until the first release, the latest commit on `main` is the only supported version.

## Keeping your own keys safe

An API key for a model host comes from the environment variable that a model entry names in `apiKeyEnv`. Do not put a
key in `playbook.default.json` or `playbook.local.json`, and do not attach a run folder to a public issue before you
check that it holds no private text.
