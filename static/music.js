/* music.js: background music with a play/pause button and volume, bottom-left on every page.
   The track is the one uploaded in Admin > Site info (or static/audio/music.mp3 if none was uploaded).
   If neither exists, no button is shown.
   Autoplay: the page tries to start the music on load. Browsers often block sound until the
   visitor interacts, so if that happens it starts on their first click, tap or key press. */
(() => {
  'use strict';
  const AUTOPLAY = true;            // set to false to start only when the button is pressed
  const DEFAULT_VOLUME = 0.3;
  const VOL_KEY = 'music-volume';
  const OFF_KEY = 'music-off';      // remembers when a visitor turned the music off
  const src = new URL(document.currentScript.dataset.src, location.href).href;

  fetch(src, { method: 'HEAD' }).then(r => { if (r.ok) init(); }).catch(() => {});

  function init() {
    let vol = DEFAULT_VOLUME, off = false;
    try {
      const v = parseFloat(localStorage.getItem(VOL_KEY));
      if (v >= 0 && v <= 1) vol = v;
      off = localStorage.getItem(OFF_KEY) === '1';
    } catch (e) {}

    const css = document.createElement('style');
    css.textContent = `
      .mx { position: fixed; left: 22px; bottom: 22px; z-index: 40; display: flex; align-items: center; padding: 6px; border-radius: 999px;
            background: rgba(0,0,0,.6); border: 1px solid #a020f0; backdrop-filter: blur(6px); }
      .mx-btn { width: 44px; height: 44px; border-radius: 50%; border: 0; background: #4b0082; cursor: pointer; display: grid; place-items: center; }
      .mx-btn:hover { background: #8a00d4; }
      .mx-bars { display: flex; gap: 3px; align-items: flex-end; height: 18px; }
      .mx-bars i { width: 3px; background: #e6c8ff; border-radius: 2px; height: 35%; }
      .mx-bars i:nth-child(2) { height: 70%; } .mx-bars i:nth-child(3) { height: 50%; } .mx-bars i:nth-child(4) { height: 85%; }
      .mx.playing .mx-bars i { animation: mx-eq 1s ease-in-out infinite; }
      .mx.playing .mx-bars i:nth-child(2) { animation-delay: -.3s; } .mx.playing .mx-bars i:nth-child(3) { animation-delay: -.6s; } .mx.playing .mx-bars i:nth-child(4) { animation-delay: -.15s; }
      @keyframes mx-eq { 0%, 100% { height: 25%; } 50% { height: 100%; } }
      .mx:not(.playing):not(.touched) .mx-btn { animation: mx-pulse 2.2s ease-out infinite; }
      @keyframes mx-pulse { 0% { box-shadow: 0 0 0 0 rgba(199,125,255,.7); } 100% { box-shadow: 0 0 0 16px rgba(199,125,255,0); } }
      .mx-vol { width: 0; opacity: 0; margin: 0; accent-color: #c77dff; transition: width .25s, opacity .25s, margin .25s; }
      .mx:hover .mx-vol, .mx:focus-within .mx-vol { width: 90px; opacity: 1; margin: 0 10px 0 8px; }
      @media (pointer: coarse) { .mx-vol { display: none; } }
      @media (prefers-reduced-motion: reduce) { .mx.playing .mx-bars i, .mx:not(.playing):not(.touched) .mx-btn { animation: none; } }`;
    document.head.append(css);

    const root = document.createElement('div');
    root.className = 'mx';
    root.setAttribute('role', 'group');
    root.setAttribute('aria-label', 'Background music');
    root.innerHTML = `<button class="mx-btn" type="button" aria-pressed="false" aria-label="Play background music">
        <span class="mx-bars" aria-hidden="true"><i></i><i></i><i></i><i></i></span></button>
      <input class="mx-vol" type="range" min="0" max="100" value="${Math.round(vol * 100)}" aria-label="Music volume">`;
    document.body.append(root);
    const btn = root.querySelector('.mx-btn');
    const slider = root.querySelector('.mx-vol');

    const audio = new Audio();
    audio.preload = 'auto';
    audio.loop = true;
    audio.src = src;

    let playing = false, fader = 0, cancelWait = () => {};
    const remember = isOff => { try { localStorage.setItem(OFF_KEY, isOff ? '1' : '0'); } catch (e) {} };
    const fadeTo = (to, ms, done) => {
      clearInterval(fader);
      const from = audio.volume, t0 = performance.now();
      fader = setInterval(() => {
        const k = Math.min(1, (performance.now() - t0) / ms);
        audio.volume = from + (to - from) * k;
        if (k === 1) { clearInterval(fader); if (done) done(); }
      }, 30);
    };
    const setUI = on => {
      root.classList.toggle('playing', on);
      btn.setAttribute('aria-pressed', String(on));
      btn.setAttribute('aria-label', on ? 'Pause background music' : 'Play background music');
    };
    const play = () => {
      audio.volume = 0;
      return audio.play().then(() => { playing = true; setUI(true); fadeTo(vol, 900); });
    };
    const pause = () => { playing = false; setUI(false); fadeTo(0, 500, () => audio.pause()); };

    btn.addEventListener('click', () => {
      root.classList.add('touched');
      cancelWait();
      if (playing) { pause(); remember(true); }
      else { play().then(() => remember(false)).catch(() => {}); }
    });

    slider.addEventListener('input', () => {
      vol = slider.value / 100;
      clearInterval(fader);
      audio.volume = vol;
      try { localStorage.setItem(VOL_KEY, String(vol)); } catch (e) {}
    });

    /* pause while the tab is in the background, resume when the visitor returns */
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) { clearInterval(fader); audio.pause(); }
      else if (playing) { audio.volume = 0; audio.play().then(() => fadeTo(vol, 500)).catch(() => {}); }
    });

    /* autoplay: try now; if the browser blocks it, start on the first click, tap or key press */
    if (AUTOPLAY && !off) {
      play().catch(() => {
        const events = ['pointerdown', 'pointerup', 'keydown', 'touchend'];
        const go = e => {
          if (btn.contains(e.target)) return;      // the button handles its own click
          if (playing) { cancelWait(); return; }
          play().then(cancelWait).catch(() => {});
        };
        cancelWait = () => { events.forEach(ev => removeEventListener(ev, go, true)); cancelWait = () => {}; };
        events.forEach(ev => addEventListener(ev, go, true));
      });
    }
  }
})();
