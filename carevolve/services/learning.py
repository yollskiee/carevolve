"""Learning suggestions (15 Dec 2026, master prompt improvement 6; RO3).

One practical beginner activity for a skill to learn and, where one was checked by hand, one free learning link. They
come from a small local file that can be edited (learning_suggestions.json, keyed by the skill's ID in the job data)
and are shown as *learning suggestions*, apart from the model's results: they never change a career, a gap list, a
score or a ranking. A skill that is not in the file gets a general practice task built from the career and the
skill's name; no link is ever made up.

The app does not fetch these links. They are plain links that the student's browser opens only when the student
clicks one; the file records the date each was checked.
"""
import json
from functools import lru_cache
from pathlib import Path

from carevolve.domain import skill_names as sn

PATH = Path(__file__).with_name("learning_suggestions.json")


@lru_cache(maxsize=None)
def _data():
    return json.loads(PATH.read_text(encoding="utf-8"))


def suggestion(label, career=None):
    """{"activity": text, "link": None or {"title", "url", "checked"}, "curated": bool} for a skill (its label)."""
    d = _data()
    entry = d["skills"].get(sn.skill_id(label))
    if entry:
        return {"activity": entry["activity"], "link": entry.get("link"), "curated": True}
    return {"activity": d["fallback"].format(skill=sn.name(label), career=career or "IT"), "link": None, "curated": False}


def covered():
    """The skill IDs the file has a curated activity for."""
    return sorted(_data()["skills"])
