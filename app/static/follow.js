// Follow-along for a recorded lesson. The server adds this script to the lesson
// page, which runs in a sandboxed frame; the app sends it the timing (cues) and
// the playback time, and it highlights the passage being spoken and keeps it in view.
(() => {
  const NAME = 'spoken', MARGIN = 60;
  let cues = [], words = [], follow = true, shown = -1;

  const style = document.createElement('style');
  style.textContent = '::highlight(' + NAME + '){background-color:#fde68a;color:#111827}';
  document.head.append(style);

  // Words are counted exactly as app/align.py counts them: every run of
  // non-space characters in the body's text, in reading order.
  function indexWords() {
    words = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, {
      acceptNode: (n) => (n.parentElement.closest('style,script,template,noscript') ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
    });
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      for (const m of n.data.matchAll(/\S+/g)) words.push([n, m.index, m.index + m[0].length]);
    }
  }

  function cueAt(time) {
    let lo = 0, hi = cues.length - 1, at = -1;
    while (lo <= hi) {
      const mid = (lo + hi) >> 1;
      if (cues[mid][0] <= time) { at = mid; lo = mid + 1; } else hi = mid - 1;
    }
    return at;
  }

  function show(i) {
    if (i === shown) return;
    shown = i;
    const first = i < 0 ? null : words[cues[i][1]], last = i < 0 ? null : words[cues[i][2] - 1];
    if (!first || !last || !window.Highlight) { if (window.Highlight) CSS.highlights.delete(NAME); return; }
    const range = new Range();
    range.setStart(first[0], first[1]);
    range.setEnd(last[0], last[2]);
    CSS.highlights.set(NAME, new Highlight(range));
    if (!follow) return;
    // A passage inside a closed <details> has no place on screen until it is opened.
    for (let d = first[0].parentElement.closest('details'); d; d = d.parentElement.closest('details')) d.open = true;
    const box = range.getBoundingClientRect();
    if (!box.width && !box.height) return;
    if (box.top < MARGIN || box.bottom > innerHeight - MARGIN) scrollTo({ top: scrollY + box.top - innerHeight / 3, behavior: 'smooth' });
  }

  addEventListener('message', (e) => {
    if (e.source !== parent || !e.data) return;
    if (Array.isArray(e.data.cues)) { cues = e.data.cues; indexWords(); shown = -1; }
    if (typeof e.data.follow === 'boolean') follow = e.data.follow;
    if (typeof e.data.time === 'number') show(cueAt(e.data.time));
  });
  parent.postMessage({ ready: true }, '*');
})();
