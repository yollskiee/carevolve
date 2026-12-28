/* Carevolve motion (Phase 10 redesign; simplified on 12 Dec 2026; full-screen welcome on 14 Dec 2026):
 * scroll-linked motion for the real Streamlit page.
 *
 * Installed once into the page by ui.inject(). Only the homepage moves with the scroll: the copy lifts a little as the
 * welcome scrolls away; the sections below the welcome rise into view each time they come up from below (since
 * version 8, 16 Dec 2026; before, only the first time). The page scrolls
 * normally (nothing is pinned). The working screens stay still, so nothing competes with the results.
 * Streamlit scrolls <section data-testid="stMain">, not the window, so this listens there (and on the window as a
 * fallback). Elements are found again on every frame, so Streamlit's reruns and page changes need no set-up. With
 * prefers-reduced-motion nothing is hidden, no scroll work is done.
 * Jump links (About: .cv-quick) scroll smoothly and move the keyboard focus to the section. On a phone, Streamlit's
 * page menu (a side panel over the page) closes once a page is chosen in it. While the app works out a change, a career
 * report button from before the change cannot be pressed (version 5, 15 Dec 2026). on Home the top bar turns more opaque once the page has scrolled. Since version 9
 * (17 Dec 2026) a dialog that asks before work is thrown away is named by its question for screen readers.
 */
(function () {
  'use strict';
  if (window.__cvMotion && window.__cvMotion.version >= 10) { window.__cvMotion.queue(); return; }
  const doc = document;
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)');
  let frame = 0, scroller = null;


  function main() { return doc.querySelector('[data-testid="stMain"]') || doc.scrollingElement || doc.documentElement; }
  function bind() {
    const s = main();
    if (s === scroller) return;
    if (scroller) scroller.removeEventListener('scroll', queue);
    scroller = s;
    scroller.addEventListener('scroll', queue, { passive: true });
  }
  function queue() { if (!frame) frame = window.requestAnimationFrame(paint); }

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
  reduce.addEventListener('change', queue);
  new MutationObserver(queue).observe(doc.body, { childList: true, subtree: true });
  window.__cvMotion = { queue, working, version: 10 };
  queue();
})();
