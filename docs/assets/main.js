/* Androtools — effects: particles, split text, magnetic buttons, reveal, lightbox */
(() => {
  'use strict';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- Split text ---------- */
  const split = (el, soft = false) => {
    if (!el || el.dataset.done) return;
    const text = el.textContent.trim();
    el.textContent = '';
    Array.from(text).forEach((ch, i) => {
      const span = document.createElement('span');
      span.className = soft ? 'char' : 'char';
      span.textContent = ch === ' ' ? '\u00A0' : ch;
      span.style.animationDelay = `${soft ? 260 + i * 26 : i * 62}ms`;
      el.appendChild(span);
    });
    el.dataset.done = '1';
  };
  document.querySelectorAll('[data-split]').forEach(el => split(el));
  document.querySelectorAll('[data-split-soft]').forEach(el => split(el, true));

  /* ---------- Magnetic buttons ---------- */
  document.querySelectorAll('.magnetic').forEach(btn => {
    const inner = btn.querySelector('.btn-inner') || btn;
    const move = e => {
      if (reduce) return;
      const r = btn.getBoundingClientRect();
      const x = e.clientX - (r.left + r.width / 2);
      const y = e.clientY - (r.top + r.height / 2);
      inner.style.transform = `translate(${x * 0.28}px, ${y * 0.38}px)`;
      btn.style.setProperty('--mx', `${((x / r.width) + 0.5) * 100}%`);
    };
    const reset = () => { inner.style.transform = ''; };
    btn.addEventListener('mousemove', move);
    btn.addEventListener('mouseleave', reset);
    btn.addEventListener('blur', reset);
  });

  /* ---------- Scroll reveal + progress ---------- */
  const revealables = document.querySelectorAll('[data-reveal]');
  if ('IntersectionObserver' in window && !reduce) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('in');
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
    revealables.forEach(el => io.observe(el));
  } else {
    revealables.forEach(el => el.classList.add('in'));
  }

  const progress = document.querySelector('.scroll-progress');
  const onScroll = () => {
    const max = document.documentElement.scrollHeight - innerHeight;
    if (progress) progress.style.width = `${max > 0 ? (scrollY / max) * 100 : 0}%`;
  };
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  /* ---------- Cursor glow ---------- */
  const glow = document.querySelector('.cursor-glow');
  if (glow && matchMedia('(pointer: fine)').matches) {
    let tx = innerWidth / 2, ty = innerHeight / 2, x = tx, y = ty;
    addEventListener('mousemove', e => {
      tx = e.clientX; ty = e.clientY;
      glow.style.opacity = '1';
    }, { passive: true });
    const loop = () => {
      x += (tx - x) * 0.09;
      y += (ty - y) * 0.09;
      glow.style.transform = `translate(${x}px, ${y}px) translate(-50%, -50%)`;
      requestAnimationFrame(loop);
    };
    if (!reduce) loop();
    else glow.style.opacity = '0';
  }

  /* ---------- Particle network ---------- */
  const canvas = document.getElementById('particles');
  if (canvas) {
    const ctx = canvas.getContext('2d');
    let w = 0, h = 0, dpr = 1, nodes = [], raf = null;
    const mouse = { x: -9999, y: -9999 };

    const resize = () => {
      dpr = Math.min(devicePixelRatio || 1, 2);
      w = innerWidth; h = innerHeight;
      canvas.width = w * dpr; canvas.height = h * dpr;
      canvas.style.width = w + 'px'; canvas.style.height = h + 'px';
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const count = Math.min(85, Math.max(28, Math.floor(w / 18)));
      nodes = Array.from({ length: count }, () => ({
        x: Math.random() * w, y: Math.random() * h,
        vx: (Math.random() - .5) * .32, vy: (Math.random() - .5) * .32,
        r: Math.random() * 1.5 + .6
      }));
      if (reduce) draw();
    };

    const draw = () => {
      ctx.clearRect(0, 0, w, h);
      const link = 132;
      for (let i = 0; i < nodes.length; i++) {
        const a = nodes[i];
        if (!reduce) {
          a.x += a.vx; a.y += a.vy;
          if (a.x < 0 || a.x > w) a.vx *= -1;
          if (a.y < 0 || a.y > h) a.vy *= -1;
          const dx = a.x - mouse.x, dy = a.y - mouse.y;
          const d2 = dx * dx + dy * dy;
          if (d2 < 16000 && d2 > 1) {
            const f = (16000 - d2) / 16000 * .55;
            const d = Math.sqrt(d2);
            a.x += (dx / d) * f; a.y += (dy / d) * f;
          }
        }
        for (let j = i + 1; j < nodes.length; j++) {
          const b = nodes[j];
          const dx = a.x - b.x, dy = a.y - b.y;
          const dist = Math.hypot(dx, dy);
          if (dist < link) {
            ctx.strokeStyle = `rgba(57,255,136,${(1 - dist / link) * 0.16})`;
            ctx.lineWidth = 1;
            ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
          }
        }
        ctx.fillStyle = 'rgba(57,255,136,.68)';
        ctx.beginPath(); ctx.arc(a.x, a.y, a.r, 0, Math.PI * 2); ctx.fill();
      }
      if (!reduce) raf = requestAnimationFrame(draw);
    };

    resize();
    if (!reduce) draw();
    addEventListener('resize', () => { cancelAnimationFrame(raf); resize(); if (!reduce) draw(); }, { passive: true });
    addEventListener('mousemove', e => { mouse.x = e.clientX; mouse.y = e.clientY; }, { passive: true });
    document.addEventListener('visibilitychange', () => {
      if (reduce) return;
      if (document.hidden) cancelAnimationFrame(raf);
      else draw();
    });
  }

  /* ---------- Gallery lightbox ---------- */
  const lb = document.getElementById('lightbox');
  if (lb) {
    const img = lb.querySelector('img');
    const cap = lb.querySelector('p');
    document.querySelectorAll('.shot').forEach(shot => {
      const open = () => {
        img.src = shot.querySelector('img').src;
        img.alt = shot.querySelector('img').alt;
        cap.textContent = shot.dataset.caption || shot.querySelector('figcaption').textContent;
        lb.showModal();
      };
      shot.addEventListener('click', open);
      shot.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(); }
      });
    });
    lb.querySelector('.lb-close').addEventListener('click', () => lb.close());
    lb.addEventListener('click', e => { if (e.target === lb) lb.close(); });
  }
})();
