"""The career report and "Copy my plan" (15 Dec 2026, master prompt improvement 3; RO3).

"Download career report" gives an A4 PDF (carevolve/reporting/career_report.py, made in memory) of what the screens show: the
student's skills, the top 3 careers with their broad roles and fits, the target career (the one last chosen on My
skill gaps, else the first career) and its demand, the skills to learn first with their reasons and ties, and the
saved learning plan with its practice tasks. It sits in the learning plan on My skill gaps and under the career
cards on My careers.

The report is made again on every run from the session's current results, so a download always matches the screen:
after a skill change, a new target career, a plan edit or a reset the button already holds the new report. Nothing
is written to disk or kept for other sessions; Streamlit holds the file in memory for this session only, to serve the
download. The report holds no resume text, file name or contact details.

"Copy my plan" copies the saved plan as text only when pressed (the browser's clipboard, with the older copy command
as a second try); the same text is under "My plan as text" to select by hand if copying is blocked.
"""
import datetime
import json

import streamlit as st

import common
from carevolve import services as ah
from carevolve.reporting import career_report
from carevolve.services import learning
from carevolve.domain import skill_names as sn

FILE_NAME = "carevolve-career-report.pdf"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December"]


def _target(cards, assets):
    """The target career: the one last chosen on My skill gaps, else the student's first career."""
    options = ah.career_options(cards, assets)
    want = st.session_state.get(common.GAP_LAST_KEY)
    return options[want] if want in options else options[next(iter(options))]


def _gaps(opt, result, skills):
    """The two gap lists, as My skill gaps shows them (no screen element is drawn here)."""
    if opt["rank"] is not None and opt["career"] in result["result"]["gaps"]:
        return result["result"]["gaps"][opt["career"]]
    return common.gaps_for(tuple(sorted(skills)), opt["role"], opt["group"])


def report_data(today=None):
    """Plain values for the report, from the same results the screens use."""
    a, fig, skills = common.load_assets(), common.figures(), common.skills()
    result = common.result_for(tuple(sorted(skills)))
    cards = result["cards"]
    opt = _target(cards, a)
    plan = common.plan()
    today = today or datetime.date.today()

    careers = []
    for c in cards:
        d = c["demand"]
        backing = list(c["reasons"]) or [lab for lab, _ in c["asks"]][:2]
        careers.append({
            "rank": c["rank"], "career": c["career"], "role": c["role"], "probability": c["probability"],
            "fit_line": ah.fit_text(c["role"], c["probability"]), "fit_meaning": ah.fit_meaning(c["role"], c["probability"]),
            "projection": f"{ah.projection_text(d)} (likely {d['low']:.1f}–{d['high']:.1f}%)" if d else None,
            "trend": f"{ah.TREND_WORDS.get(d['trend'], d['trend'])}, {d['start_year']}–{d['end_year']}" if d else None,
            "reasons": [sn.name(s) for s in backing[:3]], "reasons_kind": "raised" if c["reasons"] else "asks",
            "notes": list(c["notes"])})

    card = next((c for c in cards if c["career"] == opt["career"]), None)
    demand = card["demand"] if card else ah.career_demand(opt["career"], a)
    m = card["masco"] if card else ah.masco_for_career(opt["role"], opt["group"], a)
    target = {"career": opt["career"], "role": opt["role"], "rank": opt["rank"],
              "fit_line": (f"Your #{opt['rank']} career · {ah.fit_text(opt['role'], opt['probability'])}"
                           if opt["rank"] is not None else None),
              "demand": list(ah.demand_text(demand)) if demand else [],
              "masco": f"{m['title']} (MASCO 2020 code {m['code']})" if m else None,
              "ads": ah.career_ads(opt["role"], opt["group"], a)}

    gaps = _gaps(opt, result, skills)
    saved = set(plan.get(opt["career"], []))
    priorities = []
    for kind, title in ah.GAP_LISTS.items():
        items = ah.gap_items(gaps[kind], skills, a)
        ranks = ah.tie_ranks(items)
        tied = {r for r in ranks if ranks.count(r) > 1}
        first = ah.first_shown(items)
        rows = []
        for it, r in zip(items[:first], ranks[:first]):
            ev = ah.gap_evidence(it, opt, a)
            reason = f"Asked for in {ev['share']:.0f}% of its {ev['ads']:,} recent job ads"
            if it["goes_with"]:
                reason += f"; goes with your {ah.join_words(sn.name(g) for g in it['goes_with'])}"
            rows.append({"rank": r, "tied": r in tied, "name": sn.name(it["label"]),
                         "label": ah.category_badge(it["category"])[0], "reason": reason + ".",
                         "saved": it["label"] in saved})
        priorities.append({"title": title, "items": rows})

    plan_rows = []
    for career, labels in plan.items():
        items = []
        for lab in labels:
            s = learning.suggestion(lab, career)
            items.append({"name": sn.name(lab), "activity": s["activity"], "link": s["link"],
                          "done": common.activity_done(career, lab)})
        plan_rows.append({"career": career, "items": items})

    return {"made": f"{today.day} {MONTHS[today.month - 1]} {today.year}", "ads": a["ads"],
            "period": f"{ah.month_text(a['period'][0])} to {ah.month_text(a['period'][1])}",
            "recent": f"{a['recent'][:4]} to {ah.month_text(a['period'][1])}",
            "method": fig["method"], "range": fig["range"], "coverage": fig["coverage"],
            "coverage_years": fig.get("coverage_years") or "2024 to July 2026",
            "skills": [common.my_name(s) for s in skills],
            "implied": [f"{sn.name(added)}, because you know {ah.join_words(common.my_name(b) for b in because)}"
                        for added, because in ah.implied_notes(skills, a)],
            "careers": careers, "target": target, "priorities": priorities, "plan": plan_rows}


def _copy_button(text):
    """A button that copies the plan only when pressed; says so, or where to select it by hand if copying is blocked."""
    page = """<!doctype html><html><head><style>
body{margin:0;font-family:"Avenir Next","Segoe UI","Helvetica Neue",system-ui,-apple-system,sans-serif}
button{box-sizing:border-box;width:100%;min-height:40px;border:1px solid #d3e2d7;border-radius:8px;background:#fff;
color:#102f29;font:600 15px/1.2 inherit;cursor:pointer}
button:hover{border-color:#087356;color:#087356}
button:focus-visible{outline:3px solid #2f8267;outline-offset:2px}
p{font-size:13px;color:#4a6259;margin:4px 2px 0;min-height:17px}
textarea{position:absolute;left:-9999px;top:0;width:1px;height:1px}
</style></head><body>
<button id="b" type="button">Copy my plan</button><p id="m" role="status" aria-live="polite"></p>
<textarea id="t" readonly tabindex="-1" aria-hidden="true"></textarea>
<script>
const text = /*TEXT*/null;
function working() {   /* the app is working out a change: this button still has the plan from before it */
  try { const s = window.parent.document.querySelector('[data-testid="stApp"]').getAttribute("data-test-script-state");
        return s === "running" || s === "rerunRequested"; } catch (e) { return false; }
}
document.getElementById("b").addEventListener("click", async () => {
  if (working()) { document.getElementById("m").textContent = "Your plan is being updated: press again in a moment."; return; }
  let ok = false;
  try { await navigator.clipboard.writeText(text); ok = true; } catch (e) {}
  if (!ok) { try { const t = document.getElementById("t"); t.value = text; t.select(); ok = document.execCommand("copy"); } catch (e) {} }
  document.getElementById("m").textContent = ok ? "Copied. Paste it into your notes." :
    "Copying is blocked here: open 'My plan as text' below and select it.";
});
</script></body></html>"""
    st.iframe(page.replace("/*TEXT*/null", json.dumps(text)), height=68)


def actions(where):
    """The report's download button (and, in the learning plan, "Copy my plan")."""
    data = report_data()
    st.download_button(
        "Download career report", data=career_report.build(data), file_name=FILE_NAME, mime="application/pdf",
        icon=":material/download:", key=f"report_{where}", on_click="ignore", width="stretch",
        type="primary" if where == "plan" else "secondary",
        help="A PDF (A4) of your skills, top careers, skills to learn and learning plan, made in memory from the "
             "results on this screen. The file stays on your device.")
    if where == "plan" and data["plan"]:
        text = career_report.plan_text(data)
        _copy_button(text)
        with st.expander("My plan as text"):
            st.code(text, language=None, wrap_lines=True)
