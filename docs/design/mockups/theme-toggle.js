/* Theme toggle for the mockup gallery — dark/light first-class, per
   docs/design/11-STACK-STANDARD.md. Reads/writes <html data-theme>.
   Presentation: an ICON toggle (sun = light · moon = dark) in the topbar,
   before the bell — never a floating pill. On the index (no topbar) it sits
   on the hero's top-right corner. */
(function () {
  var KEY = 'voyant-theme';
  var saved = localStorage.getItem(KEY) || 'dark';
  document.documentElement.setAttribute('data-theme', saved);

  function iconFor(theme) {
    return theme === 'dark' ? 'dark_mode' : 'light_mode';
  }

  document.addEventListener('DOMContentLoaded', function () {
    var btn = document.createElement('button');
    btn.className = 'btn-icon';
    btn.setAttribute('aria-label', 'Cambiar tema claro / oscuro');
    btn.setAttribute('title', 'Tema: claro / oscuro');

    function paint() {
      var theme = document.documentElement.getAttribute('data-theme');
      btn.innerHTML = '<span class="mi">' + iconFor(theme) + '</span>';
      btn.setAttribute('aria-pressed', theme === 'dark' ? 'true' : 'false');
    }
    paint();

    btn.addEventListener('click', function () {
      var next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      localStorage.setItem(KEY, next);
      paint();
    });

    var actions = document.querySelector('.topbar .actions');
    if (actions) {
      // place right before the bell (notifications)
      var bell = actions.querySelector('[aria-label="Inbox"]');
      if (bell) actions.insertBefore(btn, bell);
      else actions.appendChild(btn);
    } else {
      var hero = document.querySelector('.idx-hero');
      if (hero) {
        hero.appendChild(btn);
        btn.classList.add('hero-theme');
      } else {
        document.body.appendChild(btn);
      }
    }
  });
})();
