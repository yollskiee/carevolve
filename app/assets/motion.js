/* Carevolve motion (Phase 10 redesign; simplified on 12 Dec 2026; full-screen welcome on 14 Dec 2026; homepage film
 * on 15 Dec 2026): scroll-linked motion for the real Streamlit page, and the homepage film.
 *
 * Installed once into the page by ui.inject(). Only the homepage moves with the scroll: the copy lifts a little as the
 * welcome scrolls away; the sections below the welcome rise into view each time they come up from below (since
 * version 8, 16 Dec 2026; before, only the first time). The page scrolls
 * normally (nothing is pinned). The working screens stay still, so nothing competes with the results.
 * Streamlit scrolls <section data-testid="stMain">, not the window, so this listens there (and on the window as a
 * fallback). Elements are found again on every frame, so Streamlit's reruns and page changes need no set-up. With
 * prefers-reduced-motion nothing is hidden, no scroll work is done and the film waits on its poster.
 * Jump links (About: .cv-quick) scroll smoothly and move the keyboard focus to the section. On a phone, Streamlit's
 * page menu (a side panel over the page) closes once a page is chosen in it. While the app works out a change, a career
 * report button from before the change cannot be pressed (version 5, 15 Dec 2026). The homepage film is played and
 * paused here (version 6, 15 Dec 2026), and since version 7 (16 Dec 2026, Homepage V3) also sought, timed and framed
 * (see "the homepage film" below); on Home the top bar turns more opaque once the page has scrolled. Since version 9
 * (17 Dec 2026) a dialog that asks before work is thrown away is named by its question for screen readers.
 */
(function () {
  'use strict';
  if (window.__cvMotion && window.__cvMotion.version >= 9) { window.__cvMotion.queue(); return; }
  const doc = document;
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  let frame = 0, scroller = null;

  const clamp = (v, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, v));
  const set = (el, name, value, unit = '') => el.style.setProperty('--' + name, value.toFixed(3) + unit);

  function main() { return doc.querySelector('[data-testid="stMain"]') || doc.scrollingElement || doc.documentElement; }
  function bind() {
    const s = main();
    if (s === scroller) return;
    if (scroller) scroller.removeEventListener('scroll', queue);
    scroller = s;
    scroller.addEventListener('scroll', queue, { passive: true });
  }
  function queue() { if (!frame) frame = window.requestAnimationFrame(paint); }

  /* The welcome: --p is 0 at the top of the page and 1 when 60% of the welcome has scrolled away (theme.css lifts the
     copy a little); with reduced motion it stays 0. */
  function welcome(hero) {
    let p = 0;
    if (!reduce.matches && scroller) {
      const sc = scroller, base = sc.getBoundingClientRect ? sc.getBoundingClientRect().top : 0;
      const top = hero.getBoundingClientRect().top - base + sc.scrollTop;    // where the welcome starts in the page
      const start = Math.max(0, top - 64);                                    // (it starts under the 60px top bar)
      p = clamp((sc.scrollTop - start) / Math.max(1, hero.offsetHeight * 0.6));
    }
    const p3 = Math.round(p * 1000) / 1000;
    if (hero.__cvP === p3) return;
    hero.__cvP = p3;
    set(hero, 'p', p);
  }

  /* ---------------------------------------------------------------- the homepage film (version 7, 16 Dec 2026)
     ui.hero_film() draws a <figure class="cv-film"> holding the film's frame with a <video> (a poster, no source yet),
     the gradient, the light waves and the controls (a seek bar, Pause/Play and the time), hidden until the film is
     here. The first <video> is kept for the whole visit: when Home is drawn again (after another screen), its new
     <video> is swapped for the kept one, so the film is never loaded twice or shown twice, and goes on where it was.
     Source: the WebM (AV1) only if the browser says it can play it, otherwise the MP4; if the WebM fails to load or
     decode, the MP4, once; if that fails too, the poster stays and the controls go. The film plays (muted, inline,
     looping) when it is wanted, on screen and in a visible tab, and waits otherwise. It is wanted unless Pause was
     pressed, the student asked for reduced motion or the browser refused to start it by itself; pressing Play always
     wants it. The last press is remembered when the student comes back to Home.
     Time: the seek bar, the time and the framing follow the video's own time and length, on every frame it shows while
     it plays (requestVideoFrameCallback, which stops by itself when the film pauses or the tab is hidden) and on
     timeupdate, seeked, durationchange, loadedmetadata and emptied (a seek, the loop, a change of file). Seeking: the
     bar is a range control (click, drag or touch; arrow keys 1 s, with Shift or Page Up/Down 5 s, Home and End); it
     moves the video, which goes on playing or stays paused as it was. Framing: from just before the laptop close-up
     to its end the figure gets data-scene="insert", and theme.css fits the film to the right of the headline. One
     observer, one set of listeners on the kept video and on the page, no timers; nothing is loaded until the film is
     wanted or the student seeks. */
  const AV1 = 'video/webm; codecs="av01.0.05M.08"';
  const INSERT = [5.1, 9.25];             // the laptop close-up is 5.58 to 9.25 s; the move starts a little before
  const film = { video: null, fig: null, choice: '', blocked: false, mp4: false, failed: false, onScreen: true,
                 frameCb: 0, scrub: false };
  const seen = new IntersectionObserver(entries => {
    entries.forEach(e => { if (e.target === film.fig) film.onScreen = e.isIntersecting; });
    filmSync();
  }, { threshold: 0.2 });

  function filmWanted() {
    if (film.failed) return false;
    if (film.choice) return film.choice === 'play';
    return !reduce.matches && !film.blocked;
  }

  function filmAdopt() {
    const figs = doc.querySelectorAll('.cv-film');
    const fig = figs[figs.length - 1];
    if (!fig || fig === film.fig) return;
    const fresh = fig.querySelector('video');
    if (!fresh) return;
    const kept = film.video;
    if (kept && kept !== fresh && kept.dataset.webm === fresh.dataset.webm && kept.dataset.mp4 === fresh.dataset.mp4) {
      fresh.replaceWith(kept);                                   // the film already loaded, where it was
    } else if (kept !== fresh) {
      if (kept) { kept.removeAttribute('src'); kept.load(); }    // another film (not expected): let the old one go
      film.video = fresh; film.mp4 = false; film.failed = false; film.frameCb = 0;
      fresh.muted = true; fresh.defaultMuted = true; fresh.playsInline = true;
      fresh.addEventListener('error', filmError);
      ['play', 'pause'].forEach(t => fresh.addEventListener(t, filmPaint));
      fresh.addEventListener('play', filmFrames);
      ['timeupdate', 'seeked', 'durationchange', 'loadedmetadata'].forEach(t => fresh.addEventListener(t, () => filmTime()));
      fresh.addEventListener('emptied', () => { filmStopFrames(); filmTime(); });
    }
    film.fig = fig;
    film.onScreen = true;                                        // until the observer says otherwise
    seen.disconnect();
    seen.observe(fig);
    filmSync();
    filmTime();
  }

  function filmSource(v) {
    if (v.getAttribute('src')) return true;
    const webm = v.dataset.webm, mp4 = v.dataset.mp4;
    v.preload = 'auto';
    if (!film.mp4 && webm && v.canPlayType(AV1)) v.src = webm;
    else if (mp4) { film.mp4 = true; v.src = mp4; }
    else return false;
    return true;
  }

  function filmError() {
    const v = film.video;
    if (!v || !v.getAttribute('src')) return;
    const at = v.currentTime || 0;
    if (!film.mp4 && v.dataset.mp4) {                            // the WebM did not load or decode: the MP4, once
      film.mp4 = true;
      v.src = v.dataset.mp4;
      if (at) v.currentTime = at;
    } else {                                                     // neither plays: back to the poster, for good
      film.failed = true;
      v.removeAttribute('src');
      v.load();
    }
    filmSync();
  }

  function filmSync() {
    const v = film.video, fig = film.fig;
    if (!v || !fig || !fig.isConnected || !fig.contains(v)) return;
    if (filmWanted() && film.onScreen && !doc.hidden) {
      if (v.paused && filmSource(v)) {
        const started = v.play();
        if (started && started.catch) started.catch(err => {
          if (!err || err.name !== 'NotAllowedError') return;   // (a pause before it started, or a failed source)
          film.blocked = true;                                   // autoplay refused: wait for Play
          if (film.choice === 'play') film.choice = '';
          filmPaint();
        });
      }
    } else if (!v.paused) {
      v.pause();
    }
    filmPaint();
  }

  /* The button says what pressing it does, from what is wanted (not from a pause the page made off screen); the
     controls are hidden for good if neither file plays. */
  function filmPaint() {
    const fig = film.fig, v = film.video;
    if (!fig || !v) return;
    const on = filmWanted();
    const state = film.failed ? 'poster' : !v.paused ? 'playing' : on ? 'waiting' : 'paused';
    if (fig.dataset.state !== state) fig.dataset.state = state;
    const bar = fig.querySelector('.cv-film-bar');
    if (bar && bar.hidden !== film.failed) bar.hidden = film.failed;
    const b = fig.querySelector('.cv-film-toggle');
    if (!b) return;
    const word = on ? 'Pause' : 'Play';
    if (b.dataset.state === word) return;
    b.dataset.state = word;
    b.setAttribute('aria-label', word + ' the video');
  }

  /* ---- time: the seek bar, the clock and the framing */
  const pad = n => String(n).padStart(2, '0');
  const clock = s => { s = Math.max(0, Math.floor(s + 1e-6)); return pad(Math.floor(s / 60)) + ':' + pad(s % 60); };
  function filmLength() {
    const d = film.video && film.video.duration;
    return isFinite(d) && d > 0 ? d : (parseFloat(film.fig && film.fig.dataset.duration) || 0);
  }

  function filmTime(at, fromSeek) {
    const v = film.video, fig = film.fig;
    if (!v || !fig || !fig.contains(v) || (film.scrub && !fromSeek)) return;
    const d = filmLength();
    let t = typeof at === 'number' ? at : (v.currentTime || 0);
    t = Math.max(0, d ? Math.min(t, d) : t);
    const seek = fig.querySelector('.cv-film-seek');
    if (seek) {
      const max = String(d);
      if (seek.max !== max) seek.max = max;
      if (!fromSeek && Math.abs(parseFloat(seek.value) - t) > 0.001) seek.value = String(t);
      seek.style.setProperty('--p', d ? (t / d).toFixed(4) : '0');
      const words = Math.floor(t + 1e-6) + ' seconds of ' + Math.round(d);
      if (seek.getAttribute('aria-valuetext') !== words) seek.setAttribute('aria-valuetext', words);
    }
    const now = fig.querySelector('.cv-film-time .now'), all = fig.querySelector('.cv-film-time .dur');
    const a = clock(t), b = clock(Math.round(d));
    if (now && now.textContent !== a) now.textContent = a;
    if (all && all.textContent !== b) all.textContent = b;
    const scene = t >= INSERT[0] && t < INSERT[1] ? 'insert' : '';
    if (fig.dataset.scene !== scene) fig.dataset.scene = scene;
  }

  /* one chain of frame callbacks at a time: it starts when the film plays and ends by itself when it pauses */
  function filmFrames() {
    const v = film.video;
    if (!v || !v.requestVideoFrameCallback || film.frameCb) return;
    const step = (now, meta) => {
      film.frameCb = 0;
      if (v !== film.video) return;
      filmTime(meta.mediaTime);
      if (!v.paused && !v.ended) film.frameCb = v.requestVideoFrameCallback(step);
    };
    film.frameCb = v.requestVideoFrameCallback(step);
  }
  function filmStopFrames() {
    const v = film.video;
    if (v && film.frameCb && v.cancelVideoFrameCallback) v.cancelVideoFrameCallback(film.frameCb);
    film.frameCb = 0;
  }

  /* a seek: the video moves there (it is loaded first if it was not yet) and keeps playing or stays paused */
  function filmSeek(t) {
    const v = film.video;
    if (!v || film.failed) return;
    filmSource(v);
    const d = filmLength();
    t = Math.min(Math.max(0, t), d ? Math.max(0, d - 0.05) : t);
    try { v.currentTime = t; } catch (err) { return; }
    filmTime(t, true);
  }

  const isSeek = e => !!(e.target && e.target.closest && e.target.closest('.cv-film-seek'));
  doc.addEventListener('input', e => {
    if (!isSeek(e) || !film.video) return;
    film.scrub = true;
    filmSeek(parseFloat(e.target.value) || 0);
  });
  const endScrub = e => {
    if (!isSeek(e) || !film.scrub) return;
    film.scrub = false;
    filmTime();
  };
  ['change', 'pointerup', 'pointercancel', 'focusout'].forEach(t => doc.addEventListener(t, endScrub));
  doc.addEventListener('keydown', e => {
    if (!isSeek(e) || !film.video) return;
    const step = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1, PageDown: -5, PageUp: 5 }[e.key];
    let t;
    if (step) t = (film.video.currentTime || 0) + step * (e.shiftKey && Math.abs(step) === 1 ? 5 : 1);
    else if (e.key === 'Home') t = 0;
    else if (e.key === 'End') t = filmLength();
    else return;
    e.preventDefault();
    filmSeek(t);
  });

  doc.addEventListener('click', e => {
    if (!(e.target.closest && e.target.closest('.cv-film-toggle')) || !film.video) return;
    film.choice = filmWanted() ? 'pause' : 'play';
    if (film.choice === 'play') { film.blocked = false; film.onScreen = true; }
    filmSync();                                                  // play() inside the press, so the browser allows it
  });
  doc.addEventListener('visibilitychange', filmSync);

  /* The homepage's sections rise into view (theme.css: faded and 26px lower while data-cv-reveal="wait"), and do so
     again each time they come up from below (version 8, 16 Dec 2026). Checked on every scroll frame, from where a
     section lies in the page (its slide is taken out, so the animation cannot feed back into the check):
     - shown once its top is above the bottom 6% of the window, so a section a jump has already passed (End key, scroll
       bar, a fast fling) is shown too; at the foot of the page everything in the window is shown (the last link may
       never get above that line);
     - set back to wait only once it has gone completely below the window, and 32px further (scrolled back up): a
       section in view, or above it, is never hidden. Between the two lines nothing changes, so small scroll movements
       cannot make it flicker;
     - a section that holds the keyboard focus is always shown (theme.css shows it at once with :focus-within);
     - with reduced motion all are shown, and stay so. */
  const SHOW_LINE = 0.94, AWAY = 32;
  function slideOf(el) {                                         // the vertical part of the section's current transform
    const t = getComputedStyle(el).transform;
    const m = t && t !== 'none' && t.match(/^matrix(3d)?\(([^)]*)\)$/);
    if (!m) return 0;
    const v = m[2].split(',').map(parseFloat);
    return (m[1] ? v[13] : v[5]) || 0;
  }
  function reveal(vh) {
    const sc = scroller, end = !!sc && sc.scrollTop + sc.clientHeight >= sc.scrollHeight - 2;
    const focused = doc.activeElement;
    doc.querySelectorAll('.st-key-cv-home-body > *').forEach(el => {
      let state = 'in';
      if (!reduce.matches && !(focused && focused !== doc.body && el.contains(focused))) {
        const top = el.getBoundingClientRect().top - slideOf(el);
        if (el.dataset.cvReveal === 'in') state = top >= vh + AWAY ? 'wait' : 'in';
        else state = top < vh * SHOW_LINE || (end && top < vh) ? 'in' : 'wait';
      }
      if (el.dataset.cvReveal !== state) el.dataset.cvReveal = state;
    });
  }

  /* Streamlit 1.50 names every dialog "dialog" (aria-label), so a screen reader would announce "dialog" and not its
     question. A modal dialog is named by its title instead (its first part, e.g. "Replace your current profile?"). */
  function nameDialogs() {
    doc.querySelectorAll('[role="dialog"][aria-modal="true"]').forEach(d => {
      const title = d.firstElementChild ? d.firstElementChild.innerText.trim() : '';
      if (title && d.getAttribute('aria-label') !== title) d.setAttribute('aria-label', title);
    });
  }

  function paint() {
    frame = 0;
    bind();
    nameDialogs();
    const scrolled = !!scroller && scroller.scrollTop > 8;      // Home's top bar: more opaque once scrolled (theme.css)
    if (doc.documentElement.hasAttribute('data-cv-scrolled') !== scrolled) doc.documentElement.toggleAttribute('data-cv-scrolled', scrolled);
    doc.querySelectorAll('.st-key-cv-hero').forEach(welcome);
    filmAdopt();
    reveal(window.innerHeight);
  }

  /* Jump links work without this script (they are ordinary #anchors); with it they scroll smoothly and move focus. */
  doc.addEventListener('click', e => {
    const a = e.target.closest && e.target.closest('.cv-quick a');
    if (!a) return;
    const id = (a.getAttribute('href') || '').replace(/^#/, '');
    const target = id && doc.getElementById(id);
    if (!target) return;
    e.preventDefault();
    target.scrollIntoView({ behavior: reduce.matches ? 'auto' : 'smooth', block: 'start' });
    if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
    target.focus({ preventScroll: true });
  });

  /* On a phone Streamlit shows the page menu in a side panel over the page, and leaves it open after a page is
     chosen; close it, as a phone menu does. (On a computer the menu is in the top bar and this never runs.) */
  doc.addEventListener('click', e => {
    if (!(e.target.closest && e.target.closest('[data-testid="stSidebarNavLink"]'))) return;
    window.setTimeout(() => {
      const close = doc.querySelector('[data-testid="stSidebarCollapseButton"] button');
      if (close && close.getBoundingClientRect().width > 0) close.click();
    }, 0);
  });

  /* The career report (15 Dec 2026). A download button carries the report made from the results on the screen when
     the button was drawn. While the app works out a change (a ticked practice task, a saved skill, a new target career),
     the button from before the change stays on the screen for a moment, and a press would download the old report.
     Such a press is held back (mouse, touch and keyboard all give a click); theme.css shows the button as busy, and the
     new button, with the new report, is there a moment later. */
  function working() {
    const app = doc.querySelector('[data-testid="stApp"]');
    const state = app && app.getAttribute('data-test-script-state');
    return state === 'running' || state === 'rerunRequested';
  }
  doc.addEventListener('click', e => {
    const b = e.target.closest && e.target.closest('[data-testid="stDownloadButton"] button');
    if (b && working()) { e.preventDefault(); e.stopImmediatePropagation(); }
  }, true);

  doc.addEventListener('focusin', queue);
  window.addEventListener('scroll', queue, { passive: true });
  window.addEventListener('resize', queue);
  reduce.addEventListener('change', () => { queue(); filmSync(); });
  new MutationObserver(queue).observe(doc.body, { childList: true, subtree: true });
  window.__cvMotion = { queue, working, film, version: 9 };
  queue();
})();
