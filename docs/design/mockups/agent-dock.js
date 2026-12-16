/* Bubble + windows for the mockup gallery — per user direction:
   - the agent is a FLOATING BUBBLE (draggable); click → BIG chat window over the
     screen (background stays visible); window MINIMIZES / MAXIMIZES / CLOSES;
   - the bell opens the FULL INBOX as a window over the screen (not a floating card);
   - the bottom sheet is TOOLS of the current screen (not the agent);
   - every window: scrim click or ESC closes. */
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    function show(el) { if (el) el.classList.remove('hidden'); }
    function hide(el) { if (el) el.classList.add('hidden'); }

    var agentOverlay = document.querySelector('.agent-overlay:not(.inbox-overlay)');
    var inboxOverlay = document.querySelector('.inbox-overlay');

    // --- agent bubble: drag anywhere, click opens the big chat window ---
    var fab = document.querySelector('.agent-fab');
    if (fab && agentOverlay) {
      var dragging = false, moved = false, sx = 0, sy = 0, ox = 0, oy = 0;
      fab.addEventListener('pointerdown', function (e) {
        dragging = true; moved = false;
        var r = fab.getBoundingClientRect();
        ox = r.left; oy = r.top; sx = e.clientX; sy = e.clientY;
        fab.setPointerCapture(e.pointerId);
        fab.style.position = 'fixed';
        fab.style.left = ox + 'px'; fab.style.top = oy + 'px';
        fab.style.right = 'auto'; fab.style.bottom = 'auto';
      });
      fab.addEventListener('pointermove', function (e) {
        if (!dragging) return;
        var dx = e.clientX - sx, dy = e.clientY - sy;
        if (Math.abs(dx) + Math.abs(dy) > 6) moved = true;
        fab.style.left = ox + dx + 'px'; fab.style.top = oy + dy + 'px';
      });
      fab.addEventListener('pointerup', function () {
        dragging = false;
        if (!moved) show(agentOverlay);
      });
    }

    // --- bell: opens the full inbox window over the screen ---
    document.querySelectorAll('.btn-icon').forEach(function (b) {
      var mi = b.querySelector('.mi');
      if (mi && mi.textContent.trim() === 'notifications') {
        b.addEventListener('click', function () {
          if (inboxOverlay) inboxOverlay.classList.toggle('hidden');
        });
      }
    });

    // --- every window (agent + inbox): minimize · maximize · close · scrim · ESC ---
    document.querySelectorAll('.agent-overlay').forEach(function (overlay) {
      var panel = overlay.querySelector('.overlay-panel');
      var min = overlay.querySelector('.js-min');
      var max = overlay.querySelector('.js-max');
      var close = overlay.querySelector('.js-close');
      if (min) min.addEventListener('click', function () { hide(overlay); });
      if (close) close.addEventListener('click', function () { hide(overlay); });
      if (max && panel) max.addEventListener('click', function () {
        panel.classList.toggle('maximized');
        var mi = max.querySelector('.mi');
        if (mi) mi.textContent = panel.classList.contains('maximized') ? 'close_fullscreen' : 'open_in_full';
      });
      overlay.addEventListener('click', function (e) {
        if (e.target === overlay) hide(overlay);
      });
    });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') {
        hide(agentOverlay); hide(inboxOverlay);
      }
    });

    // --- tool sheet (bottom): handle click or drag toggles it ---
    var sheet = document.querySelector('.tool-sheet');
    if (sheet) {
      var handle = sheet.querySelector('.sheet-handle');
      if (handle) {
        var hDrag = false, hStart = 0;
        handle.addEventListener('pointerdown', function (e) {
          hDrag = true; hStart = e.clientY;
          handle.setPointerCapture(e.pointerId);
        });
        handle.addEventListener('pointermove', function (e) {
          if (!hDrag) return;
          if (e.clientY - hStart > 60) { sheet.classList.remove('open'); hDrag = false; }
          if (hStart - e.clientY > 40) { sheet.classList.add('open'); hDrag = false; }
        });
        handle.addEventListener('pointerup', function (e) {
          var movedDist = Math.abs(e.clientY - hStart);
          hDrag = false;
          if (movedDist < 6) sheet.classList.toggle('open');
        });
      }
    }
  });
})();
