// Light/dark toggle: nav button (.theme-toggle) and hero image with data-night.
(function () {
  var root = document.documentElement;
  var hero = document.querySelector('.hero-img[data-night]');
  var day = hero ? hero.getAttribute('src') : null;

  function setHero(on) { if (hero) hero.src = on ? hero.getAttribute('data-night') : day; }

  function apply(on) {
    root.classList.toggle('dark', on);
    localStorage.setItem('dark', on ? '1' : '0');
    setHero(on);
  }

  function toggle() {
    var going = !root.classList.contains('dark');
    if (!hero) return apply(going);
    hero.style.opacity = '0';
    setTimeout(function () { apply(going); hero.style.opacity = ''; }, 200);
  }

  if (root.classList.contains('dark')) setHero(true);
  if (hero) hero.addEventListener('click', toggle);
  var btns = document.querySelectorAll('.theme-toggle');
  for (var i = 0; i < btns.length; i++) btns[i].addEventListener('click', toggle);
})();
