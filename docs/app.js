/* OmniScribe landing — interactions */
(() => {
  "use strict";
  const $ = (s, c = document) => c.querySelector(s);
  const $$ = (s, c = document) => [...c.querySelectorAll(s)];
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = matchMedia("(pointer: fine)").matches;

  /* ---- scroll progress + nav ---- */
  const progress = $("#progress"), nav = $("#nav");
  const onScroll = () => {
    const max = document.documentElement.scrollHeight - innerHeight;
    progress.style.width = (max > 0 ? (scrollY / max) * 100 : 0) + "%";
    nav.classList.toggle("scrolled", scrollY > 24);
    // orb parallax
    if (!reduceMotion) {
      $(".orb-1").style.transform = `translateY(${scrollY * 0.12}px)`;
      $(".orb-2").style.transform = `translateY(${scrollY * -0.08}px)`;
      $(".orb-3").style.transform = `translateY(${scrollY * -0.05}px)`;
    }
  };
  addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* ---- mobile menu ---- */
  const burger = $("#navBurger"), menu = $("#mobileMenu");
  function setMenu(open) {
    burger.classList.toggle("open", open);
    menu.classList.toggle("open", open);
    burger.setAttribute("aria-expanded", String(open));
    burger.setAttribute("aria-label", open ? "Close menu" : "Open menu");
  }
  burger.addEventListener("click", () => setMenu(!menu.classList.contains("open")));
  $$(".mobile-menu a").forEach(a => a.addEventListener("click", () => setMenu(false)));
  addEventListener("keydown", e => { if (e.key === "Escape") setMenu(false); });
  document.addEventListener("click", e => {
    if (menu.classList.contains("open") && !menu.contains(e.target) && !burger.contains(e.target)) setMenu(false);
  });
  addEventListener("resize", () => { if (innerWidth > 980) setMenu(false); }, { passive: true });

  /* ---- cursor glow ---- */
  const glow = $("#cursorGlow");
  if (finePointer && !reduceMotion) {
    addEventListener("pointermove", e => {
      glow.style.opacity = 1;
      glow.style.left = e.clientX + "px";
      glow.style.top = e.clientY + "px";
    }, { passive: true });
    addEventListener("pointerleave", () => glow.style.opacity = 0);
  }

  /* ---- reveal on scroll (staggered) ---- */
  const io = new IntersectionObserver(entries => {
    entries.forEach(en => {
      if (en.isIntersecting) {
        const el = en.target;
        const siblings = $$(".reveal", el.parentElement).filter(x => x.parentElement === el.parentElement);
        const idx = siblings.indexOf(el);
        el.style.transitionDelay = Math.min(idx * 70, 350) + "ms";
        el.classList.add("in");
        io.unobserve(el);
      }
    });
  }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
  $$(".reveal").forEach(el => io.observe(el));

  /* ---- marquee: duplicate for seamless loop ---- */
  const track = $("#marqueeTrack");
  track.innerHTML += track.innerHTML;

  /* ---- 3D tilt ---- */
  function tilt(stage, target, strength) {
    if (!finePointer || reduceMotion) return;
    stage.addEventListener("pointermove", e => {
      const r = stage.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5;
      const y = (e.clientY - r.top) / r.height - 0.5;
      target.style.transform = `rotateY(${x * strength}deg) rotateX(${-y * strength * 0.8}deg)`;
    });
    stage.addEventListener("pointerleave", () => target.style.transform = "");
  }
  tilt($("#heroStage"), $("#pill3d"), 20);
  const shot = $("#shotFrame");
  tilt(shot.parentElement, shot, 7);

  /* ---- interactive pill + visualizer ---- */
  const pill = $("#appPill"), mic = $("#micBtn"), status = $("#pillStatus");
  const bars = $$("#viz span");
  let listening = false, levels = bars.map(() => 0), targets = bars.map(() => 0);
  let statusTimer = null;

  function setListening(on) {
    listening = on;
    pill.classList.toggle("listening", on);
    clearTimeout(statusTimer);
    if (on) {
      status.textContent = "Listening…";
      status.style.color = "";
    } else {
      status.textContent = "Voice Transcribed";
      status.style.color = "var(--green)";
      statusTimer = setTimeout(() => {
        status.textContent = "Tap the mic to try it";
        status.style.color = "";
      }, 2200);
    }
  }
  mic.addEventListener("click", e => { e.stopPropagation(); setListening(!listening); });
  pill.addEventListener("click", () => setListening(!listening));
  pill.addEventListener("keydown", e => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); setListening(!listening); }
  });

  // voice-like envelope: bursts + syllable rhythm (paused when off-screen)
  let burst = 0, nextBurst = 0;
  let pillVisible = true, vizRunning = false;
  function vizLoop(t) {
    if (!pillVisible) { vizRunning = false; return; }
    if (listening) {
      if (t > nextBurst) { burst = 0.55 + Math.random() * 0.45; nextBurst = t + 260 + Math.random() * 700; }
      burst *= 0.985;
      bars.forEach((b, i) => {
        const syll = Math.sin(t / 90 + i * 1.7) ** 2;
        targets[i] = Math.max(0.08, burst * (0.35 + 0.65 * syll) * (0.6 + Math.random() * 0.4));
      });
    } else {
      targets = targets.map(() => 0);
    }
    bars.forEach((b, i) => {
      const k = targets[i] > levels[i] ? 0.5 : 0.12; // fast attack, slow decay
      levels[i] += (targets[i] - levels[i]) * k;
      b.style.height = (5 + levels[i] * 27) + "px";
    });
    requestAnimationFrame(vizLoop);
  }
  function startViz() { if (!vizRunning) { vizRunning = true; requestAnimationFrame(vizLoop); } }
  new IntersectionObserver(([e]) => { pillVisible = e.isIntersecting; if (pillVisible) startViz(); }).observe(pill);
  startViz();

  /* ---- ambient hero waveform (pointer-reactive) ---- */
  const cv = $("#heroWave"), ctx = cv.getContext("2d");
  let W = 0, H = 0, px = 0.5, py = 0.5, energy = 0;
  function sizeCanvas() {
    const dpr = Math.min(devicePixelRatio || 1, 2);
    W = cv.clientWidth; H = cv.clientHeight;
    cv.width = W * dpr; cv.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  sizeCanvas();
  addEventListener("resize", sizeCanvas);
  addEventListener("pointermove", e => {
    px = e.clientX / innerWidth; py = e.clientY / innerHeight;
  }, { passive: true });
  let heroVisible = true, waveRunning = false;
  function waveLoop(t) {
    if (!heroVisible) { waveRunning = false; return; }
    energy += ((listening ? 1 : 0.25) - energy) * 0.04;
    ctx.clearRect(0, 0, W, H);
    const layers = [
      { a: 16, f: 0.012, s: 0.0016, c: "rgba(79,140,255,0.55)" },
      { a: 11, f: 0.019, s: -0.0011, c: "rgba(127,176,255,0.3)" },
      { a: 7, f: 0.027, s: 0.0023, c: "rgba(167,139,250,0.18)" }
    ];
    layers.forEach((L, li) => {
      ctx.beginPath();
      for (let x = 0; x <= W; x += 4) {
        const near = Math.exp(-((x / W - px) ** 2) * 14);
        const amp = L.a * (0.4 + energy) * (1 + near * 1.6);
        const y = H * 0.55 + Math.sin(x * L.f + t * L.s + li * 2) * amp
          + Math.sin(x * L.f * 2.7 + t * L.s * 1.6) * amp * 0.35;
        x === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
      }
      ctx.strokeStyle = L.c;
      ctx.lineWidth = 1.6;
      ctx.stroke();
    });
    requestAnimationFrame(waveLoop);
  }
  function startWave() { if (!waveRunning && !reduceMotion) { waveRunning = true; requestAnimationFrame(waveLoop); } }
  new IntersectionObserver(([e]) => { heroVisible = e.isIntersecting; if (heroVisible) startWave(); }).observe($(".hero"));
  startWave();

  /* ---- install tabs ---- */
  $$(".tab").forEach(tab => tab.addEventListener("click", () => {
    $$(".tab").forEach(t => { t.classList.remove("active"); t.setAttribute("aria-selected", "false"); });
    $$(".tab-panel").forEach(p => p.classList.remove("active"));
    tab.classList.add("active");
    tab.setAttribute("aria-selected", "true");
    $("#panel-" + tab.dataset.tab).classList.add("active");
  }));

  /* ---- pressable keycaps ---- */
  $$("kbd.big").forEach(k => {
    const press = () => { k.classList.add("pressed"); setTimeout(() => k.classList.remove("pressed"), 220); };
    k.addEventListener("click", press);
  });
  $("#keyCombo").addEventListener("click", e => {
    if (e.target === e.currentTarget) $$("kbd.big").forEach((k, i) => setTimeout(() => k.click(), i * 130));
  });

  /* ---- anchor offset for fixed nav ---- */
  $$("section[id], main[id]").forEach(s => s.style.scrollMarginTop = "76px");
})();