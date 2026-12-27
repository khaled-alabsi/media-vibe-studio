"""Builds the progress list of a film or series style: one entry for each character, ranked in every version's list.

The hand-written part (`--curated`) holds the versions on their timeline and the characters that matter, each with the
text a video needs. The program adds in how many episodes each one is billed as a guest (a series regular's own series
counts none), and every other named character of the guest casts of TVmaze (https://www.tvmaze.com/api, CC BY-SA 4.0),
ranked after the hand-written ones by episodes, then by billing.

    ../.venv/bin/python scripts/character-lists/collect_cast.py --curated <curated.json> --out <progress.json> --cache <folder>

The curated file:
    {"style": str, "note": str,
     "versions": [{"id": str, "title": str, "year": int, "tvmaze": int | null, "order": [subject, ...]}],
     "entries": [{"subject": str, "aliases": [str], "actor": str, "role": str, "why": str, "bonds": [str], ...}]}
`order` is the version's list, the most important character first. A state already set in `--out` is kept.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

API = "https://api.tvmaze.com"
AGENT = "media-research/1.0 (personal video project)"
PAUSE_SECONDS = 0.55
TRIES = 6
TITLES = re.compile(
    r"^(dr|doctor|col|colonel|lt|lieutenant|gen|general|maj|major|capt|captain|sgt|sergeant|master|chief|senator|"
    r"agent|airman|commander|president|ambassador|brig|brigadier)\.? "
)
NAMELESS_WORDS = frozenset(
    "a aide airman alien ancient archaeologist assistant atlantis bartender boy bridge captain cadet chef chief child "
    "civilian commander commando cop corporal crewman daedalus daedelus dealer doctor driver elder engineer female "
    "fighter first gate general genii girl guard guest hive infirmary jaffa kid kull leader lieutenant little major male "
    "man marine medic medical member minister mother father nurse officer old operator orderly pilot police prime "
    "priest prior prisoner private queen replicator reporter room scientist security sergeant sf soldier son daughter "
    "student sub system lord tau team tech technician the of tok ra tokra tollan unas villager waiter warrior woman "
    "wraith young abydonian athosian serpent horus red human form doc officers "
    "msgt tsgt ssgt smsgt cmsgt sra capt cpl col maj lt sgt gen cmdr adm cpt colonel captain major sergeant master senior "
    "staff technical petty sg sgc nid usaf s c f big old screaming bar weapons weapon room security military force forces "
    "special med crew guardsman bodyguard driver attendant prisoner player slave monk zombie sheriff waitress director "
    "chancellor counselor committee rebel russian kelownan tagrean alteran alliance lucian ori university professor "
    "ambassador second wife guy bodyguards lady person crowd voice worker shopkeeper patient shaman elder number one two "
    "three four st nd rd th yrs year".split()
)


def fetch_json(path: str, cache: Path) -> object:
    """One answer of the API, downloaded once into the cache."""
    target = cache / (re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-") + ".json")
    for attempt in range(TRIES):
        if target.is_file():
            try:
                return json.loads(target.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                pass
        answer = subprocess.run(
            ["curl", "-s", "-A", AGENT, "-o", str(target), "-w", "%{http_code}", API + path],
            capture_output=True, text=True, check=False,
        )
        time.sleep(PAUSE_SECONDS)
        if answer.stdout != "200":
            target.unlink(missing_ok=True)
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"no answer for {path} after {TRIES} tries")


def normalise_name(name: str) -> str:
    """A character's name without accents, titles, quotes and case, so two spellings match."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    plain = re.sub(r"[\"()]", "", plain.replace("'", "")).strip()
    while TITLES.match(plain):
        plain = TITLES.sub("", plain, count=1)
    return " ".join(plain.split())


def collect_guests(show: int, cache: Path) -> list[dict]:
    """Every guest of every episode of one series, in the order of the episodes."""
    guests = []
    for episode in fetch_json(f"/shows/{show}/episodes?specials=1", cache):
        label = f"S{episode['season']:02d}E{episode['number'] or 0:02d} {episode['name']}"
        for billing, row in enumerate(fetch_json(f"/episodes/{episode['id']}/guestcast", cache), start=1):
            guests.append({"name": row["character"]["name"], "actor": row["person"]["name"],
                           "episode": label, "billing": billing})
    return guests


def is_nameless(name: str) -> bool:
    """A bit part with no name of its own ("Jaffa Guard", "Nurse #2"), which is no character to make a video of."""
    words = re.findall(r"[a-z]+", name.lower())
    return all(word in NAMELESS_WORDS for word in words)


def group_guests(guests: list[dict]) -> dict[str, dict]:
    """One record for each named character of one series: its actors, its episodes and its best billing."""
    grouped: dict[str, dict] = {}
    for guest in guests:
        if is_nameless(guest["name"]):
            continue
        key = normalise_name(guest["name"])
        record = grouped.setdefault(key, {"name": guest["name"], "actors": [], "episodes": [], "billing": guest["billing"]})
        if guest["actor"] not in record["actors"]:
            record["actors"].append(guest["actor"])
        if guest["episode"] not in record["episodes"]:
            record["episodes"].append(guest["episode"])
        record["billing"] = min(record["billing"], guest["billing"])
    return grouped


def build_entries(curated: dict, cache: Path) -> list[dict]:
    """The hand-written entries with their ranks, then every other guest, in the order of the versions."""
    entries = {entry["subject"]: dict(entry) for entry in curated["entries"]}
    by_alias = {}
    for entry in entries.values():
        entry.update({"state": "pending", "rank": {}, "guestEpisodes": {}})
        for alias in [entry["subject"], *entry.pop("aliases", [])]:
            by_alias[normalise_name(alias)] = entry
    others: dict[str, dict] = {}
    for version in curated["versions"]:
        unknown = [subject for subject in version["order"] if subject not in entries]
        if unknown:
            raise ValueError(f"version {version['id']}: no entry for {', '.join(unknown)}")
        for rank, subject in enumerate(version["order"], start=1):
            entries[subject]["rank"][version["id"]] = rank
        if not version.get("tvmaze"):
            continue
        grouped = group_guests(collect_guests(version["tvmaze"], cache))
        unlisted = []
        for key, record in grouped.items():
            entry = by_alias.get(key)
            if entry is None:
                unlisted.append((key, record))
                continue
            entry["guestEpisodes"][version["id"]] = entry["guestEpisodes"].get(version["id"], 0) + len(record["episodes"])
        unlisted.sort(key=lambda item: (-len(item[1]["episodes"]), item[1]["billing"], item[1]["episodes"][0]))
        for rank, (key, record) in enumerate(unlisted, start=len(version["order"]) + 1):
            count = len(record["episodes"])
            other = others.setdefault(key, {
                "subject": record["name"], "state": "pending", "actor": ", ".join(record["actors"]),
                "role": "recurring" if count > 1 else "one episode", "rank": {}, "guestEpisodes": {},
                "firstEpisode": record["episodes"][0],
            })
            other["rank"][version["id"]] = rank
            other["guestEpisodes"][version["id"]] = count
    first = [version["id"] for version in curated["versions"]]

    def place(entry: dict) -> tuple[int, int]:
        version = min(entry["rank"], key=first.index)
        return first.index(version), entry["rank"][version]

    return sorted([*entries.values(), *others.values()], key=place)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--curated", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True)
    arguments = parser.parse_args()
    curated = json.loads(arguments.curated.read_text(encoding="utf-8"))
    arguments.cache.mkdir(parents=True, exist_ok=True)
    entries = build_entries(curated, arguments.cache)
    if arguments.out.is_file():
        states = {entry["subject"]: entry["state"] for entry in json.loads(arguments.out.read_text(encoding="utf-8"))["entries"]}
        for entry in entries:
            entry["state"] = states.get(entry["subject"], entry["state"])
    versions = [{key: value for key, value in version.items() if key != "order"} for version in curated["versions"]]
    head = {"style": curated["style"], "note": curated["note"], "versions": versions}
    rows = ",\n".join("    " + json.dumps(entry, ensure_ascii=False) for entry in entries)
    text = json.dumps(head, ensure_ascii=False, indent=2)[:-2] + ',\n  "entries": [\n' + rows + "\n  ]\n}\n"
    arguments.out.write_text(text, encoding="utf-8")
    for version in versions:
        listed = [entry for entry in entries if version["id"] in entry["rank"]]
        once = sum(1 for entry in listed if entry["role"] == "one episode")
        print(f"{version['title']}: {len(listed)} characters, {once} in one episode")
    print(f"all: {len(entries)} characters")
    return 0


if __name__ == "__main__":
    sys.exit(main())
