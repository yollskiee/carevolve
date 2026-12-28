"""Wording helpers shared by the screens, the report and the services."""
from carevolve.domain import skill_names as sn


def month_text(year_month):
    """'2026-07' -> 'July 2026'."""
    y, m = year_month.split("-")[:2]
    return f"{['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'][int(m) - 1]} {y}"


def display_name(label):
    """ESCO labels are lower case ('use microsoft office'); show them with a capital first letter, but keep names like iOS."""
    if len(label) > 1 and label[0].islower() and not label[1].isupper():
        return label[0].upper() + label[1:]
    return label


def search_name(label):
    """The name shown where students choose skills (the search box, the resume review's "Add a skill we missed"): the
    recognisable name plus examples that help find it, e.g. 'Spreadsheets (e.g. Excel)' (carevolve/domain/skill_names.py, since
    15 Dec 2026; before, the ESCO name plus the everyday name, 'Use spreadsheets software (Excel)')."""
    return sn.picker_name(label)


def skill_name(label, tools=()):
    """The recognisable name of a skill (carevolve/domain/skill_names.py), with the tools the student's resume named, if any."""
    return sn.name(label, tools)


def short_name(label):
    """A skill name for sentences: ESCO's '(computer programming)' tag dropped, e.g. 'Java (computer programming)' -> 'Java'."""
    return display_name(str(label).replace(" (computer programming)", ""))


def pct_text(p):
    """A role percentage as students read it: '62%', or 'under 1%' (never '0%' for a suggested role)."""
    return "under 1%" if p < 1 else f"{p:.0f}%"


def join_words(items):
    """['a', 'b', 'c'] -> 'a, b and c'."""
    items = [str(i) for i in items]
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def sentence(text):
    """First letter upper case and a full stop: 'java and C++' -> 'Java and C++.'"""
    text = str(text).strip()
    return (text[:1].upper() + text[1:]).rstrip(".") + "." if text else ""
