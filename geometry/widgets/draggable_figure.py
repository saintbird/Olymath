"""可拖拽顶点的动态图形组件。

由于原生 Streamlit 不支持画布内拖拽，这里使用
st.components.v1.html 注入一段自包含的 SVG + JS 页面：
- 鼠标/触摸拖动顶点，顶点被约束在固定的平行线上（保证"高不变"）；
- 面积用鞋带公式（shoelace formula）在拖动过程中实时计算并显示；
- 全部计算在前端完成，无需与 Python 往返通信，拖动流畅。

两种模式：
- same_base   同底等高（等积变形）：三个顶点均可拖动（C 在平行线上、A/B 在底边
  直线上，只允许水平移动，支持钝角三角形），面积实时由鞋带公式计算；
- same_height 同高不同底：拖动一个底边端点改变底长，面积比 = 底之比。
"""
import math

import streamlit.components.v1 as components

_BASE_Y = 310
_APEX_Y = 150
_HEIGHT = _BASE_Y - _APEX_Y  # 160

_COMMON_CSS = """
<style>
  body { margin: 0; font-family: "PingFang SC", "Microsoft YaHei", sans-serif; background: #fff; }
  #wrap { max-width: 780px; margin: 0 auto; }
  #info { font-size: 17px; font-weight: 600; color: #1f2937;
          padding: 10px 14px; background: #f3f6fb; border-radius: 8px; margin-bottom: 6px; }
  #info b { color: #1a56db; }
  #tip { font-size: 13px; color: #6b7280; margin: 4px 0 8px; }
  svg { display: block; margin: 0 auto; touch-action: none; user-select: none; }
  .grid-line { stroke: #e5e7eb; stroke-width: 1; }
  .para-line { stroke: #ef4444; stroke-width: 2.5; stroke-dasharray: 10 6; }
  .base-line { stroke: #111827; stroke-width: 3; }
  .tri { fill: rgba(59,130,246,0.22); stroke: #1d4ed8; stroke-width: 2.5; }
  .tri2 { fill: rgba(16,185,129,0.22); stroke: #047857; stroke-width: 2.5; }
  .h-line { stroke: #6366f1; stroke-width: 2; stroke-dasharray: 6 5; }
  .label { font-size: 20px; font-weight: 700; fill: #111827; }
  .v-label { font-size: 14px; fill: #6b7280; }
  .handle { fill: #fbbf24; stroke: #b45309; stroke-width: 2.5; cursor: grab; }
  .handle:active { cursor: grabbing; fill: #f59e0b; }
  .handle-base { fill: #93c5fd; stroke: #1d4ed8; }
  .handle-base:active { fill: #60a5fa; }
  .fixed-dot { fill: #1d4ed8; cursor: default; }
</style>
"""

_SVG_OPEN = (
    '<svg id="fig" viewBox="0 0 760 430" width="100%">'
    + "".join(
        f'<line class="grid-line" x1="{x}" y1="40" x2="{x}" y2="410"/>'
        for x in range(60, 761, 50)
    )
    + "".join(
        f'<line class="grid-line" x1="20" y1="{y}" x2="740" y2="{y}"/>'
        for y in range(50, 411, 50)
    )
)

_JS_HELPERS = """
function toLocal(e) {
  const pt = svg.createSVGPoint();
  pt.x = e.clientX; pt.y = e.clientY;
  return pt.matrixTransform(svg.getScreenCTM().inverse());
}
function shoelace(pts) {
  let s = 0;
  for (let i = 0; i < pts.length; i++) {
    const p = pts[i], q = pts[(i + 1) % pts.length];
    s += p.x * q.y - q.x * p.y;
  }
  return Math.abs(s) / 2;
}
function round2(v) { return Math.round(v * 100) / 100; }
"""

# svg 引用必须先于任何使用（避免 const 暂时性死区导致脚本中断）
_SVG_CONST = "const svg = document.getElementById('fig');"

# ---------------------------------------------------------------- 模式 1：同底等高（三顶点均可拖动）
_SAME_BASE_HTML = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">{_COMMON_CSS}</head>
<body>
<div id="wrap">
  <div id="tip">🎯 三个顶点都可以拖动：<b>C</b>（橙色，在上方平行线上）↔ 面积<b>不变</b>；<b>A / B</b>（蓝色，在底边直线上）↔ 高不变、面积随底变化。</div>
  <div id="info"></div>
  {_SVG_OPEN}
    <line class="para-line" x1="20" y1="{_APEX_Y}" x2="740" y2="{_APEX_Y}"/>
    <text class="v-label" x="28" y="{_APEX_Y - 38}">平行于底边的直线（C 在此线上移动，高恒定）</text>
    <line class="grid-line" x1="20" y1="{_BASE_Y}" x2="740" y2="{_BASE_Y}" style="stroke:#9ca3af;stroke-width:2;"/>
    <text class="v-label" x="28" y="{_BASE_Y + 66}">底边所在直线（A、B 在此线上移动）</text>
    <line class="h-line" id="hl" x1="330" y1="{_APEX_Y}" x2="330" y2="{_BASE_Y}"/>
    <rect id="ra" width="10" height="10" fill="none" stroke="#6366f1" stroke-width="1.5"/>
    <polygon class="tri" id="tri" points="100,{_BASE_Y} 560,{_BASE_Y} 330,{_APEX_Y}"/>
    <circle class="handle handle-base" id="dotA" cx="100" cy="{_BASE_Y}" r="9"/>
    <circle class="handle handle-base" id="dotB" cx="560" cy="{_BASE_Y}" r="9"/>
    <circle class="handle" id="dotC" cx="330" cy="{_APEX_Y}" r="11"/>
    <text class="label" id="tA" x="88" y="{_BASE_Y + 40}">A</text>
    <text class="label" id="tB" x="552" y="{_BASE_Y + 40}">B</text>
    <text class="label" id="tC" x="318" y="{_APEX_Y - 16}">C</text>
    <text class="v-label" id="tH" x="340" y="{(_APEX_Y + _BASE_Y) / 2 + 5}">高 h = {_HEIGHT}</text>
  </svg>
</div>
<script>
{_SVG_CONST}
const BY = {_BASE_Y}, AY = {_APEX_Y};
let A = {{x: 100, y: BY}}, B = {{x: 560, y: BY}}, C = {{x: 330, y: AY}};
const tri = document.getElementById('tri');
const dotA = document.getElementById('dotA');
const dotB = document.getElementById('dotB');
const dotC = document.getElementById('dotC');
const hl = document.getElementById('hl');
const ra = document.getElementById('ra');
const tA = document.getElementById('tA');
const tB = document.getElementById('tB');
const tC = document.getElementById('tC');
const tH = document.getElementById('tH');
const info = document.getElementById('info');
const clampX = v => Math.min(700, Math.max(40, v));

function update() {{
  tri.setAttribute('points', `${{A.x}},${{A.y}} ${{B.x}},${{B.y}} ${{C.x}},${{C.y}}`);
  dotA.setAttribute('cx', A.x); dotB.setAttribute('cx', B.x); dotC.setAttribute('cx', C.x);
  hl.setAttribute('x1', C.x); hl.setAttribute('x2', C.x);
  ra.setAttribute('x', C.x - 1); ra.setAttribute('y', BY - 11);
  tA.setAttribute('x', A.x - 7); tB.setAttribute('x', B.x - 7); tC.setAttribute('x', C.x - 7);
  tH.setAttribute('x', C.x + 10);
  const base = Math.abs(B.x - A.x);
  const area = shoelace([A, B, C]);
  info.innerHTML = `底 b = <b>${{round2(base)}}</b> ｜ 高 h = <b>${{AY === BY ? 0 : BY - AY}}</b>（恒定） ｜ ` +
    `面积 S = ½ × b × h = <b>${{round2(area)}}</b>`;
}}

// 三个顶点统一拖动：A、B 约束在底边直线上（y=BY），C 约束在平行线上（y=AY）
let active = null;
const handlers = [
  [dotA, A], [dotB, B], [dotC, C],
];
handlers.forEach(([el, pt]) => {{
  el.addEventListener('pointerdown', e => {{
    active = pt;
    try {{ svg.setPointerCapture(e.pointerId); }} catch (err) {{}}
    e.preventDefault();
  }});
}});
svg.addEventListener('pointermove', e => {{
  if (!active) return;
  const p = toLocal(e);
  active.x = clampX(p.x);   // y 被约束线固定，只允许水平移动
  update();
}});
svg.addEventListener('pointerup', () => {{ active = null; }});
update();
{_JS_HELPERS}
</script>
</body></html>"""

# ---------------------------------------------------------------- 模式 2：同高不同底（六个点均可拖动）
# 两个三角形的底边端点沿底边直线水平移动，顶点沿公共平行线水平移动，
# 因此两三角形始终同高：面积比 = 底之比，与各点的水平位置无关。
_SAME_HEIGHT_HTML = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">{_COMMON_CSS}</head>
<body>
<div id="wrap">
  <div id="tip">🎯 两个三角形<b>高相同</b>（顶点都在同一平行线上）。六个点都可拖动：<b>蓝色端点</b>沿底边直线、<b>橙色顶点</b>沿平行线移动。无论怎么拖，面积比始终等于底之比。</div>
  <div id="info"></div>
  {_SVG_OPEN}
    <line class="para-line" x1="20" y1="{_APEX_Y}" x2="740" y2="{_APEX_Y}"/>
    <text class="v-label" x="28" y="{_APEX_Y - 38}">两个顶点都在同一平行线上 → 高相同（橙色顶点沿此线移动）</text>
    <line x1="20" y1="{_BASE_Y}" x2="740" y2="{_BASE_Y}" style="stroke:#9ca3af;stroke-width:2;"/>
    <text class="v-label" x="28" y="{_BASE_Y + 66}">底边所在直线（蓝色端点沿此线移动）</text>
    <polygon class="tri" id="tri1" points="60,{_BASE_Y} 280,{_BASE_Y} 170,{_APEX_Y}"/>
    <line class="h-line" x1="170" y1="{_APEX_Y}" x2="170" y2="{_BASE_Y}"/>
    <polygon class="tri2" id="tri2" points="400,{_BASE_Y} 600,{_BASE_Y} 520,{_APEX_Y}"/>
    <line class="h-line" x1="520" y1="{_APEX_Y}" x2="520" y2="{_BASE_Y}"/>
    <circle class="handle handle-base" id="dA1" cx="60" cy="{_BASE_Y}" r="9"/>
    <circle class="handle handle-base" id="dB1" cx="280" cy="{_BASE_Y}" r="9"/>
    <circle class="handle" id="dC1" cx="170" cy="{_APEX_Y}" r="10"/>
    <circle class="handle handle-base" id="dA2" cx="400" cy="{_BASE_Y}" r="9"/>
    <circle class="handle handle-base" id="dB2" cx="600" cy="{_BASE_Y}" r="9"/>
    <circle class="handle" id="dC2" cx="520" cy="{_APEX_Y}" r="10"/>
    <text class="label" id="tA1" x="52" y="{_BASE_Y + 40}">A₁</text>
    <text class="label" id="tB1" x="272" y="{_BASE_Y + 40}">B₁</text>
    <text class="label" id="tC1" x="160" y="{_APEX_Y - 16}">C₁</text>
    <text class="label" id="tA2" x="392" y="{_BASE_Y + 40}">A₂</text>
    <text class="label" id="tB2" x="592" y="{_BASE_Y + 40}">B₂</text>
    <text class="label" id="tC2" x="512" y="{_APEX_Y - 16}">C₂</text>
  </svg>
</div>
<script>
{_SVG_CONST}
const BY = {_BASE_Y}, AY = {_APEX_Y};
let A1 = {{x: 60, y: BY}}, B1 = {{x: 280, y: BY}}, C1 = {{x: 170, y: AY}};
let A2 = {{x: 400, y: BY}}, B2 = {{x: 600, y: BY}}, C2 = {{x: 520, y: AY}};
const tri1 = document.getElementById('tri1');
const tri2 = document.getElementById('tri2');
const info = document.getElementById('info');
const clampX = v => Math.min(700, Math.max(40, v));
const $ = id => document.getElementById(id);

function update() {{
  tri1.setAttribute('points', `${{A1.x}},${{A1.y}} ${{B1.x}},${{B1.y}} ${{C1.x}},${{C1.y}}`);
  tri2.setAttribute('points', `${{A2.x}},${{A2.y}} ${{B2.x}},${{B2.y}} ${{C2.x}},${{C2.y}}`);
  [['dA1', A1, 'tA1'], ['dB1', B1, 'tB1'], ['dA2', A2, 'tA2'], ['dB2', B2, 'tB2']].forEach(([did, p, tid]) => {{
    $(did).setAttribute('cx', p.x);
    $(tid).setAttribute('x', p.x - 8);
  }});
  [['dC1', C1, 'tC1'], ['dC2', C2, 'tC2']].forEach(([did, p, tid]) => {{
    $(did).setAttribute('cx', p.x);
    $(tid).setAttribute('x', p.x - 8);
  }});
  const b1 = Math.abs(B1.x - A1.x), b2 = Math.abs(B2.x - A2.x);
  const s1 = shoelace([A1, B1, C1]);
  const s2 = shoelace([A2, B2, C2]);
  const ratio = b1 > 1e-9 ? round2(s2 / s1) : '—';
  info.innerHTML = `S₁ = ½ × ${{round2(b1)}} × ${{BY - AY}} = <b>${{round2(s1)}}</b> ｜ ` +
    `S₂ = ½ × ${{round2(b2)}} × ${{BY - AY}} = <b>${{round2(s2)}}</b> ｜ ` +
    `面积比 S₂ : S₁ = b₂ : b₁ = <b>${{ratio}}</b>`;
}}

// 六个点统一拖动：底边端点约束在底边直线（y=BY），顶点约束在平行线（y=AY）
let active = null;
[[ $('dA1'), A1], [$('dB1'), B1], [$('dC1'), C1], [$('dA2'), A2], [$('dB2'), B2], [$('dC2'), C2]]
  .forEach(([el, pt]) => {{
    el.addEventListener('pointerdown', e => {{
      active = pt;
      try {{ svg.setPointerCapture(e.pointerId); }} catch (err) {{}}
      e.preventDefault();
    }});
  }});
svg.addEventListener('pointermove', e => {{
  if (!active) return;
  const p = toLocal(e);
  active.x = clampX(p.x);   // y 由所在直线固定，只允许水平移动
  update();
}});
svg.addEventListener('pointerup', () => {{ active = null; }});
update();
{_JS_HELPERS}
</script>
</body></html>"""

# ------------------------------------ 模式 1b：以 AC 为底的等积变形（视角转换）
# 三角形顶点初始位置与 same_base 相同（A、B 在下方水平线上，C 在上方）。
# 以斜向线段 AC 为底：过 B 作 AC 的平行线（斜向虚线），
# B 沿该斜线移动 → 到 AC 的距离（高）不变、面积不变；
# A、C 沿 AC 所在直线移动 → 高不变，面积随底 AC 按比例变化。
_SAME_BASE_AC_HTML = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">{_COMMON_CSS}</head>
<body>
<div id="wrap">
  <div id="tip">🎯 换个视角：以 <b>AC</b>（斜向线段）为底。拖动 <b>B</b>（橙色，沿过 B 且平行于 AC 的斜虚线）→ 高与面积<b>都不变</b>；拖动 <b>A / C</b>（蓝色，沿 AC 所在直线）→ 高不变，面积随底 AC 按比例变化。</div>
  <div id="info"></div>
  {_SVG_OPEN}
    <line id="paraSlant" class="para-line" x1="0" y1="0" x2="10" y2="10"/>
    <line id="baseSlant" class="base-line" x1="0" y1="0" x2="10" y2="10"/>
    <line class="h-line" id="hl" x1="0" y1="0" x2="10" y2="10"/>
    <rect id="ra" width="10" height="10" fill="none" stroke="#6366f1" stroke-width="1.5"/>
    <polygon class="tri" id="tri" points="100,{_BASE_Y} 560,{_BASE_Y} 330,{_APEX_Y}"/>
    <circle class="handle handle-base" id="dotA" cx="100" cy="{_BASE_Y}" r="9"/>
    <circle class="handle handle-base" id="dotC" cx="330" cy="{_APEX_Y}" r="9"/>
    <circle class="handle" id="dotB" cx="560" cy="{_BASE_Y}" r="11"/>
    <text class="label" id="tA" x="92" y="{_BASE_Y + 26}">A</text>
    <text class="label" id="tC" x="322" y="{_APEX_Y + 26}">C</text>
    <text class="label" id="tB" x="552" y="{_BASE_Y - 16}">B</text>
    <text class="v-label" id="tH"></text>
  </svg>
</div>
<script>
{_SVG_CONST}
// 初始顶点与第一张图一致；AC 方向 = (C0 - A0)
const A0 = {{x: 100, y: {_BASE_Y}}}, B0 = {{x: 560, y: {_BASE_Y}}}, C0 = {{x: 330, y: {_APEX_Y}}};
const dx0 = C0.x - A0.x, dy0 = C0.y - A0.y, len0 = Math.hypot(dx0, dy0);
const ux = dx0 / len0, uy = dy0 / len0;              // AC 方向单位向量
const ang = Math.atan2(uy, ux) * 180 / Math.PI;      // 直角标记旋转角
let A = {{...A0}}, B = {{...B0}}, C = {{...C0}};

const tri = document.getElementById('tri');
const dotA = document.getElementById('dotA');
const dotC = document.getElementById('dotC');
const dotB = document.getElementById('dotB');
const hl = document.getElementById('hl');
const ra = document.getElementById('ra');
const tA = document.getElementById('tA');
const tC = document.getElementById('tC');
const tB = document.getElementById('tB');
const tH = document.getElementById('tH');
const paraSlant = document.getElementById('paraSlant');
const baseSlant = document.getElementById('baseSlant');
const info = document.getElementById('info');

// 把点投影约束到"过 anchor、方向 u"的直线上，并钳制在画布范围内
function constrain(p, anchor) {{
  let t = (p.x - anchor.x) * ux + (p.y - anchor.y) * uy;
  const tLoX = ux > 0 ? (40 - anchor.x) / ux : (720 - anchor.x) / ux;
  const tHiX = ux > 0 ? (720 - anchor.x) / ux : (40 - anchor.x) / ux;
  const tLoY = uy > 0 ? (70 - anchor.y) / uy : (395 - anchor.y) / uy;
  const tHiY = uy > 0 ? (395 - anchor.y) / uy : (70 - anchor.y) / uy;
  t = Math.min(Math.max(t, Math.max(tLoX, tLoY)), Math.min(tHiX, tHiY));
  return {{x: anchor.x + t * ux, y: anchor.y + t * uy}};
}}

function update() {{
  tri.setAttribute('points', `${{A.x}},${{A.y}} ${{C.x}},${{C.y}} ${{B.x}},${{B.y}}`);
  dotA.setAttribute('cx', A.x); dotA.setAttribute('cy', A.y);
  dotC.setAttribute('cx', C.x); dotC.setAttribute('cy', C.y);
  dotB.setAttribute('cx', B.x); dotB.setAttribute('cy', B.y);
  tA.setAttribute('x', A.x - 7); tA.setAttribute('y', A.y + 26);
  tC.setAttribute('x', C.x - 7); tC.setAttribute('y', C.y + 26);
  tB.setAttribute('x', B.x - 7); tB.setAttribute('y', B.y - 16);

  // B 到 AC 的垂足与高线
  const ft = (B.x - A0.x) * ux + (B.y - A0.y) * uy;
  const F = {{x: A0.x + ft * ux, y: A0.y + ft * uy}};
  hl.setAttribute('x1', B.x); hl.setAttribute('y1', B.y);
  hl.setAttribute('x2', F.x); hl.setAttribute('y2', F.y);
  ra.setAttribute('x', F.x - 1); ra.setAttribute('y', F.y - 11);
  ra.setAttribute('transform', `rotate(${{ang}} ${{F.x}} ${{F.y}})`);
  tH.setAttribute('x', (B.x + F.x) / 2 + 10);
  tH.setAttribute('y', (B.y + F.y) / 2 + 14);
  tH.textContent = `高 h = ${{round2(Math.hypot(B.x - F.x, B.y - F.y))}}`;

  // 斜向基准线与平行线（画布自动裁剪）
  baseSlant.setAttribute('x1', A0.x - 2000 * ux); baseSlant.setAttribute('y1', A0.y - 2000 * uy);
  baseSlant.setAttribute('x2', A0.x + 2000 * ux); baseSlant.setAttribute('y2', A0.y + 2000 * uy);
  paraSlant.setAttribute('x1', B0.x - 2000 * ux); paraSlant.setAttribute('y1', B0.y - 2000 * uy);
  paraSlant.setAttribute('x2', B0.x + 2000 * ux); paraSlant.setAttribute('y2', B0.y + 2000 * uy);

  const base = Math.hypot(C.x - A.x, C.y - A.y);
  const h = Math.hypot(B.x - F.x, B.y - F.y);
  const area = shoelace([A, C, B]);
  info.innerHTML = `底 AC = <b>${{round2(base)}}</b> ｜ 高 h = <b>${{round2(h)}}</b> ｜ ` +
    `面积 S = ½ × AC × h = <b>${{round2(area)}}</b>`;
}}

// A、C 沿 AC 所在直线（锚点 A0）移动；B 沿过 B0 的平行斜线移动
let active = null, anchor = null;
const handlers = [
  [dotA, A, A0], [dotC, C, A0], [dotB, B, B0],
];
handlers.forEach(([el, pt, anc]) => {{
  el.addEventListener('pointerdown', e => {{
    active = pt; anchor = anc;
    try {{ svg.setPointerCapture(e.pointerId); }} catch (err) {{}}
    e.preventDefault();
  }});
}});
svg.addEventListener('pointermove', e => {{
  if (!active) return;
  const p = constrain(toLocal(e), anchor);
  active.x = p.x; active.y = p.y;
  update();
}});
svg.addEventListener('pointerup', () => {{ active = null; }});
update();
{_JS_HELPERS}
</script>
</body></html>"""

# ------------------------------------ 模式 1c：以 BC 为底的等积变形（视角转换）
# 顶点初始位置与 same_base 相同。以斜向线段 BC 为底：过 A 作 BC 的平行线（斜向虚线），
# A 沿该斜线移动 → 到 BC 的距离（高）不变、面积不变；
# B、C 沿 BC 所在直线移动 → 高不变，面积随底 BC 按比例变化。
_SAME_BASE_BC_HTML = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">{_COMMON_CSS}</head>
<body>
<div id="wrap">
  <div id="tip">🎯 换个视角：以 <b>BC</b>（斜向线段）为底。拖动 <b>A</b>（橙色，沿过 A 且平行于 BC 的斜虚线）→ 高与面积<b>都不变</b>；拖动 <b>B / C</b>（蓝色，沿 BC 所在直线）→ 高不变，面积随底 BC 按比例变化。</div>
  <div id="info"></div>
  {_SVG_OPEN}
    <line id="paraSlant" class="para-line" x1="0" y1="0" x2="10" y2="10"/>
    <line id="baseSlant" class="base-line" x1="0" y1="0" x2="10" y2="10"/>
    <line class="h-line" id="hl" x1="0" y1="0" x2="10" y2="10"/>
    <rect id="ra" width="10" height="10" fill="none" stroke="#6366f1" stroke-width="1.5"/>
    <polygon class="tri" id="tri" points="100,{_BASE_Y} 560,{_BASE_Y} 330,{_APEX_Y}"/>
    <circle class="handle handle-base" id="dotB" cx="560" cy="{_BASE_Y}" r="9"/>
    <circle class="handle handle-base" id="dotC" cx="330" cy="{_APEX_Y}" r="9"/>
    <circle class="handle" id="dotA" cx="100" cy="{_BASE_Y}" r="11"/>
    <text class="label" id="tA" x="92" y="{_BASE_Y - 16}">A</text>
    <text class="label" id="tB" x="552" y="{_BASE_Y + 26}">B</text>
    <text class="label" id="tC" x="322" y="{_APEX_Y + 26}">C</text>
    <text class="v-label" id="tH"></text>
  </svg>
</div>
<script>
{_SVG_CONST}
// 初始顶点与第一张图一致；BC 方向 = (C0 - B0)
const B0 = {{x: 560, y: {_BASE_Y}}}, C0 = {{x: 330, y: {_APEX_Y}}}, A0 = {{x: 100, y: {_BASE_Y}}};
const dx0 = C0.x - B0.x, dy0 = C0.y - B0.y, len0 = Math.hypot(dx0, dy0);
const ux = dx0 / len0, uy = dy0 / len0;              // BC 方向单位向量
const ang = Math.atan2(uy, ux) * 180 / Math.PI;      // 直角标记旋转角
let A = {{...A0}}, B = {{...B0}}, C = {{...C0}};

const tri = document.getElementById('tri');
const dotA = document.getElementById('dotA');
const dotB = document.getElementById('dotB');
const dotC = document.getElementById('dotC');
const hl = document.getElementById('hl');
const ra = document.getElementById('ra');
const tA = document.getElementById('tA');
const tB = document.getElementById('tB');
const tC = document.getElementById('tC');
const tH = document.getElementById('tH');
const paraSlant = document.getElementById('paraSlant');
const baseSlant = document.getElementById('baseSlant');
const info = document.getElementById('info');

// 把点投影约束到"过 anchor、方向 u"的直线上，并钳制在画布范围内
function constrain(p, anchor) {{
  let t = (p.x - anchor.x) * ux + (p.y - anchor.y) * uy;
  const tLoX = ux > 0 ? (40 - anchor.x) / ux : (720 - anchor.x) / ux;
  const tHiX = ux > 0 ? (720 - anchor.x) / ux : (40 - anchor.x) / ux;
  const tLoY = uy > 0 ? (70 - anchor.y) / uy : (395 - anchor.y) / uy;
  const tHiY = uy > 0 ? (395 - anchor.y) / uy : (70 - anchor.y) / uy;
  t = Math.min(Math.max(t, Math.max(tLoX, tLoY)), Math.min(tHiX, tHiY));
  return {{x: anchor.x + t * ux, y: anchor.y + t * uy}};
}}

function update() {{
  tri.setAttribute('points', `${{A.x}},${{A.y}} ${{B.x}},${{B.y}} ${{C.x}},${{C.y}}`);
  dotA.setAttribute('cx', A.x); dotA.setAttribute('cy', A.y);
  dotB.setAttribute('cx', B.x); dotB.setAttribute('cy', B.y);
  dotC.setAttribute('cx', C.x); dotC.setAttribute('cy', C.y);
  tA.setAttribute('x', A.x - 7); tA.setAttribute('y', A.y - 16);
  tB.setAttribute('x', B.x - 7); tB.setAttribute('y', B.y + 26);
  tC.setAttribute('x', C.x - 7); tC.setAttribute('y', C.y + 26);

  // A 到 BC 的垂足与高线
  const ft = (A.x - B0.x) * ux + (A.y - B0.y) * uy;
  const F = {{x: B0.x + ft * ux, y: B0.y + ft * uy}};
  hl.setAttribute('x1', A.x); hl.setAttribute('y1', A.y);
  hl.setAttribute('x2', F.x); hl.setAttribute('y2', F.y);
  ra.setAttribute('x', F.x - 1); ra.setAttribute('y', F.y - 11);
  ra.setAttribute('transform', `rotate(${{ang}} ${{F.x}} ${{F.y}})`);
  tH.setAttribute('x', (A.x + F.x) / 2 + 10);
  tH.setAttribute('y', (A.y + F.y) / 2 + 14);
  tH.textContent = `高 h = ${{round2(Math.hypot(A.x - F.x, A.y - F.y))}}`;

  // 斜向基准线与平行线（画布自动裁剪）
  baseSlant.setAttribute('x1', B0.x - 2000 * ux); baseSlant.setAttribute('y1', B0.y - 2000 * uy);
  baseSlant.setAttribute('x2', B0.x + 2000 * ux); baseSlant.setAttribute('y2', B0.y + 2000 * uy);
  paraSlant.setAttribute('x1', A0.x - 2000 * ux); paraSlant.setAttribute('y1', A0.y - 2000 * uy);
  paraSlant.setAttribute('x2', A0.x + 2000 * ux); paraSlant.setAttribute('y2', A0.y + 2000 * uy);

  const base = Math.hypot(C.x - B.x, C.y - B.y);
  const h = Math.hypot(A.x - F.x, A.y - F.y);
  const area = shoelace([A, B, C]);
  info.innerHTML = `底 BC = <b>${{round2(base)}}</b> ｜ 高 h = <b>${{round2(h)}}</b> ｜ ` +
    `面积 S = ½ × BC × h = <b>${{round2(area)}}</b>`;
}}

// B、C 沿 BC 所在直线（锚点 B0）移动；A 沿过 A0 的平行斜线移动
let active = null, anchor = null;
const handlers = [
  [dotB, B, B0], [dotC, C, B0], [dotA, A, A0],
];
handlers.forEach(([el, pt, anc]) => {{
  el.addEventListener('pointerdown', e => {{
    active = pt; anchor = anc;
    try {{ svg.setPointerCapture(e.pointerId); }} catch (err) {{}}
    e.preventDefault();
  }});
}});
svg.addEventListener('pointermove', e => {{
  if (!active) return;
  const p = constrain(toLocal(e), anchor);
  active.x = p.x; active.y = p.y;
  update();
}});
svg.addEventListener('pointerup', () => {{ active = null; }});
update();
{_JS_HELPERS}
</script>
</body></html>"""

# ------------------------------------ 拉面模型（等高模型练习图，仅 A 可拖动）
# 背景：边长 10 与 7 的两个并排正方形（比例尺 20px/单位，原点在大正方形左下角）。
# 三角形 ABC 中底边 BC 固定，顶点 A 沿轨道 AD（平行于 BC）移动 → 面积不变。
# 每张图只有 A 可拖动，B、C、D 均固定。
_SCALE = 20          # px / 单位
_ORIGIN = (60, 380)  # 大正方形左下角
_BIG, _SMALL = 10, 7  # 两个正方形的边长


def _u2p(x: float, y: float) -> tuple:
    """单位坐标 → 像素坐标。"""
    ox, oy = _ORIGIN
    return (ox + x * _SCALE, oy - y * _SCALE)


def _build_pull_figure(idx: int, A_u: tuple, D_u: tuple, B_u: tuple, C_u: tuple) -> str:
    """生成一张拉面模型交互图。

    A_u: 可拖动顶点 A 的初始位置（单位坐标，位于轨道上）
    D_u: 轨道另一端点 D（固定标记）
    B_u/C_u: 固定的底边端点 B、C（轨道平行于 BC）
    """
    ax, ay = _u2p(*A_u)
    dx, dy = _u2p(*D_u)
    bx, by = _u2p(*B_u)
    cx, cy = _u2p(*C_u)
    # 轨道方向（A→D，归一化）与底边方向（B→C，归一化）
    rl = math.hypot(dx - ax, dy - ay)
    ux, uy = (dx - ax) / rl, (dy - ay) / rl
    bl = math.hypot(cx - bx, cy - by)
    vx, vy = (cx - bx) / bl, (cy - by) / bl
    base_units = bl / _SCALE
    ox, oy = _ORIGIN

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8">{_COMMON_CSS}</head>
<body>
<div id="wrap">
  <div id="tip">🎯 拉面模型 图{idx}：只有 <b>A</b> 可以拖动——沿红色虚线轨道 AD 移动。口诀：<b>底固定、线平行、顶点移动、面积不变</b>！</div>
  <div id="info"></div>
  {_SVG_OPEN}
    <rect x="{ox}" y="{oy - _BIG * _SCALE}" width="{_BIG * _SCALE}" height="{_BIG * _SCALE}" fill="none" stroke="#9ca3af" stroke-width="2"/>
    <rect x="{ox + _BIG * _SCALE}" y="{oy - _SMALL * _SCALE}" width="{_SMALL * _SCALE}" height="{_SMALL * _SCALE}" fill="none" stroke="#9ca3af" stroke-width="2"/>
    <line class="para-line" x1="{ax - 2000 * ux:.1f}" y1="{ay - 2000 * uy:.1f}" x2="{ax + 2000 * ux:.1f}" y2="{ay + 2000 * uy:.1f}"/>
    <line class="h-line" id="hl" x1="{ax}" y1="{ay}" x2="{bx}" y2="{by}"/>
    <polygon class="tri" id="tri" points="{ax},{ay} {bx},{by} {cx},{cy}"/>
    <circle class="fixed-dot" cx="{bx}" cy="{by}" r="5"/>
    <circle class="fixed-dot" cx="{cx}" cy="{cy}" r="5"/>
    <circle class="fixed-dot" cx="{dx}" cy="{dy}" r="5"/>
    <circle class="handle" id="dotA" cx="{ax}" cy="{ay}" r="10"/>
    <text class="label" id="tA" x="{ax - 8}" y="{ay - 14}">A</text>
    <text class="label" x="{bx - 20}" y="{by - 10}">B</text>
    <text class="label" x="{cx + 10}" y="{cy + 6}">C</text>
    <text class="label" x="{dx - 8}" y="{dy + 26}">D</text>
  </svg>
</div>
<script>
{_SVG_CONST}
const A0 = {{x: {ax}, y: {ay}}}, B0 = {{x: {bx}, y: {by}}}, C0 = {{x: {cx}, y: {cy}}};
const u = {{x: {ux:.6f}, y: {uy:.6f}}};   // 轨道方向（已归一化）
const v = {{x: {vx:.6f}, y: {vy:.6f}}};   // 底边 BC 方向（已归一化）
const BASE = {base_units:.4f};                 // 底 BC（单位长度，固定）
let A = {{...A0}};

const tri = document.getElementById('tri');
const dotA = document.getElementById('dotA');
const hl = document.getElementById('hl');
const tA = document.getElementById('tA');
const info = document.getElementById('info');
const clampX = v => Math.min(700, Math.max(40, v));

// 把点投影约束到轨道（过 A0、方向 u）上，并钳制在画布范围内
function constrain(p) {{
  let t = (p.x - A0.x) * u.x + (p.y - A0.y) * u.y;
  let tLo = -Infinity, tHi = Infinity;
  if (u.x > 1e-12) {{ tLo = Math.max(tLo, (40 - A0.x) / u.x); tHi = Math.min(tHi, (720 - A0.x) / u.x); }}
  else if (u.x < -1e-12) {{ tLo = Math.max(tLo, (720 - A0.x) / u.x); tHi = Math.min(tHi, (40 - A0.x) / u.x); }}
  if (u.y > 1e-12) {{ tLo = Math.max(tLo, (70 - A0.y) / u.y); tHi = Math.min(tHi, (395 - A0.y) / u.y); }}
  else if (u.y < -1e-12) {{ tLo = Math.max(tLo, (395 - A0.y) / u.y); tHi = Math.min(tHi, (70 - A0.y) / u.y); }}
  t = Math.min(Math.max(t, tLo), tHi);
  return {{x: A0.x + t * u.x, y: A0.y + t * u.y}};
}}

function update() {{
  tri.setAttribute('points', `${{A.x}},${{A.y}} ${{B0.x}},${{B0.y}} ${{C0.x}},${{C0.y}}`);
  dotA.setAttribute('cx', A.x); dotA.setAttribute('cy', A.y);
  tA.setAttribute('x', A.x - 8); tA.setAttribute('y', A.y - 14);
  // A 到 BC 的垂足与高线
  const ft = (A.x - B0.x) * v.x + (A.y - B0.y) * v.y;
  const F = {{x: B0.x + ft * v.x, y: B0.y + ft * v.y}};
  hl.setAttribute('x1', A.x); hl.setAttribute('y1', A.y);
  hl.setAttribute('x2', F.x); hl.setAttribute('y2', F.y);
  const hUnits = Math.hypot(A.x - F.x, A.y - F.y) / {_SCALE};
  const sUnits = BASE * hUnits / 2;
  info.innerHTML = `底 BC = <b>${{round2(BASE)}}</b>（固定） ｜ 高 h = <b>${{round2(hUnits)}}</b>（不变） ｜ ` +
    `面积 S = ½ × BC × h = <b>${{round2(sUnits)}}</b>（不变）`;
}}

// 只有 A 可拖动，B、C、D 均固定
let dragging = false;
dotA.addEventListener('pointerdown', e => {{
  dragging = true;
  try {{ svg.setPointerCapture(e.pointerId); }} catch (err) {{}}
  e.preventDefault();
}});
svg.addEventListener('pointermove', e => {{
  if (!dragging) return;
  A = constrain(toLocal(e));
  update();
}});
svg.addEventListener('pointerup', () => {{ dragging = false; }});
update();
{_JS_HELPERS}
</script>
</body></html>"""


# 练习图中的四个拉面模型（单位坐标：大正方形 10×10 在左，小正方形 7×7 在右）
_PULL_FIGURES = {
    # 图1：轨道 = 大正方形底边；底 BC = 小正方形上边；S = 7×7÷2 = 24.5
    "pull1": _build_pull_figure(1, (0, 0), (10, 0), (10, 7), (17, 7)),
    # 图2：轨道 = 大正方形对角线；底 BC ∥ 轨道；S = 7×7÷2 = 24.5
    "pull2": _build_pull_figure(2, (0, 10), (10, 0), (10, 7), (17, 0)),
    # 图3：轨道 = 大正方形顶边；底 BC = 小正方形底边；S = 10×7÷2 = 35
    "pull3": _build_pull_figure(3, (0, 10), (10, 10), (10, 0), (17, 0)),
    # 图4：轨道 ∥ BC（斜向）；S = 10×10÷2 = 50
    "pull4": _build_pull_figure(4, (17, 7), (10, 0), (0, 0), (10, 10)),
}

_TEMPLATES = {
    "same_base": _SAME_BASE_HTML,
    "same_base_ac": _SAME_BASE_AC_HTML,
    "same_base_bc": _SAME_BASE_BC_HTML,
    "same_height": _SAME_HEIGHT_HTML,
    **_PULL_FIGURES,
}


def render_draggable_figure(mode: str = "same_base", height: int = 545) -> None:
    html = _TEMPLATES.get(mode, _SAME_BASE_HTML)
    components.html(html, height=height, scrolling=False)
