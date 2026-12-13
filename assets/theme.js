(function () {
  var d = document.documentElement, b = document.querySelector('.themebtn');
  if (!b) return;
  var ar = d.lang === 'ar';
  var label = { dark: ar ? 'التبديل إلى الوضع الفاتح' : 'Switch to light mode', light: ar ? 'التبديل إلى الوضع الداكن' : 'Switch to dark mode' };
  var color = { light: '#0403FA', dark: '#0B0C10' };
  function saved() { try { var t = localStorage.getItem('kz-theme'); return t === 'light' || t === 'dark' ? t : null; } catch (e) { return null; } }
  function set(t) {
    d.setAttribute('data-theme', t);
    b.setAttribute('aria-pressed', t === 'dark' ? 'true' : 'false');
    b.setAttribute('aria-label', label[t]);
    var m = document.querySelectorAll('meta[name=theme-color]');
    for (var i = 0; i < m.length; i++) m[i].setAttribute('content', color[t]);
  }
  set(d.getAttribute('data-theme') === 'dark' ? 'dark' : 'light');
  b.addEventListener('click', function () {
    var t = d.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    set(t);
    try { localStorage.setItem('kz-theme', t); } catch (e) {}
  });
  // Follow the system setting while the visitor has not chosen a theme.
  if (window.matchMedia) {
    var mq = matchMedia('(prefers-color-scheme: dark)');
    var on = function (e) { if (!saved()) set(e.matches ? 'dark' : 'light'); };
    if (mq.addEventListener) mq.addEventListener('change', on);
  }
})();
