"""Find the app's skills in resume text by local, explainable rules (no AI service)."""
import re

from carevolve.domain.resume.vocabulary import (
    CASE_ONLY,
    COMPANY_NEXT,
    COMPANY_PREVIOUS,
    COMPANY_SUFFIX,
    COMPANY_WORDS,
    CONTEXT_WORDS,
    CUE_STOPS,
    DEGREE_CUES,
    FUTURE_CUES,
    HEADINGS,
    LANGUAGE_WORDS,
    LEARN_CUES,
    LEARN_VERBS,
    NOT_SKILLS,
    NOT_USED_CUES,
    OTHER_LANGUAGES,
    REASONS,
    SECTION_NAMES,
    SKIPPED_SECTIONS,
    SOCIAL_NAMES,
    STRICT_HEADINGS,
    TECH_PREVIOUS,
    TECH_WORDS,
    VERB_NEXT,
    VERB_PREVIOUS,
    VERB_WORDS,
    other_names,
)

# ---------------------------------------------------------------- words
_TOKEN = re.compile(r"\.?[^\W_]+(?:[.&'’][^\W_]+)*[+#]*")

_SPELLING = (("isations", "izations"), ("isation", "ization"), ("ising", "izing"), ("ised", "ized"), ("ises", "izes"),
             ("ise", "ize"), ("ysing", "yzing"), ("ysed", "yzed"), ("yses", "yzes"), ("yse", "yze"))

_SPELLING_WORDS = {"modeling": "modelling", "modeled": "modelled", "color": "colour", "behavior": "behaviour",
                   "center": "centre", "catalog": "catalogue", "organizational": "organisational"}


def _spell(word):
    """American spellings in British form, as ESCO writes its skills: visualization -> visualisation."""
    if word in _SPELLING_WORDS:
        return _SPELLING_WORDS[word]
    for uk, us in _SPELLING:
        if word.endswith(us) and len(word) > len(us) + 2:
            return word[:-len(us)] + uk
    return word


def _norm(word):
    return _spell(word.lower().replace("'", "").replace("’", ""))


def _tokens(text):
    """[(normalised word, original word, start, end)]: whole words, keeping C++, C#, .NET, Node.js and R&D whole."""
    return [(_norm(m.group()), m.group(), m.start(), m.end()) for m in _TOKEN.finditer(text)]


def _words(text):
    return tuple(t[0] for t in _tokens(text))

# ---------------------------------------------------------------- verb forms of skills named by a verb
VERBS = {"address", "adjust", "administer", "advise", "analyse", "apply", "arrange", "assist", "assume", "attend",
         "brainstorm", "build", "circulate", "coach", "collaborate", "communicate", "contact", "control", "cooperate",
         "coordinate", "cope", "counsel", "create", "define", "delegate", "demonstrate", "deploy", "design", "detect",
         "develop", "ensure", "execute", "express", "gather", "guide", "handle", "identify", "implement", "improve",
         "inspect", "install", "instruct", "interact", "lead", "liaise", "listen", "maintain", "make", "manage", "meet",
         "monitor", "motivate", "negotiate", "normalise", "observe", "obtain", "operate", "optimise", "organise",
         "participate", "perform", "plan", "process", "promote", "provide", "report", "research", "resolve", "respect",
         "satisfy", "schedule", "seek", "show", "solve", "stay", "supervise", "support", "think", "track",
         "troubleshoot", "use", "work", "write", "adapt", "take"}

_IRREGULAR = {"lead": ["led", "leading", "leads"], "make": ["made", "making", "makes"],
              "build": ["built", "building", "builds"], "meet": ["met", "meeting", "meets"],
              "write": ["wrote", "written", "writing", "writes"], "think": ["thinking", "thinks"],
              "show": ["showed", "shown", "showing", "shows"], "take": ["took", "taken", "taking", "takes"],
              "seek": ["sought", "seeking", "seeks"], "control": ["controlled", "controlling", "controls"],
              "plan": ["planned", "planning", "plans"],
              "troubleshoot": ["troubleshot", "troubleshooted", "troubleshooting", "troubleshoots"]}

DETERMINERS = ("the", "a", "an", "my", "our", "their", "his", "her", "its", "all")


def _verb_forms(verb):
    if verb in _IRREGULAR:
        return _IRREGULAR[verb]
    if verb.endswith("e"):
        return [verb + "d", verb[:-1] + "ing", verb + "s"]
    if verb.endswith("y") and verb[-2:-1] not in "aeiou":
        return [verb[:-1] + "ied", verb + "ing", verb[:-1] + "ies"]
    return [verb + "ed", verb + "ing", verb + "s"]


def _variants(words, plural):
    """Other ways to write a skill's name: the plural or singular last word (names of 2 words or more), and, when the
    name starts with a verb, the verb's other forms with an optional word such as 'the' after it (managed the database)."""
    out = {words}
    if plural and len(words) > 1 and len(words[-1]) > 3:
        last = words[-1]
        if last.endswith("s") and not last.endswith(("ss", "us", "is", "ics")):
            out.add(words[:-1] + (last[:-1],))
        elif not last.endswith("s"):
            out.add(words[:-1] + (last + "s",))
    if words[0] in VERBS:
        for base in list(out):
            rest = base[1:]
            for v in [base[0]] + _verb_forms(base[0]):
                out.add((v,) + rest)
                if rest and rest[0] in DETERMINERS:
                    out.update((v, d) + rest[1:] for d in DETERMINERS)
                elif rest:
                    out.update((v, d) + rest for d in DETERMINERS)
    return out


# ---------------------------------------------------------------- the matcher
class SkillMatcher:
    """Finds the app's skills in resume text. Built once from the app's skill table; it holds no resume data."""

    def __init__(self, table):
        self.kind = dict(zip(table.label, table.kind))
        self.index = {}                       # first word -> [(words, label or None, rule)], longest first
        seen = set()

        def add(words, label, rule):
            if words and words not in seen:
                seen.add(words)
                self.index.setdefault(words[0], []).append((words, label, rule))

        names = [(lab, re.sub(r"\s*\([^)]*\)", "", lab).strip()) for lab in table.label]
        for lab, base in names:                                    # 1. the skills' own names
            for text in (lab, base):
                add(_words(text), lab, self._rule(text, own_name=True))
        aliases_by_label = other_names()
        unknown = sorted(set(aliases_by_label) - set(self.kind))
        assert not unknown, f"aliases for skills the app does not offer: {unknown}"
        for lab, aliases in aliases_by_label.items():              # 2. other names
            for text in aliases:
                add(_words(text), lab, self._rule(text, own_name=False))
        for text in NOT_SKILLS:
            add(_words(text), None, {})
        for lab, base in names:                                    # 3. other forms of the own names
            if lab in SOCIAL_NAMES:
                continue
            for text in (lab, base):
                rule = self._rule(text, own_name=True)
                for v in sorted(_variants(_words(text), plural=True)):
                    add(v, lab, rule)
        for lab, aliases in aliases_by_label.items():              # 4. other forms of verb phrases ("worked in a team")
            for text in aliases:
                if _words(text)[:1] and _words(text)[0] in VERBS:
                    for v in sorted(_variants(_words(text), plural=False)):
                        add(v, lab, self._rule(text, own_name=False))
        for entries in self.index.values():
            entries.sort(key=lambda e: -len(e[0]))

    @staticmethod
    def _rule(text, own_name):
        """How a name must be written and what it needs around it."""
        words = _tokens(text)
        rule = {}
        if len(words) == 1:
            w = words[0][0]
            if w in CONTEXT_WORDS:
                rule["context"] = True
                if CONTEXT_WORDS[w]:
                    rule["case"] = (CONTEXT_WORDS[w],)
            if w in CASE_ONLY:
                rule["case"] = (CASE_ONLY[w],)
            if w in VERB_WORDS:
                rule["verb"] = True
            if w in COMPANY_WORDS:
                rule["company"] = True
        if not own_name and any(ch.isupper() for ch in text):     # an alias written with capitals needs them
            rule["case"] = tuple("upper" if o.rstrip("s").isupper() else "cap" if o[:1].isupper() else None
                                 for _, o, _, _ in words)
        if own_name and text in SOCIAL_NAMES:
            rule["social"] = True
        return rule

    # ------------------------------------------------------------ one line
    def _scan(self, toks):
        """Longest names first, left to right: [(start, end, label or None, rule)]."""
        found, i = [], 0
        while i < len(toks):
            for words, label, rule in self.index.get(toks[i][0], ()):
                n = len(words)
                if tuple(t[0] for t in toks[i:i + n]) == words:
                    found.append((i, i + n, label, rule))
                    i += n
                    break
            else:
                i += 1
        return found

    def find_skills(self, doc):
        """{"skills": [suggestion], "other_languages": [names]} for a read resume (read_resume or text_lines).

        A suggestion: {"label", "status": "clear" (tick it) or "check" (leave it unticked), "reason" (None for clear;
        learn, not_used, interest, degree, company or unclear), "found" (the words in the resume), "where" (resume
        sections), "quote" (the clause it is in, shortened)}. Skills in the order of the app's kinds, then of the resume.
        """
        section = "top" if doc.get("source") != "text" else "text"
        mentions, other_languages = [], []
        for line in doc["lines"]:
            heading = _heading(line)
            if heading:
                section = heading
                continue
            line_section, body = section, line
            label_heading = _inline_heading(line)
            if label_heading:
                line_section, body = label_heading
            if line_section in SKIPPED_SECTIONS:
                continue
            clauses = [c for c in _CLAUSE_SPLIT.split(body) if c and c.strip()]
            line_found = []
            for clause in clauses:
                toks = _tokens(clause)
                words = tuple(t[0] for t in toks)
                for i, j, label, rule in self._scan(toks):
                    if label is not None:
                        line_found.append({"clause": clause, "toks": toks, "words": words, "i": i, "j": j,
                                           "label": label, "rule": rule})
                if line_section == "languages" or LANGUAGE_WORDS & set(words):
                    for k, w in enumerate(words):
                        two = " ".join(words[k:k + 2])
                        name = OTHER_LANGUAGES.get(two) or OTHER_LANGUAGES.get(w)
                        if name and name not in other_languages:
                            other_languages.append(name)
            line_words = {w for m in line_found for w in m["words"]}
            for m in line_found:
                verdict = self._judge(m, line_section, line_found, line_words)
                if verdict is not None:
                    status, reason = verdict
                    s, e = m["toks"][m["i"]][2], m["toks"][m["j"] - 1][3]
                    mentions.append({"label": m["label"], "status": status, "reason": reason,
                                     "found": m["clause"][s:e], "where": SECTION_NAMES.get(line_section, ""),
                                     "quote": _quote(m["clause"], s, e)})
        return {"skills": self._suggestions(mentions), "other_languages": other_languages}

    def _judge(self, m, section, line_found, line_words):
        """("clear", None), ("check", reason), or None when the words are not the skill at all."""
        rule, toks, i, j, words = m["rule"], m["toks"], m["i"], m["j"], m["words"]
        prev = words[i - 1] if i else ""
        nxt = words[j] if j < len(words) else ""
        case = rule.get("case")
        if case:
            for (_, orig, _, _), mode in zip(toks[i:j], case):
                letters = [ch for ch in orig if ch.isalpha()]
                if mode == "upper" and not all(ch.isupper() for ch in "".join(letters).rstrip("s")):
                    return None
                if mode == "cap" and not (letters and letters[0].isupper()):
                    return None
        if rule.get("verb") and (nxt in VERB_NEXT or prev in VERB_PREVIOUS):
            return None
        reasons = []
        if _after_cue(words, i, LEARN_CUES) or _after_future_cue(words, i):
            reasons.append("learn")
        if _after_cue(words, i, NOT_USED_CUES):
            reasons.append("not_used")
        if section == "interests":
            reasons.append("interest")
        if _has_cue(words, DEGREE_CUES) or (words[:2] == ("foundation", "in")):
            reasons.append("degree")
        if (rule.get("company") and (prev in COMPANY_PREVIOUS or nxt in COMPANY_NEXT)) or COMPANY_SUFFIX & set(words[j:j + 3]):
            reasons.append("company")                 # "intern at Oracle", "ABC Marketing Sdn Bhd"
        technical = any(o is not m and self.kind.get(o["label"]) == "Technical" and not o["rule"].get("context")
                        for o in line_found)
        if rule.get("social") and (technical or TECH_WORDS & line_words):
            return None
        if rule.get("context"):
            if section == "top":
                return None                       # a name or an address at the top of the resume, not a skill
            if not (section == "skills" or technical or TECH_WORDS & line_words or prev in TECH_PREVIOUS):
                reasons.append("unclear")
        if reasons:
            return "check", min(reasons, key=REASONS.index)
        return "clear", None

    def _suggestions(self, mentions):
        by = {}
        for m in mentions:
            by.setdefault(m["label"], []).append(m)
        out = []
        for label, ms in by.items():
            clear = [m for m in ms if m["status"] == "clear"]
            best = clear[0] if clear else min(ms, key=lambda m: REASONS.index(m["reason"]))
            # "names": every way the resume named the skill in the mentions behind its status (Power BI and Tableau
            # for business intelligence), so the app can say which tools the student named (15 Dec 2026). Display
            # only: which skills are found, and whether they are ticked, do not depend on it.
            names = list(dict.fromkeys(m["found"] for m in (clear or ms)))
            out.append({"label": label, "status": best["status"], "reason": best["reason"], "found": best["found"],
                        "where": list(dict.fromkeys(m["where"] for m in ms if m["where"])), "quote": best["quote"],
                        "names": names})
        order = ["Technical", "Business & domain", "Soft skills", "Languages"]
        rank = {s["label"]: k for k, s in enumerate(out)}
        return sorted(out, key=lambda s: (order.index(self.kind[s["label"]]) if self.kind.get(s["label"]) in order
                                          else len(order), rank[s["label"]]))

_CLAUSE_SPLIT = re.compile(r"(?<=[.!?;])\s+|\s*[•▪●◦‣∙■□➢➤►✓✔]\s*|\s+[–—|]\s+|\s+-\s+|:\s+|\s{3,}")

_INLINE = re.compile(r"^\s*[-•*▪●◦‣∙■➢➤►]?\s*([A-Za-z][A-Za-z &/-]{1,40}?)\s*:\s*(\S.*)$")


def _heading_key(text):
    t = re.sub(r"[^a-z ]", " ", text.lower().replace("&", " and "))
    return " ".join(t.split())


def _heading(line):
    """The section a heading line starts ('SKILLS', 'Work Experience', 'Hobbies & Interests:'), or None."""
    key = _heading_key(line)
    if not key or len(key.split()) > 6:
        return None
    if key in HEADINGS:
        return HEADINGS[key]
    if key in STRICT_HEADINGS and (line.strip().isupper() or line.strip().endswith(":")):
        return STRICT_HEADINGS[key]
    first = key.split(" and ")[0]
    if " and " in key and first in HEADINGS:
        return HEADINGS[first]
    return None


def _inline_heading(line):
    """('languages', 'English, Malay') for a line such as 'Languages: English, Malay', or None."""
    m = _INLINE.match(line)
    if not m:
        return None
    key = _heading_key(m.group(1))
    section = HEADINGS.get(key) or (HEADINGS.get(key.split(" and ")[0]) if " and " in key else None)
    return (section, m.group(2)) if section else None


def _cue_spans(words, cues):
    spans = []
    for cue in cues:
        n = len(cue)
        for k in range(len(words) - n + 1):
            if words[k:k + n] == cue:
                spans.append((k, k + n))
    return spans


def _has_cue(words, cues):
    return bool(_cue_spans(words, cues))


def _after_cue(words, i, cues, spans=None):
    for start, end in (spans if spans is not None else _cue_spans(words, cues)):
        if end <= i and not CUE_STOPS & set(words[end:i]):
            return True
    return False


def _after_future_cue(words, i):
    """'want to learn Python', 'hope to explore Docker' (but not 'looking to apply my Python skills')."""
    spans = [(s, e) for s, e in _cue_spans(words, FUTURE_CUES) if e < len(words) and words[e] in LEARN_VERBS]
    return _after_cue(words, i, None, spans)


def _quote(text, start, end, width=110):
    """The clause around a mention, shortened to about `width` characters at word boundaries."""
    if len(text) > width:
        mid = (start + end) // 2
        left = max(0, min(mid - width // 2, len(text) - width))
        right = left + width
        piece = text[left:right]
        if left > 0:
            sp = piece.find(" ")
            piece = "…" + (piece[sp + 1:] if 0 <= sp < 20 else piece)
        if right < len(text):
            sp = piece.rfind(" ")
            piece = (piece[:sp] if sp > len(piece) - 20 else piece) + "…"
        text = piece
    return " ".join(text.split())


def find_skills(doc, matcher):
    """Shorthand for matcher.find_skills(doc)."""
    return matcher.find_skills(doc)
