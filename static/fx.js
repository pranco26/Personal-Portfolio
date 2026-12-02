/* fx.js: small, quiet touches: progress line, section highlight, reveal on scroll, skill bars. */
(() => {
  'use strict';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];

  const year = document.querySelector('[data-year]');
  if (year) year.textContent = new Date().getFullYear();

  /* scroll progress line */
  if (!reduce) {
    const bar = document.createElement('div');
    bar.className = 'fx-progress';
    document.body.append(bar);
    const onScroll = () => {
      const max = document.documentElement.scrollHeight - innerHeight;
      bar.style.transform = `scaleX(${max > 0 ? scrollY / max : 0})`;
    };
    addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  /* highlight the nav link of the section in view; close the mobile menu after a tap */
  const links = $$('.site-header nav a[href*="#"]');
  const sections = $$('main > section[id]');
  if (sections.length) {
    const spy = new IntersectionObserver(entries => {
      entries.forEach(e => {
        if (e.isIntersecting) links.forEach(a => a.classList.toggle('on', a.hash === '#' + e.target.id));
      });
    }, { rootMargin: '-45% 0px -50% 0px' });
    sections.forEach(s => spy.observe(s));
  }
  const check = document.getElementById('nav-check');
  if (check) links.forEach(a => a.addEventListener('click', () => { check.checked = false; }));

  /* skill bars: start empty and fill when scrolled into view */
  const bars = $$('.skill').map(el => {
    const fill = el.querySelector('.bar span');
    const target = fill.style.width;
    if (!reduce) fill.style.width = '0%';
    return { el, fill, target };
  });

  /* reveal on scroll */
  if (!reduce) {
    const targets = $$('.reveal');
    const counts = new Map();
    targets.forEach(el => {
      const n = counts.get(el.parentNode) || 0;
      counts.set(el.parentNode, n + 1);
      el.style.transitionDelay = Math.min(n, 5) * 70 + 'ms';
      el.classList.add('fx-pre');
    });
    const io = new IntersectionObserver(entries => {
      entries.forEach(e => {
        if (!e.isIntersecting) return;
        const el = e.target;
        io.unobserve(el);
        el.classList.remove('fx-pre');
        el.classList.add('fx-in');
        const b = bars.find(k => k.el === el);
        if (b) b.fill.style.width = b.target;
        setTimeout(() => { el.style.transitionDelay = ''; }, 1200);
      });
    }, { threshold: 0.15 });
    targets.forEach(el => io.observe(el));
  }
})();
