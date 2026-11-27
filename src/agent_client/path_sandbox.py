# <!-- sync: seed/agent_client.path_sandbox v1 -->
"""Path resolution for every tool that touches the filesystem.

One function, because it is the only thing standing between a worker and the repository it is
supposed to be describing. Reads are rooted at the repository; writes are rooted at the output root;
the two roots are enforced separately and a tool never gets both.

The rule that matters: **resolve before you compare.** A prefix check on the unresolved string is
defeated by `../`, and a worker that hits a wrong path once will try `../` to recover.
"""

from __future__ import annotations

from pathlib import Path
from agent_client.agent_errors import SandboxError

__all__ = ["SandboxError", "resolve_within", "resolve_in_roots", "check_root_names"]


def resolve_within(root: Path,
                   relative: str) -> Path:
    """Resolve `relative` under `root` and refuse anything that lands outside."""

    # An absolute path that lands INSIDE the root is accepted; one that lands outside is refused by
    # the same containment check as everything else. Refusing every absolute path was the earlier rule,
    # on the reasoning that an absolute one is "either a mistake or an escape attempt" - which is false
    # for the case that actually occurs: a worker naming the very directory it was handed, in full.
    # Measured on a generated playbook: a listing of the output root's own subdirectory was refused for
    # its spelling, once per attempt, and the refusal taught nothing because the path was correct. The
    # boundary is containment; demanding a particular spelling of a contained path protects nothing.

    if not relative or not relative.strip():
        raise SandboxError("no path was given")

    candidate = Path(relative)
    root_resolved = root.resolve()
    if candidate.is_absolute():
        target = candidate.resolve()
        if not target.is_relative_to(root_resolved):
            raise SandboxError(f"{relative!r} resolves outside the permitted root")

        return target

    # `strict=False`: a write target does not exist yet. `..` is still collapsed, which is the point.
    target = (root_resolved / candidate).resolve()

    if not target.is_relative_to(root_resolved):
        raise SandboxError(f"{relative!r} resolves outside the permitted root")

    return target


def resolve_in_roots(primary: Path,
                     extra_roots: dict[str, Path],
                     relative: str) -> Path:
    """Resolve a read path against the primary root OR one of the named extra_roots roots."""

    # One read root is the right default and the wrong absolute rule. Some jobs genuinely leave the
    # directory under analysis - the class a chain reaches next lives in a sibling checkout that
    # several applications share - and rooting reads at one directory makes that instruction
    # UNFOLLOWABLE. It then fails in the most expensive way: the prompt sends the worker there and
    # every attempt is refused, so the budget goes on refusals and the artifact records UNKNOWN.
    #
    # A path whose FIRST segment names a declared root resolves there; everything else resolves under
    # the primary, unchanged. No sigil and no `../` route - the name IS the route, so there is exactly
    # one way in and escapes stay refused. Each root is resolved and compared independently, so `..`
    # cannot climb out of one and into another.

    if relative and relative.strip():
        head, _, rest = relative.strip().replace("\\", "/").partition("/")
        if head in extra_roots:
            return extra_roots[head].resolve() if not rest else resolve_within(extra_roots[head], rest)

    return resolve_within(primary, relative)


def check_root_names(primary: Path,
                     extra_roots: dict[str, Path]) -> None:
    """Refuse a set of read roots that could be read two ways. Raises, when the toolset is built."""

    # A name that is also a top-level entry of the primary root makes `<name>/x` ambiguous, and the
    # tool would silently pick one meaning for the life of the run. Remove the ambiguity rather than
    # resolving it in favour of either.
    #
    # Whether a root EXISTS is deliberately not checked here: a missing checkout is a run-level
    # misconfiguration deserving one clear line at startup, not an exception thrown from inside an
    # attempt.

    for name, path in extra_roots.items():
        if not name or "/" in name or name in (".", ".."):
            raise SandboxError(f"read-root name {name!r} is not a usable first path segment")
        if (primary.resolve() / name).exists():
            raise SandboxError(
                f"read-root {name!r} collides with an entry of the same name inside the repository "
                f"- `{name}/...` would mean two different things; rename the root")
