#!/usr/bin/env python3
"""Builds Alban & His Ora, Episode 1 (HyperFrames, 1080x1920).

Writes index.html and compositions/*.html from assets/words.json (ElevenLabs
word timings) and assets/mouth.json (12 fps mouth states from the voice files).
Re-run after changing timings: python3 build.py
"""
import json, pathlib, random

ROOT = pathlib.Path(__file__).parent
W, H = 1080, 1920
WORDS = json.loads((ROOT / "assets/words.json").read_text())
MOUTH = json.loads((ROOT / "assets/mouth.json").read_text())
DUR = {"s1": 6.11, "s2": 9.48, "s3": 3.47, "s4": 7.08, "s5": 6.53,
       "s6": 8.75, "s7": 4.60, "s8": 7.97, "s9": 3.79}
SPEAKER = {"s1": "ora", "s2": "alban", "s3": "alban", "s4": "ora", "s5": "alban",
           "s6": "ora", "s7": "alban", "s8": "ora", "s9": "ora"}

# Scene slots (global seconds) and where each line starts inside its scene.
SCENES = [  # id, start, end, voice offset inside scene
    ("p1", 0.00, 6.60, 0.30),
    ("s2", 6.60, 16.35, 0.15),
    ("s3", 16.35, 20.10, 0.10),
    ("s4", 20.10, 27.45, 0.15),
    ("s5", 27.45, 34.25, 0.15),
    ("s6", 34.25, 43.20, 0.10),
    ("s7", 43.20, 48.05, 0.15),
    ("s8", 48.05, 56.30, 0.15),
    ("p9", 56.30, 61.00, 0.15),
]
TOTAL = 61.0
LINE = {"p1": "s1", "s2": "s2", "s3": "s3", "s4": "s4", "s5": "s5",
        "s6": "s6", "s7": "s7", "s8": "s8", "p9": "s9"}

PAL = {
    "wall": "#2b1d1f", "wall2": "#3c2826", "ochre": "#c98d4f", "red": "#e2402f",
    "cream": "#f3e6cf", "felt": "#27384a", "felt2": "#1d2b3a", "wood": "#6b3e22",
    "wood2": "#8a5530", "skin": "#d9b98a",
}

# ---------------------------------------------------------------- helpers
def rnd(seed):
    r = random.Random(seed)
    return r

CLAY_DEFS = """
  <filter id="{p}-clay" x="-5%" y="-5%" width="110%" height="110%">
    <feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="{seed}" result="n"/>
    <feDisplacementMap in="SourceGraphic" in2="n" scale="7" xChannelSelector="R" yChannelSelector="G"/>
  </filter>
  <filter id="{p}-grain" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="{seed}" stitchTiles="stitch"/>
    <feColorMatrix type="matrix" values="0 0 0 0 0.35  0 0 0 0 0.25  0 0 0 0 0.18  0 0 0 0.55 0"/>
  </filter>
  <filter id="{p}-glow" x="-50%" y="-50%" width="200%" height="200%">
    <feGaussianBlur stdDeviation="14"/>
  </filter>
  <filter id="{p}-soft" x="-50%" y="-50%" width="200%" height="200%">
    <feGaussianBlur stdDeviation="5"/>
  </filter>
"""


def bedroom_svg(p, castle=False, dim=1.0):
    """The miniature bedroom set: felt night window, rug-pattern wallpaper,
    grandfather's framed photo, lamp glow. Drawn, slightly lumpy, like clay."""
    diamonds = "".join(
        f'<path d="M{x} 1160 l28 -34 l28 34 l-28 34 z" fill="none" stroke="{PAL["red"]}" stroke-width="9" opacity="0.85"/>'
        for x in range(-20, 1100, 74))
    zig = " ".join(f"{x},{1236 if (x // 37) % 2 else 1212}" for x in range(-20, 1120, 37))
    castle_svg = ""
    if castle:
        castle_svg = f"""
      <g id="{p}-castle" filter="url(#{p}-clay)">
        <path d="M150 760 Q300 640 520 700 L520 860 L150 860 Z" fill="#33463a"/>
        <path d="M240 700 h40 v-30 h18 v30 h30 v-55 h20 v20 h16 v-20 h20 v55 h34 v-30 h18 v30 h40 v60 h-236 z" fill="#4a4140"/>
        <rect x="236" y="700" width="244" height="18" fill="#3c3534"/>
      </g>
      <g id="{p}-castle-lights" opacity="0">
        <rect x="300" y="712" width="10" height="16" rx="3" fill="#ffb347"/>
        <rect x="352" y="684" width="10" height="16" rx="3" fill="#ffb347"/>
        <rect x="408" y="712" width="10" height="16" rx="3" fill="#ffb347"/>
        <ellipse cx="360" cy="720" rx="150" ry="70" fill="#ff8a3d" opacity="0.35" filter="url(#{p}-glow)"/>
      </g>"""
    return f"""
<svg class="set" viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg">
  <defs>{CLAY_DEFS.format(p=p, seed=7)}
    <radialGradient id="{p}-lamp" cx="0.85" cy="0.62" r="0.7">
      <stop offset="0" stop-color="#ffb05c" stop-opacity="0.55"/>
      <stop offset="0.5" stop-color="#a0522d" stop-opacity="0.18"/>
      <stop offset="1" stop-color="#000" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="{p}-sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#16203a"/><stop offset="1" stop-color="#2d3c5e"/>
    </linearGradient>
  </defs>
  <rect width="{W}" height="{H}" fill="{PAL['wall']}"/>
  <rect y="1100" width="{W}" height="820" fill="{PAL['wall2']}"/>
  <g filter="url(#{p}-clay)">{diamonds}
    <polyline points="{zig}" fill="none" stroke="{PAL['ochre']}" stroke-width="7" opacity="0.7"/>
  </g>
  <!-- window -->
  <g filter="url(#{p}-clay)">
    <rect x="110" y="430" width="460" height="470" rx="26" fill="url(#{p}-sky)"/>
    <circle cx="455" cy="545" r="48" fill="{PAL['cream']}"/>
    <circle cx="470" cy="535" r="44" fill="#21304f" opacity="0.25"/>
    <path d="M110 820 Q220 690 330 770 Q420 700 570 790 L570 900 L110 900 Z" fill="{PAL['felt']}"/>
    <path d="M110 870 Q260 790 400 850 Q500 820 570 860 L570 900 L110 900 Z" fill="{PAL['felt2']}"/>
  </g>{castle_svg}
  <g filter="url(#{p}-clay)">
    <rect x="96" y="416" width="488" height="498" rx="30" fill="none" stroke="{PAL['wood']}" stroke-width="30"/>
    <rect x="330" y="416" width="20" height="498" fill="{PAL['wood']}"/>
    <rect x="96" y="652" width="488" height="18" fill="{PAL['wood']}"/>
  </g>
  <!-- grandfather's photo -->
  <g filter="url(#{p}-clay)">
    <rect x="700" y="470" width="250" height="310" rx="18" fill="{PAL['wood2']}"/>
    <rect x="726" y="496" width="198" height="258" rx="10" fill="#cdb48c"/>
    <circle cx="825" cy="590" r="46" fill="#7d6346"/>
    <path d="M745 754 Q760 660 825 650 Q890 660 905 754 Z" fill="#6a5239"/>
    <path d="M800 612 q25 14 50 0" stroke="#e9dcc2" stroke-width="9" fill="none" stroke-linecap="round"/>
    <path d="M785 560 q40 -30 80 0" stroke="#e9dcc2" stroke-width="10" fill="none" stroke-linecap="round" opacity="0.8"/>
  </g>
  <rect width="{W}" height="{H}" fill="url(#{p}-lamp)"/>
  <rect width="{W}" height="{H}" fill="#000" opacity="{1 - dim:.2f}"/>
  <rect width="{W}" height="{H}" filter="url(#{p}-grain)" opacity="0.5"/>
</svg>"""


def blanket_svg(p, top=1430):
    """Foreground bed blanket: woven-rug stripes. Hides the bottom of busts."""
    stripes = ""
    y = top + 70
    for i, c in enumerate(["#8f2a20", PAL["cream"], "#1f1a18", PAL["red"], PAL["cream"], "#8f2a20"]):
        stripes += f'<rect x="-20" y="{y}" width="{W + 40}" height="{50 if i % 2 else 26}" fill="{c}"/>'
        y += 58 if i % 2 else 34
    diamonds = "".join(
        f'<path d="M{x} {top + 150} l30 -36 l30 36 l-30 36 z" fill="{PAL["cream"]}" opacity="0.9"/>'
        for x in range(-10, 1100, 90))
    return f"""
<svg class="fg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg">
  <defs>{CLAY_DEFS.format(p=p + 'b', seed=11)}</defs>
  <g filter="url(#{p}b-clay)">
    <path d="M-40 {top + 40} Q300 {top - 20} 540 {top + 10} Q800 {top + 40} 1120 {top - 10} L1120 {H + 40} L-40 {H + 40} Z" fill="#b8342a"/>
    {stripes}{diamonds}
  </g>
  <rect width="{W}" height="{H}" filter="url(#{p}b-grain)" opacity="0.35"/>
</svg>"""


def lahuta_svg(p, ecu=False):
    """The one-string lahuta. ECU: string runs corner to corner, finger plucks it."""
    if ecu:
        return f"""
<svg class="lahuta" viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg">
  <defs>{CLAY_DEFS.format(p=p + 'l', seed=3)}
    <radialGradient id="{p}-board" cx="0.45" cy="0.4" r="0.65">
      <stop offset="0" stop-color="#e8cfa0"/><stop offset="1" stop-color="#b58c5a"/>
    </radialGradient>
    <linearGradient id="{p}-side" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="#ffb066" stop-opacity="0.45"/><stop offset="0.6" stop-color="#000" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <rect width="{W}" height="{H}" fill="#1c1312"/>
  <g filter="url(#{p}l-clay)">
    <path d="M760 -60 L1120 -60 L1120 160 L640 760 L520 660 Z" fill="{PAL['wood']}"/>
    <path d="M700 -60 L760 -60 L520 660 L470 620 Z" fill="#4a2a17"/>
    <ellipse cx="420" cy="1330" rx="470" ry="640" transform="rotate(-24 420 1330)" fill="{PAL['wood']}"/>
    <ellipse cx="420" cy="1330" rx="410" ry="580" transform="rotate(-24 420 1330)" fill="url(#{p}-board)"/>
    <ellipse cx="300" cy="1700" rx="140" ry="40" transform="rotate(-24 300 1700)" fill="#5c3a22"/>
    <path d="M250 1530 l90 -40 l20 26 l-90 40 z" fill="#3b2416"/>
  </g>
  <g filter="url(#{p}l-clay)" opacity="0.55">
    <path d="M200 1200 q60 -40 120 0 t120 0" stroke="#8a5530" stroke-width="10" fill="none"/>
    <path d="M160 1320 q60 -40 120 0 t120 0" stroke="#8a5530" stroke-width="10" fill="none"/>
  </g>
  <g id="{p}-glowwrap">
    <path id="{p}-glowpath" d="M300 1510 Q600 880 980 120" stroke="#ff3b2f" stroke-width="70" fill="none" opacity="0.55" filter="url(#{p}-glow)"/>
  </g>
  <path id="{p}-string" d="M300 1510 Q600 880 980 120" stroke="#ff5a43" stroke-width="12" fill="none" stroke-linecap="round"/>
  <path id="{p}-stringcore" d="M300 1510 Q600 880 980 120" stroke="#ffd2b8" stroke-width="4" fill="none" stroke-linecap="round"/>
  <rect width="{W}" height="{H}" fill="url(#{p}-side)"/>
  <rect width="{W}" height="{H}" filter="url(#{p}l-grain)" opacity="0.5"/>
</svg>"""
    # held lahuta (mid shot, foreground, lower left)
    return f"""
<svg class="lahuta" viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg">
  <defs>{CLAY_DEFS.format(p=p + 'l', seed=5)}</defs>
  <g filter="url(#{p}l-clay)">
    <path d="M610 1250 L960 520 L1010 545 L665 1280 Z" fill="{PAL['wood']}"/>
    <path d="M960 520 q30 -70 90 -50 q40 30 -10 80 q-30 10 -40 -10" fill="#5a3320" stroke="#3b2416" stroke-width="6"/>
    <path d="M1000 470 q-40 -60 -10 -110" stroke="#e8d7b0" stroke-width="14" fill="none" stroke-linecap="round"/>
    <ellipse cx="520" cy="1480" rx="250" ry="330" transform="rotate(-26 520 1480)" fill="{PAL['wood']}"/>
    <ellipse cx="520" cy="1480" rx="212" ry="290" transform="rotate(-26 520 1480)" fill="#c9a46e"/>
  </g>
  <path id="{p}-glowpath" d="M440 1640 L985 540" stroke="#ff3b2f" stroke-width="40" opacity="0.6" filter="url(#{p}-glow)"/>
  <path d="M440 1640 L985 540" stroke="#ff6b52" stroke-width="7" stroke-linecap="round"/>
</svg>"""


def finger_svg(p):
    return f"""
<svg class="finger" viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg">
  <defs>{CLAY_DEFS.format(p=p + 'f', seed=9)}
    <linearGradient id="{p}-fing" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#d79a5c"/><stop offset="1" stop-color="#a86a35"/>
    </linearGradient>
  </defs>
  <g id="{p}-fingerg" filter="url(#{p}f-clay)">
    <path d="M1200 1180 L760 1010 Q690 985 668 1030 Q650 1080 720 1110 L1200 1330 Z" fill="url(#{p}-fing)"/>
    <path d="M690 1020 q-16 30 10 52 q34 10 50 -16 q-10 -40 -60 -36z" fill="#f0c99a" opacity="0.85"/>
    <path d="M850 1060 q14 30 -4 60" stroke="#8a5530" stroke-width="5" fill="none" opacity="0.6"/>
    <path d="M1200 1330 L880 1200 Q860 1290 1000 1380 L1200 1460 Z" fill="#9b5f2e"/>
  </g>
</svg>"""


def grain_overlay(p):
    return f"""<svg class="grain" viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg"><defs>{CLAY_DEFS.format(p=p + 'g', seed=21)}</defs><rect width="{W}" height="{H}" filter="url(#{p}g-grain)" opacity="0.35"/></svg>"""


BASE_CSS = """
  #root { position: absolute; inset: 0; overflow: hidden; background: #1c1312; }
  #root svg, #root img { position: absolute; left: 0; top: 0; }
  #root .layer { position: absolute; inset: 0; }
  #root .vign { position: absolute; inset: 0; background: radial-gradient(ellipse 75% 60% at 50% 42%, rgba(0,0,0,0) 45%, rgba(10,4,4,0.78) 100%); }
  #root .redglow { position: absolute; inset: 0; mix-blend-mode: screen; }
  #root .char { position: absolute; }
  #root .char img { position: absolute; left: 0; top: 0; width: 100%; height: auto; }
  #root .fade-bottom { -webkit-mask-image: linear-gradient(to bottom, #000 72%, rgba(0,0,0,0) 96%); mask-image: linear-gradient(to bottom, #000 72%, rgba(0,0,0,0) 96%); }
"""

# Shared timeline helpers, deterministic (seeded by frame index).
HELPERS = """
  const FPS = 12;
  const steps = (d) => `steps(${Math.max(1, Math.round(d * FPS))})`;
  function seeded(i) { const x = Math.sin(i * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); }
  // stop-motion "boil": the puppet is nudged a little every frame, as a real animator would.
  function boil(tl, sel, t0, t1, amp, salt) {
    let k = 0;
    for (let t = t0; t < t1; t += 1 / FPS, k++) {
      const s = k * 3 + salt;
      tl.set(sel, { x: (seeded(s) - 0.5) * amp, y: (seeded(s + 1) - 0.5) * amp, rotation: (seeded(s + 2) - 0.5) * amp * 0.12 }, t);
    }
  }
  // replacement mouths: show one layer per 12 fps frame from the voice envelope.
  function mouth(tl, layers, states, t0, map) {
    let prev = -1;
    states.forEach((st, i) => {
      const m = map ? map(st, i) : st;
      if (m !== prev) {
        layers.forEach((sel, j) => tl.set(sel, { opacity: j === m ? 1 : 0 }, t0 + i / FPS));
        prev = m;
      }
    });
    layers.forEach((sel, j) => tl.set(sel, { opacity: j === 0 ? 1 : 0 }, t0 + states.length / FPS));
  }
  // an expression change goes through a take: squash, new face, settle.
  function take(tl, wrap, show, hide, t) {
    tl.to(wrap, { scaleY: 0.96, scaleX: 1.03, duration: 2 / FPS, ease: steps(2 / FPS) }, t - 2 / FPS);
    hide.forEach((h) => tl.set(h, { opacity: 0 }, t));
    tl.set(show, { opacity: 1 }, t);
    tl.to(wrap, { scaleY: 1.02, scaleX: 0.99, duration: 2 / FPS, ease: steps(2 / FPS) }, t);
    tl.to(wrap, { scaleY: 1, scaleX: 1, duration: 2 / FPS, ease: steps(2 / FPS) }, t + 2 / FPS);
  }
"""


def scene_file(sid, dur, css, body, script):
    return f"""<template>
  <style>{BASE_CSS}{css}</style>
  <div id="root" data-composition-id="{sid}" data-width="{W}" data-height="{H}" data-layout-allow-overflow data-layout-allow-overlap>
{body}
  </div>
  <script>
  (() => {{
  {HELPERS}
  const tl = gsap.timeline({{ paused: true }});
{script}
  tl.set({{}}, {{}}, {dur:.3f});
  window.__timelines["{sid}"] = tl;
  }})();
  </script>
</template>
"""


def char_layers(p, name, imgs, left, top, width, extra_cls=""):
    """A puppet: a wrapper (for takes and boil) holding stacked replacement images."""
    tags = "\n".join(
        f'      <img id="{p}-{k}" src="assets/chars/{f}" style="opacity:{1 if i == 0 else 0}" alt="{name} {k}"/>'
        for i, (k, f) in enumerate(imgs))
    return f"""    <div class="char {extra_cls}" id="{p}-{name}" style="left:{left}px; top:{top}px; width:{width}px; height:{int(width * 1.45)}px;">
      <div class="layer" id="{p}-{name}-boil">
{tags}
      </div>
    </div>"""


# ---------------------------------------------------------------- scenes
def pluck_scene(p, dur, vo, is_end):
    """Shots 1 and 9: the same ECU of a finger on the lahuta string (the loop frame)."""
    title_css = """
  #root .title { position: absolute; left: 0; width: 100%; top: 330px; text-align: center; font-family: 'Nunito', sans-serif; font-weight: 800; color: #f3e6cf; letter-spacing: 0.06em; text-shadow: 0 4px 0 #4a2a17, 0 10px 30px rgba(0,0,0,0.6); }
  #root .title .big { display: block; font-size: 74px; }
  #root .title .small { display: block; font-size: 38px; margin-top: 10px; color: #ffb39c; letter-spacing: 0.12em; }
"""
    body = f"""    <div class="layer" id="{p}-cam">
{lahuta_svg(p, ecu=True)}
{finger_svg(p)}
    </div>
    <div class="vign"></div>
    <div class="title" id="{p}-title"><span class="big">ALBAN &amp; HIS ORA</span><span class="small">PART 1 · #ORAKNOWS</span></div>"""
    pluck = 1.25 if not is_end else 2.35
    script = f"""
  const f = "#{p}-fingerg";
  // the finger rests above the string, presses, then flicks across it
  tl.set(f, {{ x: 0, y: 0, rotation: 0, transformOrigin: "100% 60%" }}, 0);
  tl.to(f, {{ x: 18, y: 10, duration: 0.5, ease: steps(0.5) }}, {pluck - 0.5:.2f});
  tl.to(f, {{ x: -70, y: 42, rotation: -3, duration: 2 / FPS, ease: steps(2 / FPS) }}, {pluck:.2f});
  tl.to(f, {{ x: 0, y: 0, rotation: 0, duration: 1.0, ease: steps(1.0) }}, {pluck + 0.6:.2f});
  // the string vibrates and its glow flares, decaying
  for (let i = 0; i < 22; i++) {{
    const a = 34 * Math.pow(0.86, i) * (i % 2 ? -1 : 1);
    const d = `M300 1510 Q${{600 + a}} ${{880 - a * 0.4}} 980 120`;
    ["#{p}-string", "#{p}-stringcore", "#{p}-glowpath"].forEach((s) => tl.set(s, {{ attr: {{ d }} }}, {pluck} + 2 / FPS + i / FPS));
  }}
  ["#{p}-string", "#{p}-stringcore", "#{p}-glowpath"].forEach((s) => tl.set(s, {{ attr: {{ d: "M300 1510 Q600 880 980 120" }} }}, {pluck} + 24 / FPS + 2 / FPS));
  tl.fromTo("#{p}-glowpath", {{ opacity: 0.55 }}, {{ opacity: 1, duration: 2 / FPS, ease: steps(2 / FPS) }}, {pluck:.2f});
  tl.to("#{p}-glowpath", {{ opacity: 0.55, duration: 2.2, ease: steps(2.2) }}, {pluck + 0.3:.2f});
  boil(tl, "#{p}-cam", 0, {dur:.2f}, 3, {7 if is_end else 3});
"""
    if not is_end:
        script += f"""
  tl.fromTo("#{p}-title", {{ opacity: 1 }}, {{ opacity: 0, duration: 0.3, ease: "power2.in" }}, 2.6);
  tl.fromTo("#{p}-cam", {{ scale: 1 }}, {{ scale: 1.08, duration: {dur - 0.2:.2f}, ease: steps({dur - 0.2:.2f}), transformOrigin: "55% 50%" }}, 0.1);
"""
    else:
        # ends on the exact frame shot 1 opens on: scale 1, finger at rest, title on.
        script += f"""
  tl.set("#{p}-title", {{ opacity: 0 }}, 0);
  tl.fromTo("#{p}-cam", {{ scale: 1.06 }}, {{ scale: 1, duration: {dur - 0.6:.2f}, ease: steps({dur - 0.6:.2f}), transformOrigin: "55% 50%" }}, 0);
  tl.to("#{p}-title", {{ opacity: 1, duration: 0.25, ease: "power2.out" }}, {dur - 0.55:.2f});
  tl.set("#{p}-cam", {{ x: 0, y: 0, rotation: 0 }}, {dur - 0.5:.2f});
"""
    return scene_file(p, dur, title_css, body, script)


def alban_scene(p, dur, vo, line, plan, framing, extra_body="", extra_script="", with_lahuta=False, with_photo_glance=False):
    """Alban talking. plan: [(t_local, base, talk)] expression windows."""
    imgs = []
    for base, talk in {(b, tk) for _, b, tk in plan}:
        if base and not any(k == base for k, _ in imgs):
            imgs.append((base, f"alban_{base}.png"))
        if talk and not any(k == talk for k, _ in imgs):
            imgs.append((talk, f"alban_{talk}.png"))
    first = plan[0][1]
    imgs.sort(key=lambda kv: kv[0] != first)
    left, top, width = framing
    body = f"""    <div class="layer" id="{p}-cam">
{bedroom_svg(p)}
      <div class="layer" id="{p}-charwrap">
{char_layers(p, 'alban', imgs, left, top, width)}
      </div>
<div class="layer" style="transform: translate(-40px, 430px);">{lahuta_svg(p) if with_lahuta else ''}</div>
{blanket_svg(p)}
    </div>
    <div class="redglow" id="{p}-red" style="background: radial-gradient(ellipse 60% 45% at 45% 70%, rgba(255,60,40,0.45), rgba(0,0,0,0) 70%);"></div>
    <div class="vign"></div>
{extra_body}"""
    states = MOUTH[line]
    js_plan = json.dumps(plan)
    script = f"""
  const plan = {js_plan};
  const states = {json.dumps(states)};
  const vo = {vo};
  // expression windows; inside each, the base face plus its talking replacement follow the voice
  const all = [...new Set(plan.flatMap((p) => [p[1], p[2]]).filter(Boolean))].map((k) => "#{p}-" + k);
  plan.forEach(([t, base, talk], idx) => {{
    const t0 = idx === 0 ? 0 : vo + t;
    const t1 = idx + 1 < plan.length ? vo + plan[idx + 1][0] : {dur};
    if (idx > 0) take(tl, "#{p}-alban-boil", "#{p}-" + base, all.filter((s) => s !== "#{p}-" + base), t0);
    else all.forEach((s) => tl.set(s, {{ opacity: s === "#{p}-" + base ? 1 : 0 }}, 0));
    if (talk) {{
      const i0 = Math.max(0, Math.floor((t0 - vo) * FPS)), i1 = Math.min(states.length, Math.ceil((t1 - vo) * FPS));
      const seg = states.slice(i0, i1);
      mouth(tl, ["#{p}-" + base, "#{p}-" + talk], seg, vo + i0 / FPS, (st, i) => (st === 2 || (st === 1 && i % 2 === 0)) ? 1 : 0);
    }}
  }});
  boil(tl, "#{p}-alban", 0, {dur:.2f}, 4, {len(p) * 13});
  tl.fromTo("#{p}-red", {{ opacity: 0.6 }}, {{ opacity: 0.95, duration: 0.5, ease: steps(0.5), yoyo: true, repeat: {max(1, int(dur / 0.5) - 1)} }}, 0);
{extra_script}"""
    return scene_file(p, dur, "", body, script)


def ora_scene(p, dur, vo, line, framing, castle=False, extra_script="", red=0.5):
    left, top, width = framing
    imgs = [("closed", "ora_portrait.png"), ("mid", "ora_portrait_mid.png"), ("open", "ora_portrait_open.png")]
    body = f"""    <div class="layer" id="{p}-cam">
{bedroom_svg(p, castle=castle, dim=0.75)}
      <div class="layer" id="{p}-charwrap">
{char_layers(p, 'ora', imgs, left, top, width, 'fade-bottom')}
      </div>
    </div>
    <div class="redglow" id="{p}-red" style="background: radial-gradient(ellipse 55% 50% at 62% 62%, rgba(255,50,35,{red}), rgba(0,0,0,0) 70%);"></div>
    <div class="vign"></div>"""
    script = f"""
  const states = {json.dumps(MOUTH[line])};
  mouth(tl, ["#{p}-closed", "#{p}-mid", "#{p}-open"], states, {vo});
  boil(tl, "#{p}-ora", 0, {dur:.2f}, 3, {len(p) * 17 + 5});
  tl.fromTo("#{p}-red", {{ opacity: 0.7 }}, {{ opacity: 1, duration: 0.75, ease: steps(0.75), yoyo: true, repeat: {max(1, int(dur / 0.75) - 1)} }}, 0);
{extra_script}"""
    return scene_file(p, dur, "", body, script)


def ora_forms_scene(p, dur, vo):
    """Shot 3: over Alban's shoulder, the red thread spirals up and becomes Ora."""
    spiral = "M520 1500 C300 1350 760 1250 560 1120 C380 1000 740 930 560 820 C420 730 660 650 540 560 C470 500 560 430 540 380"
    body = f"""    <div class="layer" id="{p}-cam">
{bedroom_svg(p, dim=0.65)}
      <svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg">
        <defs>{CLAY_DEFS.format(p=p + 't', seed=4)}</defs>
        <path id="{p}-threadglow" d="{spiral}" stroke="#ff3b2f" stroke-width="46" fill="none" opacity="0.7" filter="url(#{p}t-glow)" stroke-dasharray="2600" stroke-dashoffset="2600"/>
        <path id="{p}-thread" d="{spiral}" stroke="#ff6a50" stroke-width="10" fill="none" stroke-linecap="round" stroke-dasharray="2600" stroke-dashoffset="2600"/>
      </svg>
      <div class="char fade-bottom" id="{p}-ora" style="left:330px; top:300px; width:420px; height:880px; opacity:0;">
        <img id="{p}-orafull" src="assets/chars/ora_full.png" alt="Ora appearing" style="width:100%;"/>
      </div>
      <div class="char" id="{p}-albanback" style="left:-40px; top:1040px; width:760px; height:2400px;">
        <div class="layer" id="{p}-albanback-boil"><img src="assets/chars/alban_back.png" alt="Alban from behind" style="width:100%;"/></div>
      </div>
    </div>
    <div class="redglow" id="{p}-flash" style="background: radial-gradient(ellipse 70% 55% at 52% 45%, rgba(255,70,45,0.9), rgba(0,0,0,0) 70%); opacity:0;"></div>
    <div class="vign"></div>"""
    script = f"""
  // the thread unspools upward from the lahuta below frame
  tl.to(["#{p}-thread", "#{p}-threadglow"], {{ attr: {{ "stroke-dashoffset": 0 }}, duration: 1.3, ease: steps(1.3) }}, 0);
  tl.to("#{p}-flash", {{ opacity: 1, duration: 3 / FPS, ease: steps(3 / FPS) }}, 1.15);
  tl.fromTo("#{p}-ora", {{ opacity: 0, y: 60, scale: 0.92 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.6, ease: steps(0.6) }}, 1.25);
  tl.to("#{p}-flash", {{ opacity: 0.25, duration: 0.8, ease: steps(0.8) }}, 1.45);
  tl.to(["#{p}-thread", "#{p}-threadglow"], {{ opacity: 0, duration: 0.5, ease: steps(0.5) }}, 1.6);
  // Alban jolts back at his own shout
  tl.fromTo("#{p}-albanback", {{ x: 0, y: 0, rotation: 0 }}, {{ x: -30, y: 30, rotation: -5, duration: 3 / FPS, ease: steps(3 / FPS) }}, {vo});
  boil(tl, "#{p}-albanback-boil", 0, {dur:.2f}, 6, 41);
  // camera tilts up with the thread, then shakes on the shout
  tl.fromTo("#{p}-cam", {{ y: -60 }}, {{ y: 0, duration: 1.4, ease: steps(1.4) }}, 0);
  for (let i = 0; i < 10; i++) tl.set("#{p}-cam", {{ x: (seeded(i + 90) - 0.5) * 22 }}, {vo} + 0.35 + i / FPS);
  tl.set("#{p}-cam", {{ x: 0 }}, {vo} + 0.35 + 10 / FPS);
"""
    return scene_file(p, dur, "", body, script)


# ---------------------------------------------------------------- captions
def caption_groups():
    groups = []
    for sid, start, end, vo in SCENES:
        line = LINE[sid]
        words = WORDS[line]
        g = []
        for i, w in enumerate(words):
            g.append(w)
            text = w["text"]
            nxt = words[i + 1] if i + 1 < len(words) else None
            brk = (text.endswith((".", "?", "!", "…", "...", ",", "—"))
                   or len(g) >= 4
                   or (nxt and nxt["start"] - w["end"] > 0.25))
            if brk or nxt is None:
                groups.append((line, start + vo, g))
                g = []
    return groups


def captions_file():
    groups = caption_groups()
    html, js = [], []
    for gi, (line, off, ws) in enumerate(groups):
        who = SPEAKER[line]
        spans = "".join(f'<span class="w" id="cw{gi}_{j}">{w["text"].replace("—", "–")}</span> '
                        for j, w in enumerate(ws))
        html.append(f'    <div class="cap {who}" id="cap{gi}">{spans.strip()}</div>')
        s = off + ws[0]["start"] - 0.08
        e = off + ws[-1]["end"] + 0.12
        if gi + 1 < len(groups):
            nl, no, nw = groups[gi + 1]
            e = min(e, no + nw[0]["start"] - 0.1)
        js.append(f'  show("#cap{gi}", {s:.3f}, {e:.3f}, [{",".join(f"{off + w["start"]:.3f}" for w in ws)}], "{gi}");')
    return f"""<template>
  <style>
  #root {{ position: absolute; inset: 0; pointer-events: none; }}
  #root .cap {{ position: absolute; left: 0; width: 100%; top: 1080px; height: 160px; display: flex; align-items: flex-end; justify-content: center; flex-wrap: wrap; text-align: center; padding: 0 140px; box-sizing: border-box;
     font-family: 'Nunito', sans-serif; font-weight: 800; font-size: 60px; line-height: 1.1; color: #fff3e0; opacity: 0; visibility: hidden;
     -webkit-text-stroke: 10px #2a1410; paint-order: stroke fill; text-shadow: 0 6px 0 #2a1410, 0 12px 24px rgba(0,0,0,0.5); overflow: visible; }}
  #root .cap .w {{ display: inline-block; margin: 0 0.14em; }}
  #root .cap.ora .w.on {{ color: #ff7a5c; }}
  #root .cap.alban .w.on {{ color: #ffd166; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="{W}" data-height="{H}">
{chr(10).join(html)}
  </div>
  <script>
  (() => {{
  const tl = gsap.timeline({{ paused: true }});
  function show(sel, s, e, starts, gi) {{
    tl.set(sel, {{ visibility: "visible" }}, s);
    tl.fromTo(sel, {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.12, ease: "power2.out" }}, s);
    starts.forEach((t, j) => {{
      tl.set(`#cw${{gi}}_${{j}}`, {{ className: "w on" }}, t);
      if (j > 0) tl.set(`#cw${{gi}}_${{j - 1}}`, {{ className: "w" }}, t);
    }});
    tl.to(sel, {{ opacity: 0, duration: 0.1, ease: "power2.in" }}, e - 0.1);
    tl.set(sel, {{ opacity: 0, visibility: "hidden" }}, e);
  }}
{chr(10).join(js)}
  tl.set({{}}, {{}}, {TOTAL});
  window.__timelines["captions"] = tl;
  }})();
  </script>
</template>
"""


# ---------------------------------------------------------------- assemble
def main():
    comp = ROOT / "compositions"
    comp.mkdir(exist_ok=True)
    slot = {sid: (s, e, vo) for sid, s, e, vo in SCENES}
    d = lambda sid: slot[sid][1] - slot[sid][0]
    v = lambda sid: slot[sid][2]

    # Alban MCU framing: face in the upper middle, bust hidden behind the blanket.
    MCU = (110, 300, 860)
    CU = (20, 170, 1040)
    files = {
        "p1": pluck_scene("p1", d("p1"), v("p1"), False),
        "s2": alban_scene("s2", d("s2"), v("s2"), "s2",
                          [(0, "worried", "worried_talk"), (6.3, "laugh", None), (7.5, "worried", "worried_talk")],
                          MCU, with_lahuta=True,
                          extra_script='  tl.fromTo("#s2-cam", { scale: 1 }, { scale: 1.12, duration: 9.6, ease: steps(9.6), transformOrigin: "50% 40%" }, 0);'),
        "s3": ora_forms_scene("s3", d("s3"), v("s3")),
        "s4": ora_scene("s4", d("s4"), v("s4"), "s4", (130, 290, 820),
                        extra_script='  tl.fromTo("#s4-charwrap", { rotation: 0 }, { rotation: 2.5, duration: 2, ease: steps(2), transformOrigin: "50% 60%" }, 2.6);'),
        "s5": alban_scene("s5", d("s5"), v("s5"), "s5",
                          [(0, "neutral", "neutral_talk"), (2.4, "worried", "worried_talk"), (4.1, "shock", None), (4.75, "worried", "worried_talk")],
                          CU,
                          extra_script='  tl.fromTo("#s5-cam", { scale: 1 }, { scale: 1.07, duration: 0.5, ease: steps(0.5), transformOrigin: "50% 38%" }, 4.25);\n  tl.fromTo("#s5-charwrap", { rotation: 0 }, { rotation: -3, duration: 0.5, ease: steps(0.5), transformOrigin: "50% 80%" }, 2.5);'),
        "s6": ora_scene("s6", d("s6"), v("s6"), "s6", (130, 290, 820),
                        extra_script='  tl.fromTo("#s6-charwrap", { y: 0 }, { y: -14, duration: 0.17, ease: steps(0.17), yoyo: true, repeat: 3 }, 1.45);\n  tl.fromTo("#s6-cam", { scale: 1 }, { scale: 1.1, duration: 8.5, ease: steps(8.5), transformOrigin: "50% 40%" }, 0.3);'),
        "s7": alban_scene("s7", d("s7"), v("s7"), "s7", [(0, "cry", "cry_talk")], CU,
                          extra_script='  tl.fromTo("#s7-charwrap", { x: 0 }, { x: 40, duration: 4, ease: steps(4) }, 0);'),
        "s8": ora_scene("s8", d("s8"), v("s8"), "s8", (300, 330, 700), castle=True, red=0.65,
                        extra_script='  tl.to("#s8-castle-lights", { opacity: 1, duration: 0.5, ease: steps(0.5) }, 4.3);\n  tl.fromTo("#s8-cam", { scale: 1 }, { scale: 1.12, duration: 8, ease: steps(8), transformOrigin: "40% 40%" }, 0.2);'),
        "p9": pluck_scene("p9", d("p9"), v("p9"), True),
    }
    for sid, html in files.items():
        (comp / f"{sid}.html").write_text(html)
    (comp / "captions.html").write_text(captions_file())

    hosts = "\n".join(
        f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" '
        f'data-start="{s:.2f}" data-duration="{e - s:.2f}" data-track-index="1" data-track-kind="graphics" '
        f'data-width="{W}" data-height="{H}"></div>'
        for sid, s, e, vo in SCENES)
    audio = "\n".join(
        f'      <audio id="vo-{LINE[sid]}" class="clip" src="assets/audio/{LINE[sid]}.mp3" data-start="{s + vo:.2f}" '
        f'data-duration="{DUR[LINE[sid]]:.2f}" data-track-index="3" data-volume="1"></audio>'
        for sid, s, e, vo in SCENES)
    index = f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ width: {W}px; height: {H}px; overflow: hidden; background: #1c1312; }}
      #main {{ position: relative; width: 100%; height: 100%; }}
    </style>
  </head>
  <body>
    <div id="main" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="{W}" data-height="{H}">
{hosts}
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{TOTAL}" data-track-index="2" data-track-kind="captions" data-width="{W}" data-height="{H}"></div>
{audio}
    </div>
    <script>
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
"""
    (ROOT / "index.html").write_text(index)
    print("built", len(files), "scenes,", len(caption_groups()), "caption groups")


if __name__ == "__main__":
    main()
