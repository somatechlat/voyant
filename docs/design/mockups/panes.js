/* Pane collapse for the mockup gallery.
   Menú = left sidebar · Inspector = right detail panel · Agente = chat window.
   Left and right panels are COLLAPSIBLE from the topbar AND from the chevron
   buttons inside the panels themselves (js-side / js-detail). A collapsed
   strip expands again when clicked (except clicks on its own chevron). */
(function () {
  document.addEventListener('DOMContentLoaded', function () {
    var root = document.querySelector('.console') || document;
    var toggles = document.querySelectorAll('.pane-toggle');
    var sidebar = root.querySelector('.sidebar');
    var detail = root.querySelector('.detail') || root.querySelector('.rail');
    var overlay = root.querySelector('.agent-overlay:not(.inbox-overlay)');

    function wire(btn, fn) { if (btn) btn.addEventListener('click', fn); }
    wire(toggles[0], function () { if (sidebar) sidebar.classList.toggle('collapsed'); });
    wire(toggles[1], function () { if (detail) detail.classList.toggle('collapsed'); });
    wire(toggles[2], function () { if (overlay) overlay.classList.toggle('hidden'); });

    // in-panel chevron buttons: collapse / expand.
    // stopPropagation so the click does NOT reach the panel's strip handler
    // (which would immediately undo the collapse).
    document.querySelectorAll('.js-side').forEach(function (b) {
      b.addEventListener('click', function (e) {
        e.stopPropagation();
        if (sidebar) sidebar.classList.toggle('collapsed');
      });
    });
    document.querySelectorAll('.js-detail').forEach(function (b) {
      b.addEventListener('click', function (e) {
        e.stopPropagation();
        if (detail) detail.classList.toggle('collapsed');
      });
    });

    /* click a collapsed strip to expand it again — never when the click is
       the strip's own chevron button (already handled above) */
    [sidebar, detail].forEach(function (pane) {
      if (!pane) return;
      pane.addEventListener('click', function (e) {
        if (e.target.closest && e.target.closest('.pane-collapse')) return;
        if (pane.classList.contains('collapsed')) {
          pane.classList.remove('collapsed');
          e.stopPropagation();
        }
      });
    });
  });
})();
