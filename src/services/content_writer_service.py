"""Step 1 of a project made step by step: ask the author for the book the video is made from, and write its answer as
the project's `content.md`, the document every later step plans from. On a change, the author gets `content.md` as it
stands (the owner may have edited it) and the owner's words."""

from __future__ import annotations

import logging
from pathlib import Path

from models import output_kind
from models import request_sections
from models.attempt_request import AttemptRequest
from models.run_paths import RunPaths
from services import chain_dispatch_service
from services import ignore_list_service

AUTHOR_ROLE = "author"                                        # the role whose model writes the book
CONTENT_KIND = "content"                                      # its message builder and answer schema

__all__ = ["render_content", "write_content", "AUTHOR_ROLE", "CONTENT_KIND"]


def render_content(record: dict) -> str:
    """Give me the author's answer as the Markdown the owner reads and edits: the title, the audience, the story, the
    people, then each section's heading and its paragraphs, one blank line between paragraphs."""

    block_list = [f"# {record['title']}", f"For: {record['audience']}", "## The story", record["story"]]
    if record.get("people"):
        block_list += ["## The people", "\n".join(f"- {person['name']}: {person['who']}" for person in record["people"])]
    for section in record["sections"]:
        block_list += [f"## {section['heading']}", *section["paragraphs"]]

    return "\n\n".join(block.strip() for block in block_list) + "\n"


def write_content(folder: Path,
                  project: dict,
                  change: str,
                  model: object | None,
                  logger: logging.Logger) -> Path | None:
    """Ask the author for the project's book and write it to `content.md`; give me its path, or None when the author
    gave no answer that parses (the console says why). A `content.md` already there is sent with `change` to revise."""

    # 1. what the author is told: the topic, the owner's context, and the content as it stands on a change
    content_file = folder / request_sections.CONTENT_FILE
    context_file = folder / request_sections.CONTEXT_FILE
    current = content_file.read_text(encoding="utf-8") if content_file.is_file() else ""
    inputs = {"topic": project["topic"], "language": project["language"], "duration_s": project["aboutDurationS"],
              "context": context_file.read_text(encoding="utf-8").strip() if context_file.is_file() else "",
              "current_content": current, "change": change,
              "output_kind": project["runFlags"].get("kind") or output_kind.VIDEO}
    paths = RunPaths(repository=folder, module=CONTENT_KIND, output_root_override=folder)
    request = AttemptRequest(job_kind=CONTENT_KIND, attempt=1, repository=folder, module=CONTENT_KIND, paths=paths,
                             ignore=ignore_list_service.load_ignore_list(), inputs=inputs)

    # 2. one call, as every worker is called
    logger.info(f"author: {'revising' if current else 'writing'} the content of \"{project['topic']}\"")
    messages = chain_dispatch_service.build_messages(request)
    result = chain_dispatch_service.invoke_chain(model, AUTHOR_ROLE, CONTENT_KIND, messages)
    if result.parsed is None:
        logger.error(f"      the author gave no content: {result.detail or result.parsing_error or result.outcome}; "
                     f"the same command asks again")
        return None

    # 3. the book as the file the owner edits
    content_file.write_text(render_content(result.parsed), encoding="utf-8")
    logger.info(f"      wrote {content_file}: {len(result.parsed['sections'])} section(s), "
                f"{sum(len(section['paragraphs']) for section in result.parsed['sections'])} paragraph(s)")

    return content_file
