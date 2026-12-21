"""Screenshots of every screen of the Carevolve prototype, for the thesis (Phase 9 Steps 5 and 6).

Starts the app on a spare port, opens each screen in headless Google Chrome (a new, empty profile in a temporary
folder, never your own Chrome data), and saves full-page PNG files in reports/app_screenshots/final/.
Run from the project folder:

    .venv/bin/python tests/screenshots.py

Needs Google Chrome; set CHROME=/path/to/chrome if it is not in the usual macOS place. The example students are
opened with links such as /my_careers?example=data (see EXAMPLE_KEYS in src/app_helpers.py). Pictures 15 and 16 choose
'Upload resume' on My skills and upload the fictional sample resume tests/fixtures/resumes/data_student.pdf
(tests/resume_fixtures.py) through the real upload box, as the browser's file picker does; reading a PDF needs pypdf, so
run this with the project's .venv.

A full-page picture is taken by making the window as tall as the page. Since 17 Dec 2026 the homepage pictures are
window-sized instead (01 the welcome, 20 the sections below it): in a window as tall as the page the welcome stacks
the film under the text, which is not how a student sees it at 1440 x 900; the film is paused at 5 s first (the frame
of the approved design), so the pictures are the same each time. Picture 18 runs "What if I learn this skill?" for
Data models, and picture 19 shows the dialog that asks before an example replaces a student's work (window size: the
dialog stays in the window).
"""
import asyncio
import base64
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from tornado.websocket import websocket_connect  # installed with Streamlit

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "app_screenshots" / "final"
FIXTURES = ROOT / "tests" / "fixtures" / "resumes"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
APP_PORT, DEBUG_PORT = 8599, 9333
WIDTH, MIN_HEIGHT = 1440, 900


def expand(title, nth=None):
    """JavaScript that opens the closed sections whose title contains `title` (all of them, or only the nth)."""
    pick = "s" if nth is None else f"s.slice({nth}, {nth + 1})"
    return (f"(() => {{ const s = [...document.querySelectorAll('summary')].filter(x => x.innerText.includes({title!r})); "
            f"{pick}.forEach(x => x.click()); return s.length; }})()")


STUDIO = "document.querySelector('iframe[src*=\"skill_studio\"]').contentDocument"


def type_in_search(text):
    """JavaScript that types `text` into the skill studio's search box, so the matching skills are listed (Step 6, T1-3)."""
    return (f"(() => {{ const d = {STUDIO}; const q = d.getElementById('q'); q.focus(); q.value = {text!r}; "
            "q.dispatchEvent(new Event('input', {bubbles: true})); return true; })()")


def filter_studio(kind, area):
    """JavaScript that picks a type of skill and an area in the skill studio."""
    return (f"(() => {{ const d = {STUDIO}; d.querySelector('.kind[data-kind=\"{kind}\"]').click(); "
            f"const a = d.getElementById('area'); a.value = {area!r}; a.dispatchEvent(new Event('change', {{bubbles: true}})); "
            "return a.value; })()")


def upload(name):
    """Choose 'Upload resume' on My skills, give a sample resume to its upload box, then wait for the review."""
    return ("upload", FIXTURES / name, "Review the skills we found")


def press(selector, then):
    """Press a button, wait until the resume pane says `then`, and wait for the message at the bottom of the window to go."""
    return ("press", selector, then)


def click(element, then, what):
    """Click an element (JavaScript that finds it) with the mouse, as a student would, then wait until `then` is true."""
    return ("click", element, then, what)


def button(text):
    """JavaScript that finds the visible button that says `text` (its text also holds the icon's name)."""
    return (f"[...document.querySelectorAll('button')].find(b => b.offsetParent !== null && "
            f"b.getBoundingClientRect().width > 0 && b.innerText.includes({text!r}))")


def type_text(text):
    """Type `text` into the box that has the keyboard focus."""
    return ("type", text)


def film_at(seconds):
    """Wait until the homepage film plays, pause it with its own button and move it to `seconds` with its seek bar."""
    return ("film", seconds)


def tab(n):
    """JavaScript that opens the nth tab (counting from 0) of the first row of tabs."""
    return f"(() => {{ const t = document.querySelectorAll('[role=tab]')[{n}]; if (t) t.click(); return !!t; }})()"


CARD = ".st-key-cv-import"
UPLOAD_MODE = ("(() => { const l = [...document.querySelectorAll('[data-testid=stRadio] label')]"
               ".find(x => x.innerText.includes('Upload resume')); if (l) l.click(); return !!l; })()")
PROFILE_MENU = ("(() => { const b = document.querySelector('[data-testid=stPopover] button'); if (b) b.click(); "
                "return !!b; })()")

# Scroll the homepage so 'How it works' sits under the top bar; the sections rise into view as they come up.
TO_SECTIONS = ("(() => { const h = [...document.querySelectorAll('[data-testid=stMain] *')].find(e => "
               "e.children.length === 0 && e.innerText && e.innerText.trim() === 'How it works'); if (!h) return false; "
               "const m = document.querySelector('[data-testid=stMain]'); m.style.scrollBehavior = 'auto'; "
               "m.scrollTop += h.getBoundingClientRect().top - 110; return true; })()")
NAV_HOME = "[...document.querySelectorAll('a[data-testid=stTopNavLink]')].find(a => a.innerText.trim() === 'Home')"
WHAT_IF = "[...document.querySelectorAll('summary')].find(s => s.innerText.includes('What if I learn this skill?'))"
WHAT_IF_BOX = "document.querySelector('.st-key-whatif_skill [data-baseweb=select]')"
OPTION = "[...document.querySelectorAll('[role=option]')].find(o => o.innerText.trim() === 'Data models')"
DIALOG = "!!document.querySelector('[role=dialog]') && document.querySelector('[role=dialog]').getBoundingClientRect().width > 0"

# name, address, actions: one picture per screen and per case worth showing in the thesis
SHOTS = [
    ("01_home", "/", [film_at(5)]),                         # the welcome, at the window size it was designed for
    ("02_my_skills_empty", "/my_skills", []),
    ("03_my_skills_example_student", "/my_skills?example=data", []),
    ("04_my_skills_filter_by_type_and_area", "/my_skills?example=data", [filter_studio("Technical", "Data & AI")]),
    ("05_my_careers_locked", "/my_careers", []),
    ("06_my_careers_data_student", "/my_careers?example=data", []),
    ("07_my_careers_more_details", "/my_careers?example=data", [expand("More details", 0)]),
    ("08_my_careers_small_role", "/my_careers?example=network", [tab(1)]),   # the small role's own tab
    ("09_my_skill_gaps_data_student", "/my_skill_gaps?example=data", [expand("Why this skill", 0)]),
    ("10_my_skill_gaps_declining_skill", "/my_skill_gaps?example=web", []),
    ("11_jobs_beyond_it_data_student", "/other_jobs?example=data", [expand("View details", 0)]),
    ("12_jobs_beyond_it_none", "/other_jobs?example=cs", []),
    ("13_about", "/about", []),
    ("14_my_skills_search_html", "/my_skills", [type_in_search("HTML")]),   # Step 6, case T1-3: the everyday name finds the skill
    # (before the fix: ../09_step6_search_html_before_fix.png)
    ("15_my_skills_resume_review", "/my_skills", [upload("data_student.pdf")]),          # resume import: the review
    ("16_my_skills_resume_added", "/my_skills", [upload("data_student.pdf"),            # ... and after 'Add 14 new skills'
                                                 press(".st-key-resume_add button", "You now have")]),
    ("17_my_careers_profile_menu", "/my_careers?example=data", [PROFILE_MENU]),        # the profile, since 14 Dec 2026
    ("18_my_careers_what_if", "/my_careers?example=data",                              # since 17 Dec 2026
     [click(WHAT_IF, "!!document.querySelector('.st-key-whatif_skill')", "What if I learn this skill?"),
      click(WHAT_IF_BOX, "!!document.activeElement && !!document.activeElement.closest('.st-key-whatif_skill')",
            "the skill box"), type_text("Data models"),
      click(OPTION, f"!{button('Simulate impact')}.disabled", "Data models"),
      click(button("Simulate impact"), "!!document.querySelector('table.cv-wi')", "Simulate impact")]),
    ("19_home_replace_profile_dialog", "/my_skill_gaps?example=data",                  # since 17 Dec 2026
     [click(button("Save to my plan"), "!!" + button("Saved to my plan"), "Save to my plan"),
      click(NAV_HOME, "!!document.querySelector('.st-key-cv-hero')", "Home in the top bar"), film_at(5),
      click(button("Try an example"), DIALOG, "Try an example")]),
    ("20_home_how_it_works", "/", [film_at(5), TO_SECTIONS]),                         # below the welcome
]
# Window-size pictures (1440 x 900): a dialog stays in the window, and the homepage's welcome changes its layout in a
# window as tall as the page (the film goes under the text), so the homepage is shown as a student sees it.
WINDOW_ONLY = {"01_home", "19_home_replace_profile_dialog", "20_home_how_it_works"}

# The whole page, with the note at its foot (since 14 Dec 2026 the bottom padding is small, and none on Home).
PAGE_HEIGHT = ("(() => { const b = document.querySelector('[data-testid=stMainBlockContainer]'); "
               "return b ? b.scrollHeight : 0; })()")
# Back to the top of the page (a search box that takes the focus scrolls the page down; Streamlit scrolls an inner box).
TO_TOP = ("(() => { document.querySelectorAll('*').forEach(e => { if (e.scrollTop) e.scrollTop = 0; }); "
          "window.scrollTo(0, 0); return true; })()")


def wait_for(url, seconds=60):
    for _ in range(int(seconds / 0.25)):
        try:
            return urllib.request.urlopen(url, timeout=2).read()
        except Exception:
            time.sleep(0.25)
    raise RuntimeError(f"no answer from {url}")


async def take(ws_url, base):
    ws = await websocket_connect(ws_url, max_message_size=500 * 1024 * 1024)
    n = [0]

    async def cmd(method, **params):
        n[0] += 1
        me = n[0]
        await ws.write_message(json.dumps({"id": me, "method": method, "params": params}))
        while True:
            msg = json.loads(await ws.read_message())
            if msg.get("id") == me:
                return msg.get("result", msg)

    async def js(expr):
        return (await cmd("Runtime.evaluate", expression=expr, returnByValue=True)).get("result", {}).get("value")

    async def until(expr, what, seconds=40):
        for _ in range(int(seconds / 0.25)):
            if await js(expr):
                return
            await asyncio.sleep(0.25)
        raise RuntimeError(f"timed out waiting for {what}")

    async def card_says(text):
        await until(f"(document.querySelector('{CARD}') || {{innerText: ''}}).innerText.includes({json.dumps(text)})",
                    f"the card to say {text!r}")

    async def act(a):
        if isinstance(a, str):
            await js(a)
        elif a[0] == "upload":
            await js(UPLOAD_MODE)
            await until(f"!!document.querySelector('{CARD}') && document.querySelector('{CARD}').offsetParent !== null",
                        "the resume pane to show")
            doc = await cmd("DOM.getDocument", depth=-1, pierce=True)
            box = await cmd("DOM.querySelector", nodeId=doc["root"]["nodeId"], selector=f"{CARD} input[type=file]")
            await cmd("DOM.setFileInputFiles", files=[str(a[1])], nodeId=box["nodeId"])
            await card_says(a[2])
        elif a[0] == "click":
            await until(f"!!({a[1]})", a[3])
            await js(f"(() => {{ const e = {a[1]}; if (e) e.scrollIntoView({{block: 'center', behavior: 'instant'}}); }})()")
            await asyncio.sleep(0.6)
            box = await js(f"(() => {{ const e = {a[1]}; if (!e) return null; const r = e.getBoundingClientRect(); "
                           "return [r.x + r.width / 2, r.y + r.height / 2]; })()")
            if not box:
                raise RuntimeError(f"nothing to click: {a[3]}")
            for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
                await cmd("Input.dispatchMouseEvent", type=kind, x=box[0], y=box[1], button="left", clickCount=1)
            await until(a[2], f"the result of {a[3]}")
        elif a[0] == "type":
            await cmd("Input.insertText", text=a[1])
        elif a[0] == "film":
            video = "document.querySelector('.cv-film-video')"
            await until(f"(() => {{ const v = {video}; return !!v && !v.paused && v.readyState >= 2; }})()",
                        "the film to play", 60)
            await js("document.querySelector('.cv-film-toggle').click()")
            await js(f"(() => {{ const s = document.querySelector('.cv-film-seek'); s.value = {a[1]}; "
                     "['input', 'change'].forEach(t => s.dispatchEvent(new Event(t, {bubbles: true}))); })()")
            await until(f"(() => {{ const v = {video}; return v.paused && !v.seeking && v.readyState >= 2 && "
                        f"Math.abs(v.currentTime - {a[1]}) < 0.05; }})()", f"the film at {a[1]} s")
        elif a[0] == "press":
            await js(f"document.querySelector({json.dumps(a[1])}).click()")
            await card_says(a[2])
            await until("!document.querySelector('[data-testid=stToast]')", "the message to go", 20)

    for name, address, actions in SHOTS:
        await cmd("Emulation.setDeviceMetricsOverride", width=WIDTH, height=MIN_HEIGHT, deviceScaleFactor=1, mobile=False)
        await cmd("Page.navigate", url=base + address)
        for _ in range(240):                                   # until Streamlit has drawn the screen's title
            if await js("(document.querySelector('h1') || {}).innerText || ''"):
                break
            await asyncio.sleep(0.25)
        await asyncio.sleep(3)                                 # charts and fonts
        for a in actions:
            await act(a)
            await asyncio.sleep(1.5)
        height = MIN_HEIGHT if name in WINDOW_ONLY else max(MIN_HEIGHT, int(await js(PAGE_HEIGHT) or 0))
        if name not in WINDOW_ONLY:
            await cmd("Emulation.setDeviceMetricsOverride", width=WIDTH, height=height, deviceScaleFactor=1, mobile=False)
            await asyncio.sleep(2)                             # let the page lay itself out at the new height
            await js(TO_TOP)
        await asyncio.sleep(0.5)
        shot = await cmd("Page.captureScreenshot", format="png")
        (OUT / f"{name}.png").write_bytes(base64.b64decode(shot["data"]))
        print(f"saved {name}.png ({WIDTH} x {height})")


def main():
    if importlib.util.find_spec("pypdf") is None:
        sys.exit("Pictures 15 and 16 upload a PDF resume, which needs pypdf: run .venv/bin/python tests/screenshots.py")
    OUT.mkdir(parents=True, exist_ok=True)
    app = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app/Home.py", "--server.port", str(APP_PORT),
                            "--server.headless", "true"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with tempfile.TemporaryDirectory() as profile:
        chrome = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--use-mock-keychain", "--no-first-run",
                                   "--no-default-browser-check", "--disable-extensions", f"--user-data-dir={profile}",
                                   f"--remote-debugging-port={DEBUG_PORT}", "--remote-allow-origins=*", "--hide-scrollbars",
                                   "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            wait_for(f"http://localhost:{APP_PORT}/_stcore/health")
            tabs = json.loads(wait_for(f"http://127.0.0.1:{DEBUG_PORT}/json"))
            ws_url = [t for t in tabs if t["type"] == "page"][0]["webSocketDebuggerUrl"]
            asyncio.run(take(ws_url, f"http://localhost:{APP_PORT}"))
        finally:
            chrome.terminate()
            app.terminate()
            chrome.wait(10)
            app.wait(10)
    print(f"{len(SHOTS)} screenshots in {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
