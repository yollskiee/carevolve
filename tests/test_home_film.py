"""Tests of the homepage film (the approved Homepage V3 design, 16 Dec 2026; earlier the V2 brief of 15 Dec 2026; RO3).

What Python can check: the three media files are the V3 package's own (checksums) and nothing else is deployed with
them; they are what their names say (AV1 WebM, H.264 MP4, a 1280 x 720 poster; no sound; 25 seconds); Home draws one
film with its poster and both sources on Streamlit's media route (no base64, no outside address, nothing new on a
rerun), one labelled seek bar, one Pause/Play button and the time, after the two buttons in the page order; the
headline, sentence, note and buttons are the approved ones; the film is never stretched, fades into the forest green
and keeps the text readable; over the film the top bar (the same on all six screens since 16 Dec 2026, see
test_nav_reveal.py) is translucent; the script's rules for playing, seeking and framing are there. Playback itself (WebM or MP4, the fallback to the poster, blocked autoplay, reduced motion,
Pause/Play, seeking by click, drag, touch and keys, the loop, off screen and hidden tab, the same film on returning
to Home) runs in the browser and was checked in headless Chrome (docs/carevolve-progress.md, Homepage V3).

Run with the other tests:   .venv/bin/python -m unittest discover -s tests
"""
import hashlib
import re
import struct
import sys
import unittest
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_app import ROOT, assert_clean, home  # noqa: E402

sys.path.insert(0, str(ROOT / "app"))
from ui import FILM_SECONDS, clock  # noqa: E402

APP_DIR = ROOT / "app"
MEDIA = APP_DIR / "media"
CSS = (APP_DIR / "assets" / "theme.css").read_text(encoding="utf-8")
MOTION = (APP_DIR / "assets" / "motion.js").read_text(encoding="utf-8")
HOME_CSS = CSS[CSS.index("homepage: the approved V3 welcome"):CSS.index(".st-key-cv-home-body {")]
FILM_JS = MOTION[MOTION.index("the homepage film (version 7"):MOTION.index("function reveal")]
# SHA-256 of the three files, as listed in the package's SHA256SUMS (Carevolve-V3-Design, checked on 16 Dec 2026)
PACKAGE = {
    "carevolve-hero-v3.webm": "8c6d1f38cb68d45a220004b62263c57b84c4e2250004ab0a849cf7b0dd82e964",
    "carevolve-hero-v3.mp4": "c08a67f619b4730ab02ad78a34fde5040f3d9a0a2209d2db2df959188a56d957",
    "carevolve-hero-v3.jpg": "33bf8ee98a583ba0619ac83e371080b3b7163893dd7b887bf06ce09bdf7893d0",
}
INK, LIME, TEXT = (4, 31, 25), (197, 248, 156), (246, 243, 234)


def film_html(at):
    return [e.proto.body for e in at.get("html") if e.proto.body.startswith('<figure class="cv-film"')]


def attrs(tag):
    """The attributes of one HTML start tag, as {name: value} ('' for a bare attribute)."""
    return {m.group(1): m.group(3) or "" for m in re.finditer(r'([\w-]+)(="([^"]*)")?', tag.split(" ", 1)[1])}


def start_tag(html, name, cls=None):
    pattern = r"<" + name + (r'\b[^>]*class="' + re.escape(cls) + r'"' if cls else r"\b") + r"[^>]*>"
    return attrs(re.search(pattern, html).group(0)[:-1])


def colour(hex_text):
    h = hex_text.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def over(top, alpha, below):
    """A colour with opacity alpha laid over another."""
    return tuple(alpha * t + (1 - alpha) * b for t, b in zip(top, below))


def luminance(rgb):
    c = [v / 255 for v in rgb]
    c = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def css_value(selector, prop, css=HOME_CSS):
    rule = re.search(r"(?:^|\n|\})\s*" + re.escape(selector) + r"\s*\{([^}]*)\}", css)
    return re.search(r"(?:^|[;\s])" + re.escape(prop) + r":\s*([^;]+);", rule.group(1)).group(1).strip()


def media_block(query):
    block = HOME_CSS[HOME_CSS.index(query):]
    return block[:block.index("\n}\n")]


class MediaFiles(unittest.TestCase):
    def test_only_the_three_package_files(self):
        """Copied unchanged from the V3 package; the V2 files are kept in the backup, not in the app."""
        names = sorted(p.name for p in MEDIA.iterdir() if not p.name.startswith("."))
        self.assertEqual(names, sorted(PACKAGE))
        for name, digest in PACKAGE.items():
            self.assertEqual(hashlib.sha256((MEDIA / name).read_bytes()).hexdigest(), digest, name)

    def test_the_files_are_what_they_say(self):
        webm = (MEDIA / "carevolve-hero-v3.webm").read_bytes()
        self.assertEqual(webm[:4], bytes.fromhex("1a45dfa3"))                     # EBML (Matroska / WebM)
        self.assertIn(b"webm", webm[:64])
        self.assertIn(b"V_AV1", webm[:4096])                                     # AV1 video
        self.assertFalse([c for c in (b"A_OPUS", b"A_VORBIS", b"A_AAC", b"A_MPEG") if c in webm[:8192]])   # no sound
        mp4 = (MEDIA / "carevolve-hero-v3.mp4").read_bytes()
        self.assertEqual(mp4[4:8], b"ftyp")
        self.assertIn(b"avc1", mp4)                                              # H.264 video
        handlers, i = [], mp4.find(b"hdlr")
        while i != -1:
            handlers.append(mp4[i + 12:i + 16])
            i = mp4.find(b"hdlr", i + 4)
        self.assertEqual(handlers, [b"vide"])                                    # one track, video only: no sound
        with Image.open(MEDIA / "carevolve-hero-v3.jpg") as poster:
            self.assertEqual((poster.format, poster.size), ("JPEG", (1280, 720)))

    def test_the_film_lasts_25_seconds(self):
        """The time display says 00:25: the MP4 is 25.0 s (movie header), the WebM 24.96 s (its Duration element)."""
        mp4 = (MEDIA / "carevolve-hero-v3.mp4").read_bytes()
        i = mp4.find(b"mvhd")
        self.assertEqual(mp4[i + 4], 0)                                          # version 0: 32-bit fields
        scale, length = struct.unpack(">II", mp4[i + 16:i + 24])
        self.assertAlmostEqual(length / scale, 25.0, delta=0.05)
        webm = (MEDIA / "carevolve-hero-v3.webm").read_bytes()
        j = webm.find(b"\x44\x89")                                               # Segment Info > Duration (ms)
        size = webm[j + 2] & 0x7F
        (ms,) = struct.unpack(">d" if size == 8 else ">f", webm[j + 3:j + 3 + size])
        self.assertAlmostEqual(ms / 1000, 25.0, delta=0.1)
        self.assertEqual((FILM_SECONDS, clock(FILM_SECONDS)), (25, "00:25"))

    def test_paths_are_inside_the_project(self):
        """The app does not need the design package or Downloads, and still has the earlier artwork for a rollback."""
        for path in (APP_DIR / "ui.py", APP_DIR / "screens" / "home.py", APP_DIR / "assets" / "motion.js",
                     APP_DIR / "assets" / "theme.css"):
            text = path.read_text(encoding="utf-8")
            for word in ("Carevolve-V3-Design", "Carevolve-Homepage", "Downloads"):
                self.assertNotIn(word, text, path.name)
        self.assertTrue((APP_DIR / "static" / "logo-light.png").exists())
        self.assertTrue((APP_DIR / "static" / "hologram.webp").exists())


class HomeFilm(unittest.TestCase):
    def test_one_film_with_poster_and_both_sources(self):
        at = home()
        assert_clean(self, at)
        films = film_html(at)
        self.assertEqual(len(films), 1)
        html = films[0]
        self.assertEqual(html.count("<video"), 1)
        video = start_tag(html, "video")
        for bare in ("muted", "playsinline", "loop", "disablepictureinpicture", "disableremoteplayback"):
            self.assertIn(bare, video)
        self.assertEqual((video["width"], video["height"]), ("1280", "720"))
        self.assertEqual(video["preload"], "none")               # nothing is loaded until motion.js wants the film
        self.assertNotIn("src", video)                           # motion.js chooses the WebM or the MP4
        self.assertNotIn("autoplay", video)                      # ...and starts it (not with reduced motion)
        self.assertNotIn("controls", video)                      # the app's own controls; the video takes no focus
        self.assertNotIn("tabindex", video)
        for key, ext in (("poster", "jpg"), ("data-webm", "webm"), ("data-mp4", "mp4")):
            # Streamlit's media route: stable addresses, the type from the file's registered type, byte ranges
            self.assertRegex(video[key], r"^(mock/)?media/[0-9a-f]{56}\." + ext + "$")
        label = video["aria-label"]
        for words in ("no sound", "student", "graduation", "presentation", "office", "one possible future"):
            self.assertIn(words, label)
        self.assertLess(len(html), 2500)                         # addresses only, no video data in the page
        everything = " ".join(e.proto.body for e in at.get("html"))
        self.assertNotIn("base64", everything.replace("data:image/svg+xml", ""))
        self.assertNotIn("data:video", everything)
        for gone in ("cv-holo", "cv-cue"):                       # the glass C (V1) and the scroll cue (V2) are gone
            self.assertNotIn(gone, everything)

    def test_controls_seek_bar_pause_and_time(self):
        html = film_html(home())[0]
        self.assertEqual((html.count("<input"), html.count("<button")), (1, 1))
        seek = start_tag(html, "input", "cv-film-seek")
        self.assertEqual((seek["type"], seek["min"], seek["max"], seek["step"], seek["value"]), ("range", "0", "25", "any", "0"))
        self.assertEqual(seek["aria-label"], "Video position")
        self.assertEqual(seek["aria-valuetext"], "0 seconds of 25")
        button = start_tag(html, "button", "cv-film-toggle")
        self.assertEqual((button["type"], button["aria-label"]), ("button", "Pause the video"))
        self.assertIn('<span class="cv-film-time" aria-hidden="true"><span class="now">00:00</span> / '
                      '<span class="dur">00:25</span></span>', html)
        bar = start_tag(html, "div", "cv-film-bar")
        self.assertIn("hidden", bar)                             # shown by motion.js, which makes it work
        for deco in ("cv-film-scrim", "cv-film-waves"):          # decoration only
            self.assertIn(f'<div class="{deco}" aria-hidden="true"></div>', html)

    def test_approved_text_and_buttons_only(self):
        at = home()
        text = " ".join(e.proto.body for e in at.get("html"))
        self.assertIn('<div class="cv-hero-copy"><h1>Find your <em>next step.</em></h1>'
                      "<p><span>Discover careers that match your skills</span> <span>and learn what to develop next.</span></p></div>",
                      text)
        self.assertIn('<p class="cv-hero-note">Runs on this computer. Nothing you enter is saved.</p>', text)
        for section in ("How it works", "Built on real job ads"):
            self.assertIn(f"<h2>{section}</h2>", text)
        self.assertEqual([(b.key, b.label, b.proto.icon, b.proto.type) for b in at.button],
                         [("home_start", "Get started", ":material/arrow_forward:", "primary"),
                          ("home_example", "Try an example", ":material/person:", "secondary")])
        self.assertEqual(at.button(key="home_example").help, "See the results of an example data science student.")
        welcome = text[:text.index("cv-section-head")]
        for extra in ("eyebrow", "chapter", "cv-card", "cv-track", "cv-play-big", "<h2"):   # none of the excluded extras
            self.assertNotIn(extra, welcome)

    def test_buttons_come_before_the_film_controls(self):
        """The film is last in the welcome, so the keyboard reaches Get started and Try an example first."""
        at = home()
        bodies = [e.proto.body for e in at.get("html")]
        note = next(i for i, b in enumerate(bodies) if 'class="cv-hero-note"' in b)
        film = next(i for i, b in enumerate(bodies) if b.startswith('<figure class="cv-film"'))
        self.assertEqual(film, note + 1)
        source = (APP_DIR / "screens" / "home.py").read_text(encoding="utf-8")
        self.assertLess(source.index('key="home_example"'), source.index("st.html(ui.hero_film())"))

    def test_a_rerun_draws_the_same_film(self):
        """Same addresses on every run: the browser loads nothing again, and motion.js keeps the one video."""
        at = home()
        first = film_html(at)
        at.run()
        self.assertEqual(film_html(at), first)

    def test_clock(self):
        self.assertEqual([clock(s) for s in (0, 5, 5.9, 25, 65, -1)], ["00:00", "00:05", "00:05", "00:25", "01:05", "00:00"])

    def test_get_started_still_opens_my_skills(self):
        at = home()
        at.button(key="home_start").click().run()
        assert_clean(self, at)
        self.assertEqual(at.title[0].value, "My skills")


class FilmLayout(unittest.TestCase):
    def test_never_stretched_or_cropped_inside_its_frame(self):
        self.assertEqual(css_value(".cv-film-video", "object-fit"), "contain")
        self.assertEqual(css_value(".cv-film-video", "aspect-ratio"), "16 / 9")
        self.assertIn("aspect-ratio: 16 / 9;", re.search(r"\.cv-film-frame \{[^}]*\}", HOME_CSS).group(0))
        film_rules = re.sub(r"/\*.*?\*/", "", " ".join(re.findall(r"\.cv-film[^{]*\{[^}]*\}", HOME_CSS)), flags=re.S)
        self.assertNotIn("cover", film_rules)
        self.assertNotIn("object-fit: fill", film_rules)

    def test_palette_and_the_forest_green_behind_the_text(self):
        for name, rgb in (("--h-ink", INK), ("--h-lime", LIME), ("--h-text", TEXT)):   # shared with the top bar
            self.assertEqual(colour(re.search(name + r": (#[0-9a-f]{6})", CSS).group(1)), rgb)
        self.assertEqual(css_value(".st-key-cv-hero", "background"), "var(--h-ink)")
        scrim = css_value(".cv-film-scrim", "background")
        self.assertIn("linear-gradient(90deg, var(--h-ink) 0, var(--h-ink) calc(var(--h-inset) + 340 * var(--hp))", scrim)
        self.assertIn("linear-gradient(0deg, rgba(4, 31, 25, .88)", scrim)          # the band that holds the controls

    def test_the_laptop_close_up_moves_beside_the_headline(self):
        wide = media_block("@media (min-width: 901px) and (min-aspect-ratio: 5/4)")
        self.assertIn('.cv-film[data-scene="insert"] .cv-film-frame', wide)
        self.assertIn("--t: calc(var(--h-inset) + 680 * var(--hp));", wide)
        self.assertIn('[data-scene="insert"]', HOME_CSS[HOME_CSS.index("@media (max-width: 900px), (max-aspect-ratio: 5/4)"):])

    def test_stacked_on_a_tablet_or_phone(self):
        narrow = media_block("@media (max-width: 900px), (max-aspect-ratio: 5/4)")
        self.assertIn(".cv-film-stage { position: relative; inset: auto; aspect-ratio: 16 / 9; }", narrow)
        self.assertIn("--fw: 100cqw; left: 0; top: 0;", narrow)
        self.assertIn("order: 10;", narrow)
        phone = media_block("@media (max-width: 600px)")
        self.assertIn("width: 100% !important;", phone)

    def test_targets_are_big_enough_and_show_focus(self):
        self.assertEqual(css_value(".cv-film-toggle", "min-height"), "44px")
        self.assertEqual(css_value(".cv-film-toggle", "min-width"), "44px")
        self.assertEqual(css_value(".cv-film-seek", "height"), "44px")
        self.assertIn("width: 44px; height: 44px;", re.search(r'\[data-testid="stExpandSidebarButton"\] \{[^}]*\}', CSS).group(0))
        self.assertIn(".cv-film-toggle:focus-visible { outline: 3px solid", HOME_CSS)
        self.assertIn(".cv-film-seek:focus-visible { outline: 2px solid", HOME_CSS)
        self.assertIn(".st-key-cv-hero *:focus-visible { outline: 3px solid", HOME_CSS)
        self.assertIn('[data-testid="stTopNavLink"]:focus-visible { outline: 2px solid', CSS)       # every screen
        self.assertIn(".cv-film-bar[hidden] { display: none; }", HOME_CSS)

    def test_top_bar_is_translucent_over_the_film(self):
        """Since 16 Dec 2026 the top bar is the same on all six screens (test_nav_reveal.py); the homepage block only
        lets the film show through it, more opaque once the page has scrolled, and scopes that to Home."""
        css = re.sub(r"/\*.*?\*/", "", HOME_CSS[HOME_CSS.index("*/") + 2:], flags=re.S)   # (from the end of the header)
        rules = re.findall(r"(?:^|\n)\s*([^{}\n@][^{}]*)\{", css)
        top_bar = [r.strip() for r in rules if re.search(r"stHeader|stToolbar|stTopNavLink|stExpandSidebarButton|stHeaderLogo", r)]
        self.assertEqual(top_bar, ['.stApp:has(.st-key-cv-hero) [data-testid="stHeader"]',
                                   'html[data-cv-scrolled] .stApp:has(.st-key-cv-hero) [data-testid="stHeader"]'])
        self.assertEqual(css_value('.stApp:has(.st-key-cv-hero) [data-testid="stHeader"]', "background"), "rgba(4, 31, 25, .42)")
        self.assertIn('html[data-cv-scrolled] .stApp:has(.st-key-cv-hero) [data-testid="stHeader"] {\n  background: rgba(4, 31, 25, .92);', HOME_CSS)
        self.assertIn("'data-cv-scrolled'", MOTION)

    def test_waves_move_only_while_the_film_plays(self):
        gate = media_block("@media (prefers-reduced-motion: no-preference) {\n  .cv-film-waves")
        self.assertIn("animation-play-state: paused;", gate)
        self.assertIn('.cv-film[data-state="playing"] .cv-film-waves { animation-play-state: running; }', gate)
        self.assertNotIn("animation", re.search(r"\.cv-film-waves \{[^}]*\}", HOME_CSS).group(0))   # nothing outside the gate

    def test_text_contrast(self):
        """WCAG AA: 4.5:1 for normal text, 3:1 for large text, on the forest green; the controls over the bottom band
        (at least 72% forest green from the bar's top down) even on a white frame; dark text on the lime button."""
        p = colour(css_value(".cv-hero-copy p", "color"))
        note_alpha = float(re.fullmatch(r"rgba\(239, 241, 234, (\.\d+)\)", css_value(".cv-hero-note", "color")).group(1))
        self.assertGreaterEqual(contrast(TEXT, INK), 4.5)                            # "Find your"
        self.assertGreaterEqual(contrast(LIME, INK), 4.5)                            # "next step."
        self.assertGreaterEqual(contrast(p, INK), 4.5)
        self.assertGreaterEqual(contrast(over((239, 241, 234), note_alpha, INK), INK), 4.5)
        self.assertGreaterEqual(contrast(colour("#0b281f"), LIME), 4.5)               # Get started
        band = over(INK, 0.72, (255, 255, 255))                                      # worst case: a white frame
        self.assertGreaterEqual(contrast(TEXT, band), 4.5)                           # the time
        self.assertGreaterEqual(contrast(TEXT, over(INK, 0.3, band)), 4.5)           # Pause/Play's ring and icon


class FilmScript(unittest.TestCase):
    def test_version_9_everywhere(self):
        """Version 7 brought the V3 film; version 8 (16 Dec 2026) the repeatable reveal (test_nav_reveal.py); version 9
        (17 Dec 2026) names the confirmation dialogs by their question (test_final_improvements.py)."""
        self.assertIn("window.__cvMotion.version >= 9", MOTION)
        self.assertIn("version: 9 }", MOTION)
        self.assertIn("W.__cvMotion.version>=9", (APP_DIR / "ui.py").read_text(encoding="utf-8"))
        # a newer script already in the page is reused: its listeners are added once per page
        self.assertLess(MOTION.index("window.__cvMotion.version >= 9"), MOTION.index("addEventListener"))

    def test_playback_rules(self):
        self.assertIn("""'video/webm; codecs="av01.0.05M.08"'""", FILM_JS)   # the WebM only where AV1 plays
        self.assertIn("canPlayType(AV1)", FILM_JS)
        self.assertIn("film.mp4 = true;", FILM_JS)                           # the MP4 once after a failure...
        self.assertIn("film.failed = true;", FILM_JS)                        # ...then the poster
        self.assertIn("bar.hidden = film.failed", FILM_JS)                   # and no controls without a film
        self.assertIn("NotAllowedError", FILM_JS)                            # blocked autoplay leaves Play
        self.assertIn("!reduce.matches", FILM_JS)                            # reduced motion: waits for Play
        self.assertIn("IntersectionObserver", FILM_JS)                       # off screen
        self.assertIn("doc.hidden", FILM_JS)                                 # hidden tab
        self.assertIn("fresh.replaceWith(kept)", FILM_JS)                    # one video for the visit
        for timer in ("setInterval", "setTimeout", "fetch(", "XMLHttpRequest", "localStorage"):
            self.assertNotIn(timer, FILM_JS)

    def test_time_follows_the_video(self):
        for name in ("'timeupdate', 'seeked', 'durationchange', 'loadedmetadata'", "'emptied'", "requestVideoFrameCallback",
                     "cancelVideoFrameCallback", "seconds of ", "padStart(2, '0')", "--p"):
            self.assertIn(name, FILM_JS)
        self.assertIn("const INSERT = [5.1, 9.25];", FILM_JS)                # the laptop close-up's framing
        self.assertIn("fig.dataset.scene = scene", FILM_JS)

    def test_seeking(self):
        for key in ("ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "PageDown", "PageUp", "'Home'", "'End'", "shiftKey"):
            self.assertIn(key, FILM_JS)
        seek = FILM_JS[FILM_JS.index("function filmSeek"):FILM_JS.index("const isSeek")]
        self.assertNotIn(".play(", seek)                                     # a seek never starts a paused film
        self.assertIn("filmSource(v)", seek)                                 # it loads the film if it was not yet
        for event in ("'input'", "'change', 'pointerup', 'pointercancel', 'focusout'", "'keydown'"):
            self.assertIn(event, FILM_JS)


if __name__ == "__main__":
    unittest.main()
