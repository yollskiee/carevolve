"""Tests of the unified top bar and the repeatable scroll reveal (16 Dec 2026, from the user's brief; RO3).

The top bar: one design on all six screens, with the homepage's top bar as the reference (the light logo, the six
screens as words in warm white, the current one underlined in lime, no icons and no pill). Over the homepage's film it
stays translucent; on the other five screens it is solid forest green (#041F19). Its sizes do not depend on the
screen, so nothing moves when the student changes screen. On a phone Streamlit's page menu opens in a side panel,
which now looks the same. What Python can check here is the stylesheet: one set of top-bar rules for every screen, and
Home's rules changing only the background.

The reveal: the homepage's sections fade in and rise into view each time they come up from below, not only the first
time. A section goes back to waiting only once it has gone completely below the window; between the line where it is
shown and the line where it is set back nothing changes, so small scroll movements cannot make it flicker. A section
that holds the keyboard focus is always shown, and with reduced motion nothing is hidden. The rule itself
(motion.js, reveal) is run here in Node with a stand-in page; the real page (Chrome: replays, fast scrolling, the keyboard,
the film still playing, page changes, window sizes) was checked in the browser (docs/carevolve-progress.md).

Run with the other tests:   .venv/bin/python -m unittest discover -s tests
"""
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_app import ROOT  # noqa: E402

APP_DIR = ROOT / "app"
CSS = (APP_DIR / "assets" / "theme.css").read_text(encoding="utf-8")
MOTION = (APP_DIR / "assets" / "motion.js").read_text(encoding="utf-8")


def section(title):
    """One section of theme.css, from its '/* ----' header line to the next one."""
    start = CSS.rindex("/* ------", 0, CSS.index(title))
    return start, CSS[start:CSS.index("/* ------", start + 10)]


_TOP_AT, TOP_CSS = section("the top bar: one design on all six screens")
_HOME_AT, HOME_CSS = section("homepage: the approved V3 welcome")
REVEAL_JS = MOTION[MOTION.index("const SHOW_LINE"):MOTION.index("function paint")]
TOP_BAR = re.compile(r"stHeader|stToolbar|stTopNavLink|stHeaderLogo|stExpandSidebarButton|rc-overflow")
INK, LIME, TEXT, WHITE = (4, 31, 25), (197, 248, 156), (246, 243, 234), (255, 255, 255)
SCREENS = ["Home", "My skills", "My careers", "My skill gaps", "Jobs beyond IT", "About"]


def rules(css):
    """(position of its '{', selector, declarations) of every rule; comments are blanked first, so positions stay true."""
    css = re.sub(r"/\*.*?\*/", lambda m: " " * len(m.group(0)), css, flags=re.S)
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        yield m.end(1), " ".join(m.group(1).split()), m.group(2)


def declarations(body):
    return {k.strip(): v.strip() for k, v in (d.split(":", 1) for d in body.split(";") if ":" in d)}


def rule(selector, css=TOP_CSS):
    """The declarations of the rule with exactly this selector (the first one, if there are several)."""
    found = [d for _, s, d in rules(css) if s == selector]
    if not found:
        raise AssertionError(f"no rule for {selector}")
    return declarations(found[0])


def colour(hex_text):
    h = hex_text.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def over(top, alpha, below):
    return tuple(alpha * t + (1 - alpha) * b for t, b in zip(top, below))


def contrast(a, b):
    def lum(rgb):
        c = [v / 255 for v in rgb]
        c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def variable(name):
    return re.search(re.escape(name) + r":\s*([^;]+);", TOP_CSS).group(1).strip()


class TopBar(unittest.TestCase):
    def test_six_screens_in_the_top_bar(self):
        src = (APP_DIR / "Home.py").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'st\.Page\("[^"]+", title="([^"]+)"', src), SCREENS)
        self.assertIn('st.navigation(pages, position="top")', src)

    def test_one_design_for_all_six_screens(self):
        """No top-bar rule is tied to one screen except Home's two, and those change only the background, so the
        height, logo, links, spacing and alignment are the same everywhere: nothing moves when the screen changes."""
        home_only = []
        for at, selector, body in rules(CSS):
            if not TOP_BAR.search(selector):
                continue
            if ".stApp:has(" in selector or "st-key-" in selector:
                home_only.append((selector, body))
                self.assertTrue(_HOME_AT <= at < _HOME_AT + len(HOME_CSS), selector)
            else:
                self.assertTrue(_TOP_AT <= at < _TOP_AT + len(TOP_CSS), f"a top-bar rule outside its section: {selector}")
        self.assertEqual([s for s, _ in home_only],
                         ['.stApp:has(.st-key-cv-hero) [data-testid="stHeader"]',
                          'html[data-cv-scrolled] .stApp:has(.st-key-cv-hero) [data-testid="stHeader"]'])
        for _, body in home_only:
            self.assertLessEqual(set(declarations(body)), {"background", "backdrop-filter", "-webkit-backdrop-filter"})

    def test_solid_forest_green_on_the_other_screens(self):
        self.assertEqual(colour(variable("--h-ink")), INK)                  # #041F19
        header = rule('[data-testid="stHeader"]')
        self.assertEqual(header["background"], "var(--h-ink)")
        self.assertEqual((header["backdrop-filter"], header["-webkit-backdrop-filter"]), ("none", "none"))
        self.assertEqual(header["height"], "var(--h-bar)")
        self.assertNotIn("position", header)                              # Streamlit keeps it fixed at the top

    def test_translucent_over_the_film_on_home(self):
        self.assertEqual(rule('.stApp:has(.st-key-cv-hero) [data-testid="stHeader"]', HOME_CSS)["background"],
                         "rgba(4, 31, 25, .42)")
        scrolled = rule('html[data-cv-scrolled] .stApp:has(.st-key-cv-hero) [data-testid="stHeader"]', HOME_CSS)
        self.assertEqual(scrolled["background"], "rgba(4, 31, 25, .92)")
        self.assertIn("blur(14px)", scrolled["-webkit-backdrop-filter"])  # Safari's name for it too
        self.assertIn("'data-cv-scrolled'", MOTION)

    def test_the_light_logo_everywhere(self):
        """Streamlit draws the logo given to st.logo (the dark wordmark, kept for a rollback); the stylesheet shows the
        light wordmark in its place, in the top bar and in the phone menu, on every screen."""
        for selector in ('[data-testid="stHeaderLogo"]', '[data-testid="stSidebarLogo"]'):
            css = TOP_CSS if "Header" in selector else CSS
            found = rule(selector, css)
            self.assertIn('url("app/static/logo-light.png")', found["background"], selector)
            self.assertEqual(found["object-position"], "-99999px 0", selector)   # the dark image moves out of sight
        with Image.open(APP_DIR / "static" / "logo-light.png") as light, Image.open(APP_DIR / "static" / "logo.png") as dark:
            self.assertEqual(light.size, dark.size)

            def brightness(im):
                px = [p for p in im.convert("RGBA").getdata() if p[3] > 200]
                return sum(0.2126 * r + 0.7152 * g + 0.0722 * b for r, g, b, _ in px) / 255 / len(px)
            self.assertGreater(brightness(light), 0.8)
            self.assertLess(brightness(dark), 0.3)
        self.assertEqual(rule('[data-testid="stHeaderLogo"]')["height"], "clamp(32px, calc(50 * var(--hp)), 58px)")

    def test_words_in_white_with_a_lime_underline_no_icons_no_pill(self):
        link = rule('[data-testid="stTopNavLink"]')
        self.assertEqual(link["background"], "transparent !important")   # no pill behind the current screen
        self.assertEqual(link["color"], "rgba(246, 243, 234, .9)")         # warm white
        self.assertEqual(rule('[data-testid="stTopNavLink"] > span:first-child:has([data-testid="stIconMaterial"])')["display"],
                         "none")                                          # no icons
        line = rule('[data-testid="stTopNavLink"]::after')
        self.assertEqual((line["background"], line["height"], line["opacity"]), ("var(--h-lime)", "3px", "0"))
        current = rule('[data-testid="stTopNavLink"][aria-current="page"]')
        self.assertEqual((current["color"], current["font-weight"]), ("#fff", "600"))
        self.assertEqual(rule('[data-testid="stTopNavLink"][aria-current="page"]::after'), {"opacity": "1", "transform": "none"})
        self.assertEqual(colour(variable("--h-lime")), LIME)
        self.assertEqual(colour(variable("--h-text")), TEXT)
        nav = [body for _, s, body in rules(CSS) if "NavLink" in s]
        for body in nav:                                                  # no mint and no rounded pill anywhere
            self.assertNotIn("--cv-mint", body)
            self.assertNotIn("999px", body)

    def test_sizes_follow_the_homepage_design(self):
        self.assertEqual(variable("--h-bar"), "max(60px, calc(94 * min(var(--hp), 1.15px)))")
        self.assertEqual(variable("--h-inset"), "max(20px, calc(90 * var(--hp)))")
        link = rule('[data-testid="stTopNavLink"]')
        self.assertEqual(link["font-size"], "clamp(15px, calc(24 * var(--hp)), 27px)")
        self.assertEqual(link["padding"], ".55rem calc(36 * var(--hp)) !important")
        # a narrow or upright window: a 60px bar, smaller links and logo; the same query as the homepage's stacked layout
        query = "@media (max-width: 900px), (max-aspect-ratio: 5/4) {"
        self.assertIn(query, HOME_CSS)
        narrow = TOP_CSS[TOP_CSS.index(query):]
        narrow = narrow[:narrow.index("\n}\n")]
        for text in ("--h-bar: 60px;", "font-size: 14px;", '[data-testid="stHeaderLogo"] { height: 32px; }'):
            self.assertIn(text, narrow)

    def test_content_starts_below_the_bar_on_every_screen(self):
        """The bar's height is one variable: the screens, the sticky panels and About's jump targets start below it."""
        self.assertIn("--cv-bar: var(--h-bar);", CSS)
        self.assertEqual(rule('[data-testid="stMainBlockContainer"]')["padding"],
                         "calc(var(--h-bar) + 18px) var(--cv-gutter) 2.5rem")
        self.assertIn("position: sticky; top: calc(var(--h-bar) + 16px);", CSS)
        self.assertIn("scroll-margin-top: calc(var(--h-bar) + 30px);", CSS)

    def test_keyboard_focus_is_visible(self):
        for selector in ('[data-testid="stTopNavLink"]:focus-visible', '[data-testid="stHeader"] button:focus-visible'):
            self.assertEqual(rule(selector)["outline"], "2px solid var(--h-lime) !important", selector)
        self.assertEqual(rule('[data-testid="stSidebarNavLink"]:focus-visible, '
                              '[data-testid="stSidebarCollapseButton"] button:focus-visible', CSS)["outline"],
                         "2px solid var(--h-lime) !important")

    def test_phone_menu_looks_like_the_top_bar(self):
        """Below 768px Streamlit puts the six screens in a side panel, opened from a button in the top bar."""
        self.assertEqual(rule('[data-testid="stSidebar"]', CSS)["background"], "var(--h-ink)")
        link = rule('[data-testid="stSidebarNavLink"]', CSS)
        self.assertEqual((link["min-height"], link["background"]), ("44px", "transparent !important"))
        self.assertEqual(rule('[data-testid="stSidebarNavLink"] > span:first-child:has([data-testid="stIconMaterial"])', CSS),
                         {"display": "none"})
        self.assertEqual(rule('[data-testid="stSidebarNavLink"][aria-current="page"] > span:last-child', CSS),
                         {"text-decoration-color": "var(--h-lime)"})
        self.assertEqual(rule('[data-testid="stSidebarCollapseButton"] button', CSS)["min-height"], "44px")
        expand = rule('[data-testid="stExpandSidebarButton"]')
        self.assertEqual((expand["width"], expand["height"]), ("44px", "44px"))
        self.assertIn('[data-testid="stSidebarCollapseButton"] button', MOTION)    # the panel closes after a choice

    def test_every_variable_used_is_defined(self):
        """Moving the top bar's variables out of the homepage block once dropped two homepage drawings (the shield
        before the note and the light waves), whose rules then drew nothing (found in the browser, 16 Dec 2026). Every
        variable the stylesheet uses is defined in it, or set on the element by ui.py (bar widths and colours)."""
        css = re.sub(r"/\*.*?\*/", "", CSS, flags=re.S)
        used = set(re.findall(r"var\(\s*--([\w-]+)", css))
        defined = set(re.findall(r"(?<![\w-])--([\w-]+)\s*:", css))
        self.assertEqual(used - defined, {"c", "mix", "w"})
        ui = (APP_DIR / "ui.py").read_text(encoding="utf-8")
        for name in ("c", "mix", "w"):
            self.assertIn(f"--{name}:", ui)
        home = rule(".stApp:has(.st-key-cv-hero)", HOME_CSS)                # the homepage's own drawings
        self.assertTrue(home["--i-shield"].startswith('url("data:image/svg+xml,'))
        self.assertTrue(home["--h-waves"].startswith('url("data:image/svg+xml,'))

    def test_contrast(self):
        """WCAG AA: the links (4.5:1 as normal text) and the lime underline (3:1, a non-text mark) on the solid bar,
        and on Home's bar once scrolled, even over a white frame of the film."""
        link = over(TEXT, 0.9, INK)
        self.assertGreaterEqual(contrast(link, INK), 4.5)
        self.assertGreaterEqual(contrast(LIME, INK), 3)
        scrolled = over(INK, 0.92, WHITE)
        self.assertGreaterEqual(contrast(over(TEXT, 0.9, scrolled), scrolled), 4.5)
        self.assertGreaterEqual(contrast(LIME, scrolled), 3)


def node():
    return shutil.which("node")


HARNESS = r"""
const steps = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const body = {}, focusTarget = {}, reduce = { matches: false }, sections = [];
const doc = { body, activeElement: body, querySelectorAll: () => sections };
let scroller = { scrollTop: 0, clientHeight: 900, scrollHeight: 5000 };
function getComputedStyle(el) { return { transform: el.transformText() }; }
/*REVEAL*/
const el = {
  dataset: {}, top: 0, three: false, forced: null,
  contains: x => x === focusTarget,
  slide() { return this.forced !== null ? this.forced : (this.dataset.cvReveal === 'wait' ? 26 : 0); },
  transformText() {
    const s = this.slide();
    if (!s) return 'none';
    return this.three ? `matrix3d(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, ${s}, 0, 1)` : `matrix(1, 0, 0, 1, 0, ${s})`;
  },
  getBoundingClientRect() { return { top: this.top + this.slide() }; },
};
sections.push(el);
const out = [];
for (const s of steps) {
  el.top = s.top; el.three = !!s.three; el.forced = 'slide' in s ? s.slide : null;
  reduce.matches = !!s.reduce;
  doc.activeElement = s.focused ? focusTarget : body;
  scroller = { scrollTop: s.end ? 4100 : 1000, clientHeight: 900, scrollHeight: 5000 };
  reveal(900);
  out.push(el.dataset.cvReveal);
}
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(node(), "Node.js is not on the PATH")
class Reveal(unittest.TestCase):
    """The section's top is where it lies without its slide; the window is 900px tall, so it is shown above
    0.94 x 900 = 846px and set back to waiting at 900 + 32 = 932px or lower. 'wait' sections are drawn 26px lower."""

    def run_steps(self, *steps):
        program = HARNESS.replace("/*REVEAL*/", REVEAL_JS)
        done = subprocess.run([node(), "-e", program], input=json.dumps(list(steps)), capture_output=True, text=True,
                              timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_the_rule_in_the_script(self):
        self.assertIn("const SHOW_LINE = 0.94, AWAY = 32;", REVEAL_JS)
        self.assertIn("state = top >= vh + AWAY ? 'wait' : 'in'", REVEAL_JS)          # reset only below the window
        self.assertIn("state = top < vh * SHOW_LINE || (end && top < vh) ? 'in' : 'wait'", REVEAL_JS)
        self.assertIn("getBoundingClientRect().top - slideOf(el)", REVEAL_JS)
        self.assertIn("if (!reduce.matches && !(focused && focused !== doc.body && el.contains(focused)))", REVEAL_JS)
        self.assertIn("doc.addEventListener('focusin', queue);", MOTION)              # focus moves are checked at once
        self.assertIn("reveal(window.innerHeight);", MOTION)                           # on every scroll frame
        self.assertNotIn("if (el.dataset.cvReveal === 'in') return;", MOTION)         # the old 'shown once' rule

    def test_replays_each_time_it_comes_up_from_below(self):
        tops = [1200, 900, 847, 845, 400, -300, 400, 900, 931, 932, 1500, 900, 847, 845, 200]
        self.assertEqual(self.run_steps(*({"top": t} for t in tops)),
                         ["wait", "wait", "wait", "in", "in", "in", "in", "in", "in", "wait", "wait", "wait", "wait",
                          "in", "in"])

    def test_reset_only_after_it_has_left_the_window_completely(self):
        steps = [{"top": 300}] + [{"top": t} for t in (899, 900, 920, 931)]
        self.assertEqual(self.run_steps(*steps), ["in"] * 5)                           # still at the window's edge
        self.assertEqual(self.run_steps({"top": 300}, {"top": 932}), ["in", "wait"])

    def test_small_scroll_movements_do_not_flicker(self):
        around_show = [{"top": 870}] + [{"top": 846 + d} for d in (-24, 24) * 8]
        states = self.run_steps(*around_show)
        self.assertEqual(states[:2], ["wait", "in"])
        self.assertEqual(set(states[1:]), {"in"})
        around_reset = [{"top": 300}] + [{"top": 932 + d} for d in (-24, 24) * 8]
        states = self.run_steps(*around_reset)
        self.assertEqual(sum(a != b for a, b in zip(states, states[1:])), 1)          # changes once, then stays

    def test_a_section_passed_by_a_fast_jump_is_shown(self):
        self.assertEqual(self.run_steps({"top": 1500}, {"top": -2000}), ["wait", "in"])  # End key, scroll bar, fling

    def test_at_the_foot_of_the_page_everything_in_the_window_is_shown(self):
        self.assertEqual(self.run_steps({"top": 1500}, {"top": 880}), ["wait", "wait"])
        self.assertEqual(self.run_steps({"top": 1500}, {"top": 880, "end": True}), ["wait", "in"])
        self.assertEqual(self.run_steps({"top": 1500}, {"top": 905, "end": True}), ["wait", "wait"])

    def test_the_slide_is_taken_out(self):
        """A waiting section is drawn 26px lower; its own position counts, so the animation cannot feed back."""
        self.assertEqual(self.run_steps({"top": 1500}, {"top": 830}), ["wait", "in"])              # drawn at 856
        self.assertEqual(self.run_steps({"top": 1500, "three": True}, {"top": 830, "three": True}), ["wait", "in"])
        self.assertEqual(self.run_steps({"top": 300}, {"top": 920, "slide": 13}), ["in", "in"])     # mid-animation

    def test_keyboard_focus_and_reduced_motion_always_show_it(self):
        self.assertEqual(self.run_steps({"top": 2000}, {"top": 2000, "focused": True}), ["wait", "in"])
        self.assertEqual(self.run_steps({"top": 2000, "reduce": True}, {"top": 300, "reduce": True},
                                        {"top": 2000, "reduce": True}), ["in", "in", "in"])

    def test_hidden_only_where_motion_is_wanted(self):
        """The fade and slide exist only without reduced motion; a focused section is shown at once (no fade)."""
        gate = "@media (prefers-reduced-motion: no-preference) {\n  [data-cv-reveal]"
        block = CSS[CSS.index(gate):]
        block = block[:block.index("\n}\n")]
        self.assertIn('[data-cv-reveal="wait"] { opacity: 0; transform: translateY(26px); }', block)
        self.assertIn("[data-cv-reveal]:focus-within { opacity: 1; transform: none; transition: none; }", block)
        self.assertIn("transition: opacity .75s", block)
        outside = CSS.replace(block, "")
        self.assertNotIn("data-cv-reveal", re.sub(r"/\*.*?\*/", "", outside, flags=re.S))


if __name__ == "__main__":
    unittest.main()
