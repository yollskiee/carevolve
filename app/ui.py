"""Look and feel of the Carevolve app (Phase 10 redesign; simplified on 12 Dec 2026): theme, motion and the reusable
pieces the screens are built from.

The screens keep drawing their content with Streamlit's own elements (titles, text, buttons), so the research results
and the tests read exactly as before; this module adds the visual layer around them:

- inject()          the theme (assets/theme.css) and the homepage motion (assets/motion.js, installed once in the page)
- header()          a screen's compact header: step, title, one line, and room on the right for a secondary action
- hero_film()       the homepage's 25-second film behind the welcome, with its seek bar, Pause/Play button and time
                    (app/media; played, paused, framed and swapped to MP4 by motion.js)
- stats()           a row of compact number cards (only numbers the data or the saved test results give)
- career_card(), job_card_head(), job_card_skills(), journey()   the cards of My careers, Jobs beyond IT and About
- demand_explorer() the career demand chart students can explore year by year (mouse, touch or keyboard)
- skill_studio()    the skill picker with search and filters (a component, components/skill_studio)
- small HTML builders for meters, chips, the skill mix, the skills table and the evidence views

Nothing here talks to the internet or writes files: images are served from app/static by this computer
(server.enableStaticServing), the homepage film from app/media by Streamlit's media route, and the fonts are the
computer's own.
"""
import html
import json
from contextlib import contextmanager
from functools import lru_cache
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components
from streamlit import runtime

from src import app_helpers as ah
from src import skill_names as sn

APP_DIR = Path(__file__).resolve().parent
ASSETS = APP_DIR / "assets"
EXPLORER_HEIGHT = 320

# The skill studio is a Streamlit component with no build step (one HTML file). It must be declared in an imported
# module: Streamlit cannot name a component declared inside a page script that st.navigation runs.
_studio = components.declare_component("skill_studio", path=str(APP_DIR / "components" / "skill_studio"))


def esc(text):
    return html.escape(str(text), quote=True)


def static(name):
    """URL of a file in app/static (served by Streamlit from this computer)."""
    return f"app/static/{name}"


@lru_cache(maxsize=None)
def _asset(name):
    return (ASSETS / name).read_text(encoding="utf-8")


def inject():
    """Theme and motion, once per run (the motion script installs itself in the page only once)."""
    st.html(f"<style>{_asset('theme.css')}</style>")
    loader = ("<script>(function(){var W=window.parent;if(W.__cvMotion&&W.__cvMotion.version>=9){W.__cvMotion.queue();return;}"
              "var old=W.document.getElementById('cv-motion');if(old)old.remove();var s=W.document.createElement('script');"
              f"s.id='cv-motion';s.textContent={json.dumps(_asset('motion.js'))};W.document.head.appendChild(s);}})();</script>")
    components.html(loader, height=0)


# ---------------------------------------------------------------- page header
@contextmanager
def header(page, title, text=None, step=None, image=None):
    """A screen's header: a small glass icon and the step, the title (Streamlit's own st.title) and one line.

    Use as `with ui.header(...):`; what is written inside goes to the right of the title (a secondary action), or
    under it on a phone.
    """
    with st.container(key=f"cv-head-{page}"):
        main, side = st.columns([3, 1.15], vertical_alignment="bottom", gap="medium")
        with main:
            icon = f'<img src="{static(image)}" alt="" width="40" height="40" draggable="false">' if image else ""
            if icon or step:
                st.html(f'<div class="cv-head-top">{icon}{f"<span>{esc(step)}</span>" if step else ""}</div>')
            st.title(title, anchor=False)
            if text:
                st.html(f'<p class="cv-lede">{text}</p>')
        with side:
            yield


def section(title, text=None):
    return (f'<div class="cv-section-head"><h2>{esc(title)}</h2>' + (f"<p>{esc(text)}</p>" if text else "") + "</div>")


# ---------------------------------------------------------------- the homepage film (V2 15 Dec 2026, V3 16 Dec 2026)
# A silent 25-second film, 1280 x 720 at 24 fps, from the user's approved V3 design package (copied unchanged): AV1 in
# WebM (smaller) for browsers that can play it, H.264 in MP4 for the others, and its opening frame as the poster. It
# fills the welcome behind the text. The story is illustrative: the laptop is a Carevolve demo, and the graduation and
# the office in Kuala Lumpur are one possible future, not a prediction.
FILM_DIR = APP_DIR / "media"
FILM_NAME = "carevolve-hero-v3"
FILM_FILES = {"webm": "video/webm", "mp4": "video/mp4", "jpg": "image/jpeg"}
FILM_SECONDS = 25          # its length, shown before the browser has read it from the file (motion.js then uses the file's)
FILM_LABEL = ("Video, no sound: a student's journey, from a lecture and the library, where a Carevolve demo suggests "
              "a data career and a skill to learn, to a study group, graduation and later a presentation in an office "
              "in Kuala Lumpur, one possible future.")


def _film_url(ext):
    """The film's address on Streamlit's media route (/media/<id>.<ext>), written relative like static().

    The static route sends .webm and .mp4 files as text/plain (Streamlit allows only images, fonts and a few other
    types there), and the component route ignores byte ranges (it always sends the whole file), which Safari needs for
    video. The media route, the one st.video uses, sends video/webm, video/mp4 and image/jpeg and answers byte ranges.
    The address is a hash of the file, so it is the same on every run and in every session (the browser keeps what it
    has loaded); Streamlit forgets the file once no session's last run asked for it, and the next run of Home adds it
    again.
    """
    path = FILM_DIR / f"{FILM_NAME}.{ext}"
    return runtime.get_instance().media_file_mgr.add(str(path), FILM_FILES[ext], f"cv-film-{ext}").lstrip("/")


def clock(seconds):
    """Seconds as the film's zero-padded time, e.g. 5 -> '00:05'."""
    s = max(0, int(seconds))
    return f"{s // 60:02d}:{s % 60:02d}"


def hero_film():
    """The homepage film, in layers that do not depend on each other (16 Dec 2026, Homepage V3):

    - the stage: the film's frame (always the whole 16:9 picture, never stretched) and the gradient over it that keeps
      the text readable; theme.css sizes the frame to fill the welcome and, for the laptop close-up, fits it to the
      right of the headline (data-scene="insert", set by motion.js from the film's time)
    - the light waves under the buttons (decoration, hidden from screen readers)
    - the controls: a seek bar (a labelled range control), Pause/Play and the time, hidden until motion.js has the film,
      and again if neither file plays

    A poster is shown at once; motion.js plays the video (muted, inline, looping) once it has chosen the WebM or the
    MP4, pauses it off screen or in a hidden tab, and starts it only on request with reduced motion or when the browser
    blocks autoplay. Without the script the poster and the text stay. The video has no controls of its own, so it is not
    in the keyboard order."""
    url = {ext: _film_url(ext) for ext in FILM_FILES}
    total = clock(FILM_SECONDS)
    return ('<figure class="cv-film" data-state="poster" data-scene="" data-duration="' + str(FILM_SECONDS) + '">'
            '<div class="cv-film-stage"><div class="cv-film-frame">'
            '<video class="cv-film-video" muted playsinline loop preload="none" disablepictureinpicture disableremoteplayback '
            f'width="1280" height="720" poster="{esc(url["jpg"])}" data-webm="{esc(url["webm"])}" data-mp4="{esc(url["mp4"])}" '
            f'aria-label="{esc(FILM_LABEL)}"></video></div>'
            '<div class="cv-film-scrim" aria-hidden="true"></div></div>'
            '<div class="cv-film-waves" aria-hidden="true"></div>'
            '<div class="cv-film-bar" hidden>'
            f'<input type="range" class="cv-film-seek" min="0" max="{FILM_SECONDS}" step="any" value="0" '
            f'aria-label="Video position" aria-valuetext="0 seconds of {FILM_SECONDS}">'
            '<button type="button" class="cv-film-toggle" aria-label="Pause the video">'
            '<span class="ico" aria-hidden="true"></span></button>'
            f'<span class="cv-film-time" aria-hidden="true"><span class="now">00:00</span> / '
            f'<span class="dur">{total}</span></span></div></figure>')


# ---------------------------------------------------------------- small pieces
def meter(pct, label=None, kind=""):
    w = max(0.0, min(100.0, float(pct)))
    aria = f' role="img" aria-label="{esc(label)}"' if label else ' aria-hidden="true"'
    return f'<div class="cv-meter {kind}"{aria}><span style="--w:{w:.1f}%"></span></div>'


def chip(text, kind=""):
    return f'<span class="cv-chip {kind}">{esc(text)}</span>'


def stats(items, kind=""):
    """[(number, label)] as a row of compact number cards."""
    cells = "".join(f'<div class="cv-stat"><strong>{esc(v)}</strong><span>{esc(lab)}</span></div>' for v, lab in items)
    return f'<div class="cv-stats {kind}">{cells}</div>'


KIND_WORDS = {"Technical": ("technical", "technical"), "Business & domain": ("business & domain", "business & domain"),
              "Soft skills": ("soft skill", "soft skills"), "Languages": ("language", "languages")}


def mix_ring(labels, table, title=None):
    """The student's skills by kind: a small ring with the number of skills in the middle, and a legend (with an
    optional heading beside the ring)."""
    mix = ah.skill_mix(labels, table)
    n = sum(c for _, c in mix)
    stops, at = [], 0.0
    for kind, c in mix:
        if c:
            stops.append(f"{ah.KIND_COLOURS[kind]} {at:.1f}% {at + 100 * c / n:.1f}%")
            at += 100 * c / n
    bg = f"conic-gradient({', '.join(stops)})" if stops else "#dae5db"
    words = ", ".join(f"{c} {KIND_WORDS[k][c != 1]}" for k, c in mix if c) or "none yet"
    legend = "".join(f'<li><i style="--c:{ah.KIND_COLOURS[k]}"></i>{c} {esc(KIND_WORDS[k][c != 1])}</li>' for k, c in mix if c)
    items = f'<ul aria-hidden="true">{legend or "<li>No skills yet</li>"}</ul>'
    return (f'<div class="cv-mix"><div class="ring" style="--mix:{bg}" role="img" aria-label="Skill mix: {esc(words)}">'
            f'<span>{n}</span></div>' + (f'<div><h3>{esc(title)}</h3>{items}</div>' if title else items) + '</div>')


# ---------------------------------------------------------------- skill studio
def skill_studio(catalogue, selected, ack, key):
    """The skill picker (search, type and area filters, grid). Returns its last value or None.

    Its value ({"skills": [...], "seq": n}) is applied by common.consume_studio() at the start of the next run.
    """
    return _studio(catalogue=catalogue, kinds=ah.KIND_ORDER, colours=ah.KIND_COLOURS, selected=list(selected), ack=int(ack),
                   min_skills=ah.MIN_SKILLS, key=key, default=None)


# ---------------------------------------------------------------- demand explorer
def demand_explorer(d, career, figures):
    """The career's yearly share of IT ads (observed, green) and the 2027 projection (violet, dotted, with its likely
    range), explorable year by year with the mouse, a finger or the keyboard (the slider under the chart)."""
    data = {"series": ah.chart_series(d), "career": career, "observed": ah.OBSERVED_COLOUR, "projected": ah.PROJECTED_COLOUR,
            "range": figures["range"], "method": figures["method"]}
    page = _asset("demand_explorer.html").replace("/*DATA*/null", json.dumps(data))
    components.html(page, height=EXPLORER_HEIGHT)


# ---------------------------------------------------------------- My careers
TREND_ARROWS = {"rising": "up", "falling": "down"}


def fit_help(role, probability, summary=None):
    """What a role fit means, beside the score: a native disclosure (keyboard, touch and screen readers; no script)."""
    summary = summary or f"What does {ah.pct_text(probability)} fit mean?"
    return (f'<details class="cv-help"><summary>{esc(summary)}</summary>'
            f'<p>{esc(ah.fit_meaning(role, probability))}</p></details>')


def career_card(c, backing, from_reasons=True):
    """One of the top 3 careers. The score is kept with the level it belongs to and apart from the demand
    (15 Dec 2026): the career's name; "<role> role · <fit> fit" with its meter and what the fit means; then the
    career's 2027 projection as a share of Luxembourg IT job ads and its trend; then the student's skills that raised
    the fit most (SHAP), or, when there are none, what its ads ask for. The data attributes name the career, role and
    fit for the tests."""
    d = c["demand"]
    whole = c["career"] == c["role"]
    fit = ah.pct_text(c["probability"])
    if d is not None:
        trend = ah.TREND_WORDS.get(d["trend"], d["trend"])
        demand = (f'<p class="cv-projline">{esc(ah.projection_text(d))}</p>'
                  f'<p class="cv-trend {TREND_ARROWS.get(d["trend"], "flat")}"><span class="arrow" aria-hidden="true"></span>'
                  f'<span>{esc(trend)}, {d["start_year"]}–{d["end_year"]}</span></p>')
    else:
        demand = ('<p class="cv-trend flat"><span class="arrow" aria-hidden="true"></span>'
                  '<span>No 2027 projection for a whole role</span></p>')
    chips = "".join(chip(sn.name(s)) for s in backing[:3])
    label = "Your skills that raised this fit most" if from_reasons else "Its ads ask for your"
    best = '<span class="best">Best fit</span>' if c["rank"] == 1 else ""
    return (f'<article class="cv-rank{" first" if c["rank"] == 1 else ""}" data-rank="{c["rank"]}" data-name="{esc(c["career"])}" '
            f'data-role="{"" if whole else esc(c["role"])}" data-fit="{esc(fit)}">'
            f'<div class="cv-rank-top"><span class="num">{c["rank"]}</span>{best}</div>'
            f'<h3>{esc(c["career"])}</h3>'
            f'<p class="cv-fitline"><span class="role">{esc(c["role"])} role</span><span class="sep" aria-hidden="true">·</span>'
            f'<span class="score"><b>{esc(fit)}</b> fit</span></p>'
            f'{meter(c["probability"], ah.fit_text(c["role"], c["probability"]))}{fit_help(c["role"], c["probability"])}'
            f'<div class="cv-demand">{demand}</div>'
            f'<p class="cv-label">{label}</p><div class="cv-chips">{chips or "–"}</div></article>')


def skill_across(cards, row, ads):
    """One of the student's skills across the three careers: how often each career's recent ads ask for it, and a
    star (with words) where it is one of the skills that raised that career's fit most (SHAP)."""
    items = []
    for c, share, star, n in zip(cards, row["shares"], row["reason"], ads):
        detail = f"in about {round(share / 100 * n):,} of its {n:,} recent ads" if n else "no recent ads"
        if star:
            detail += " · ★ one of your skills that raised this fit most"
        items.append((f"{c['rank']} · {c['career']}", share, detail))
    return bars(items)


def support_table(cards, rows, recent_from, recent_to):
    """Which of the student's skills each career's recent ads ask for (share of its ads), ★ = raised its fit most."""
    head = "".join(f'<th scope="col">{c["rank"]}. {esc(c["career"])}<small>{esc(ah.fit_text(c["role"], c["probability"]))}'
                   f'</small><small>% of its recent ads</small></th>' for c in cards)
    body = []
    for r in rows:
        cells = []
        for share, star in zip(r["shares"], r["reason"]):
            mark = ('<span class="cv-star" title="One of the skills that raised this career\'s fit most">★</span>'
                    '<span class="cv-sr"> (raised its fit most)</span>') if star else ""
            cells.append(f'<td><div class="cv-cell">{meter(share)}<b>{share:.0f}%{mark}</b></div></td>')
        body.append(f'<tr><td class="skill">{esc(sn.name(r["label"]))}</td>{"".join(cells)}</tr>')
    return (f'<div class="cv-matrix-wrap"><table class="cv-matrix"><caption class="cv-sr">Your skills and how often each career\'s '
            f'recent job ads ask for them</caption><thead><tr><th scope="col">Your skill</th>{head}</tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div><p class="cv-note">From each career\'s job ads in Luxembourg, '
            f'{esc(recent_from)} to {esc(recent_to)}. ★ = raised that career\'s fit most (SHAP).</p>')


def what_if_table(res):
    """'What if I learn this skill?' (17 Dec 2026): each broad role in either top 3, its fit now and with the skill
    (with its rank), and the change in percentage points. Entering or leaving the top 3 is said in words, not by colour
    alone; a fall is shown as a fall."""
    skill = sn.name(res["skill"])
    words = {"enters": "Enters your top 3", "leaves": "Leaves your top 3"}
    body = []
    for r in res["rows"]:
        tag = (f' <span class="cv-wi-tag cv-wi-{r["status"]}">{words[r["status"]]}</span>'   # a space: read apart
               if r["status"] in words else "")
        c = r["change"]
        trend = "up" if c and c > 0 else "down" if c and c < 0 else "same"
        rank_now = f' <small>#{r["rank_now"]}</small>' if r["rank_now"] else ""
        rank_after = f' <small>#{r["rank_after"]}</small>' if r["rank_after"] else ""
        body.append(f'<tr><th scope="row">{esc(r["role"])}{tag}</th><td>{ah.fit_cell(r["now"])}{rank_now}</td>'
                    f'<td>{ah.fit_cell(r["after"])}{rank_after}</td><td class="cv-wi-{trend}">{ah.change_cell(c)}</td></tr>')
    return (f'<div class="cv-matrix-wrap cv-wi-wrap"><table class="cv-matrix cv-wi">'
            f'<caption class="cv-sr">Estimated role fit now and with {esc(skill)}, by broad IT role</caption>'
            f'<thead><tr><th scope="col">Broad IT role</th><th scope="col">Fit now</th>'
            f'<th scope="col">With {esc(skill)}</th><th scope="col">Change <small>percentage points</small></th></tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


# ---------------------------------------------------------------- My skill gaps: evidence of a learning priority
def evidence(ev, item, opt):
    d = item["demand"]
    rows = [f'<div class="row"><span>Asked for in {ev["asking"]:,} of {ev["ads"]:,} recent {esc(opt["career"])} ads</span>'
            f'<b>{ev["share"]:.0f}%</b>{meter(ev["share"])}</div>']
    if ev["recent_all"] is not None:
        rows.append(f'<div class="row"><span>Share of all IT job ads, 2024 to mid-2026 (in demand from 3%)</span>'
                    f'<b>{ev["recent_all"]:.1f}%</b>{meter(min(100, ev["recent_all"] * 2))}</div>')
    words, _, _ = ah.category_badge(item["category"])
    trend = ah.TREND_WORDS.get(d["trend"], d["trend"])
    outlook = (f"2027 projection about {d['outlook']:.1f}% (likely {d['low']:.1f}–{d['high']:.1f}%)" if d["outlook"] is not None
               else "no 2027 projection (too rare in 2015–2022)")
    rows.append(f'<div class="row"><span>Market label <b style="font-weight:600;color:inherit">{esc(words)}</b>: long-run trend '
                f'{esc(trend.lower())} ({d["start"]:.1f}% in {d["start_year"]} → {d["end"]:.1f}% in {d["end_year"]}); {esc(outlook)}</span></div>')
    if ev["score"] is not None:
        rows.append(f'<div class="row"><span>Priority score {ev["score"]:.2f} = {ev["share"]:.0f}% of its ads × {ev["weight"]:g} '
                    f'(weight for “{esc(words.lower())}”), ranked {item["rank"]} on this list</span></div>')
    if ev["goes_with"]:
        pairs = "; ".join(f"{esc(sn.name(g))} ({n:,} ads together)" for g, n in ev["goes_with"])
        rows.append(f'<div class="row"><span>Appears with your {pairs}: a good starting point</span></div>')
    if sn.renamed(item["label"]):
        rows.append(f'<div class="row"><span>Name in the job data (ESCO): {esc(sn.formal(item["label"]))}</span></div>')
    return f'<div class="cv-evidence">{"".join(rows)}</div>'


def practice_task(s):
    """A saved skill's practice task in the learning plan, folded (a native disclosure, no rerun)."""
    return f'<details class="cv-help cv-task"><summary>Practice task</summary><p>{esc(s["activity"])}</p></details>'


def more_toggle(name, hidden):
    """A "Show N more" switch that needs no rerun: a checkbox and its label, read by theme.css (the rows it shows are
    always drawn, so nothing is worked out again and the page does not move)."""
    return (f'<div class="cv-more"><input type="checkbox" id="cv-more-{name}" class="cv-more-box">'
            f'<label for="cv-more-{name}"><span class="show">Show {hidden} more</span><span class="hide">Show fewer</span></label></div>')


# ---------------------------------------------------------------- Jobs beyond IT
# A plain icon by the job's MASCO 2020 major group (the first digit of its code); drawn by theme.css.
JOB_ICONS = {"1": "lead", "2": "study", "3": "tool", "4": "desk", "5": "shop", "7": "tool", "8": "tool"}


def job_card_head(j):
    icon = JOB_ICONS.get(str(j["masco"]["code"])[:1], "work")
    return (f'<article class="cv-job" data-rank="{j["rank"]}" data-name="{esc(j["occupation"])}">'
            f'<span class="cv-job-ico {icon}" aria-hidden="true"></span><h3>{esc(j["occupation"])}</h3></article>')


JOB_CHIPS = 3      # skill tags on a job card; the rest are under View details


def job_card_skills(j, start_year, end_text):
    """The student's skills the job's ads mention (the first three), with the share of its ads that mention each:
    observed in the ads, not a prediction."""
    shown, more = j["asks"][:JOB_CHIPS], len(j["asks"][JOB_CHIPS:])
    chips = "".join(f'<span class="cv-chip cv-share" data-share="{s:.0f}">{esc(sn.name(lab))}<b>{s:.0f}%</b></span>'
                    for lab, s in shown)
    extra = f'<span class="cv-more-tags">+{more} more in View details</span>' if more else ""
    return (f'<div class="cv-asks" data-job="{j["rank"]}" data-skills="{len(j["asks"])}"><p class="cv-label">Your skills its ads mention</p>'
            f'<div class="cv-chips">{chips}{extra}</div><p class="cv-foot">% of its {j["ads"]:,} job ads in Luxembourg that '
            f'mention the skill, {esc(start_year)} to {esc(end_text)}</p></div>')


def bars(rows):
    """[(label, %, detail text)] as labelled bars."""
    items = "".join(f'<div class="cv-bar-row"><div class="top"><span>{esc(lab)}</span><b>{pct:.0f}%</b></div>{meter(pct)}'
                    f'<small>{esc(detail)}</small></div>' for lab, pct, detail in rows)
    return f'<div class="cv-bars">{items}</div>'


# ---------------------------------------------------------------- About
def journey(steps):
    """[(image, title, text)] as the student's path through the app, joined by arrows."""
    out = []
    for i, (image, title, text) in enumerate(steps):
        if i:
            out.append('<span class="cv-journey-arrow" aria-hidden="true"></span>')
        out.append(f'<div class="cv-journey-step" role="listitem"><img src="{static(image)}" alt="" width="64" height="64" '
                   f'draggable="false"><div><b>{esc(title)}</b><span>{esc(text)}</span></div></div>')
    return f'<div class="cv-journey" role="list" aria-label="How Carevolve works">{"".join(out)}</div>'
