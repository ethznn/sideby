'use strict';

function setupLanguagePicker() {
  const links = [...document.querySelectorAll('.languages a[lang]')];
  const destinations = new Map(links.map(link => [link.lang, link]));
  const picker = document.querySelector('details.languages');
  if (!picker) return;

  const key = 'sideby.homepage.language';
  function remember(language) {
    try { localStorage.setItem(key, language); } catch { /* Storage is optional. */ }
  }
  picker.addEventListener('keydown', event => {
    if (event.key === 'Escape' && picker.open) {
      picker.open = false;
      picker.querySelector('summary').focus();
    }
  });
  picker.addEventListener('focusout', event => {
    if (event.relatedTarget && !picker.contains(event.relatedTarget)) picker.open = false;
  });
  document.addEventListener('click', event => {
    if (picker.open && !picker.contains(event.target)) picker.open = false;
  });
  function syncLinks() {
    for (const link of links) link.hash = location.hash;
  }
  syncLinks();
  window.addEventListener('hashchange', syncLinks);
  for (const link of links) link.addEventListener('click', () => remember(link.lang));

  const current = new URL(location.href);
  if (!document.querySelector('.hero') || document.documentElement.lang !== 'en') return;
  if (current.searchParams.get('lang') === 'en') {
    remember('en');
    return;
  }
  let preference;
  try { preference = localStorage.getItem(key); } catch { /* Use browser preferences. */ }
  if (!destinations.has(preference)) {
    preference = undefined;
    for (const tag of navigator.languages || [navigator.language]) {
      let locale;
      try { locale = new Intl.Locale(tag); } catch { continue; }
      const code = locale.language;
      if (code === 'zh' && locale.maximize().script !== 'Hant') continue;
      preference = links.find(link => link.lang.split('-')[0] === code)?.lang;
      if (preference) break;
    }
  }
  if (preference && preference !== 'en') {
    const target = new URL(destinations.get(preference).href);
    target.search = current.search;
    target.hash = current.hash;
    location.replace(target.href);
  }
}
setupLanguagePicker();

// Only the hero may start automatically. Every film stops outside the viewport
// or in a background tab; short examples start only when the visitor presses play.
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
for (const film of document.querySelectorAll('video')) {
  let inView = false;
  let automatic = film.dataset.autoplay === 'true' && !reducedMotion.matches;
  let resumePlayback = false;
  function updatePlayback() {
    if (document.hidden || !inView) {
      if (!film.paused) {
        resumePlayback = true;
        film.pause();
      }
      return;
    }
    if (automatic || resumePlayback) {
      automatic = false;
      resumePlayback = false;
      film.play().catch(() => { /* Native controls remain available. */ });
    }
  }
  film.addEventListener('play', () => {
    automatic = false;
    if (document.hidden || !inView) updatePlayback();
  });
  film.addEventListener('pause', () => {
    if (!document.hidden && inView) resumePlayback = false;
  });
  new IntersectionObserver(entries => {
    inView = entries[0].isIntersecting;
    updatePlayback();
  }, { threshold: 0.15 }).observe(film);
  document.addEventListener('visibilitychange', updatePlayback);
  reducedMotion.addEventListener('change', event => {
    if (event.matches) {
      automatic = false;
      resumePlayback = false;
      film.pause();
    }
  });
}
