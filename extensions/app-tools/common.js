/* 176 四款工具共享：主题切换（浅色/深色均为一等公民）、Stage 指标、粒子背景。
   粒子在 reduced-motion 下不启动；所有等待动画必须绑定真实进度，由页面脚本驱动。 */
(function () {
  const html = document.documentElement;
  const saved = localStorage.getItem('gd-tools-theme');
  if (saved) html.dataset.theme = saved;
  else if (!html.dataset.theme) html.dataset.theme = matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';

  window.addEventListener('error', e => {
    let bar = document.getElementById('gdt-error');
    if (!bar) {
      bar = document.createElement('div');
      bar.id = 'gdt-error';
      bar.style.cssText = 'position:fixed;left:0;right:0;bottom:0;z-index:99;padding:10px 16px;background:#7a2430;color:#fff;font:12px/1.5 ui-monospace,monospace;white-space:pre-wrap';
      document.body.appendChild(bar);
    }
    bar.textContent = '脚本错误：' + e.message + ' @ ' + (e.filename || '').split('/').pop() + ':' + e.lineno;
  });

  window.GDT = {
    toggleTheme(btn) {
      const next = html.dataset.theme === 'dark' ? 'light' : 'dark';
      html.dataset.theme = next;
      localStorage.setItem('gd-tools-theme', next);
      if (btn) btn.textContent = next === 'dark' ? '浅色' : '深色';
    },
    bump(el) {
      if (!el) return;
      el.classList.remove('bump'); void el.offsetWidth; el.classList.add('bump');
    },
    setMet(id, value) {
      const el = document.getElementById(id);
      if (!el) return;
      const b = el.tagName === 'B' ? el : el.querySelector('b');
      if (!b) return;
      if (b.textContent !== String(value)) {
        b.textContent = value;
        GDT.bump(el.closest('.met') || el);
      }
    },
    timer() { const t0 = performance.now(); return () => ((performance.now() - t0) / 1000).toFixed(2); },
  };

  document.addEventListener('DOMContentLoaded', () => {
    const btn = document.getElementById('theme-toggle');
    if (btn) {
      btn.textContent = html.dataset.theme === 'dark' ? '浅色' : '深色';
      btn.addEventListener('click', () => GDT.toggleTheme(btn));
    }
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
    const canvas = document.querySelector('canvas.sky');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    let w, h, parts;
    function resize() {
      w = canvas.width = canvas.offsetWidth * devicePixelRatio;
      h = canvas.height = canvas.offsetHeight * devicePixelRatio;
    }
    function seed() {
      parts = Array.from({ length: 42 }, () => ({
        x: Math.random() * w, y: Math.random() * h,
        r: (Math.random() * 1.4 + .5) * devicePixelRatio,
        vx: (Math.random() - .5) * .12 * devicePixelRatio,
        vy: (Math.random() - .5) * .12 * devicePixelRatio,
        a: Math.random() * .5 + .12,
      }));
    }
    resize(); seed();
    addEventListener('resize', () => { resize(); seed(); });
    (function tick() {
      ctx.clearRect(0, 0, w, h);
      const dark = html.dataset.theme === 'dark';
      for (const p of parts) {
        p.x = (p.x + p.vx + w) % w; p.y = (p.y + p.vy + h) % h;
        ctx.beginPath(); ctx.arc(p.x, p.y, p.r, 0, 7);
        ctx.fillStyle = dark ? `rgba(199,208,255,${p.a})` : `rgba(25,27,34,${p.a * .35})`;
        ctx.fill();
      }
      requestAnimationFrame(tick);
    })();
  });
})();
