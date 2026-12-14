#!/usr/bin/env python3


from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import traceback
import webbrowser

import ai
from board import Board
from moves import generate_moves, apply_move
from rules import check_winner


# =============================================================================
# Embedded Single-Page 3D Nordic Slate Client (Easy to edit colors at the top)
# =============================================================================
HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Tak — 3D Board</title>
  <style>
    /* === EASY COLOR SETTINGS (NORDIC SLATE) === */
    :root {
      --bg-deep: #13171d;
      --rail-bg: #181d24;
      --border: #2d3642;
      --border-subtle: #242c37;
      --text-primary: #f5f8fa;
      --text-secondary: #b8c4d2;
      --text-muted: #8796a8;
      --accent: #d4944e;
      --accent-fg: #12161c;
      --sage: #5da37a;
      --btn-neutral: #232b36;
      --btn-neutral-border: #3d4a5c;
      --mono: 'JetBrains Mono', 'Fira Code', 'DejaVu Sans Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }
    html, body {
      width: 100%; height: 100%; overflow: hidden;
      background: var(--bg-deep); color: var(--text-primary);
      font-family: var(--mono); user-select: none;
      -webkit-font-smoothing: antialiased;
    }
    .app-shell { display: flex; width: 100vw; height: 100vh; }
    .viewport-wrap { flex: 1; position: relative; height: 100%; min-width: 0; }
    #board-canvas { width: 100%; height: 100%; display: block; cursor: grab; }
    #board-canvas:active { cursor: grabbing; }
    #board-canvas.clickable { cursor: pointer; }

    .control-rail {
      width: 280px; height: 100%;
      background: var(--rail-bg); border-left: 1px solid var(--border);
      padding: 16px 16px; display: flex; flex-direction: column;
      justify-content: space-between; flex-shrink: 0; overflow-y: auto; gap: 14px;
    }
    .rail-top { display: flex; flex-direction: column; gap: 14px; }
    .header-block { padding-bottom: 12px; border-bottom: 1px solid var(--border-subtle); }
    .brand-title { font-size: 15px; font-weight: 700; letter-spacing: 0.18em; }
    .turn-row { margin-top: 8px; display: flex; align-items: center; gap: 9px; }
    .turn-swatch { width: 12px; height: 12px; display: inline-block; flex-shrink: 0; }
    .swatch-white { background: #f5f8fa; border: 1px solid #8a98a8; }
    .swatch-black { background: #242c36; border: 1px solid #6b7c90; }
    .turn-text { font-size: 12px; font-weight: 700; letter-spacing: 0.04em; color: var(--accent); }
    .reserves-text { margin-top: 6px; font-size: 10px; line-height: 1.45; color: var(--text-secondary); }

    .control-group { display: flex; flex-direction: column; gap: 6px; }
    .group-label { font-size: 10px; letter-spacing: 0.08em; color: var(--text-muted); }
    .btn-grid { display: grid; gap: 6px; }
    .cols-2 { grid-template-columns: repeat(2, 1fr); }
    .cols-3 { grid-template-columns: repeat(3, 1fr); }

    button {
      font-family: var(--mono); border-radius: 0; cursor: pointer;
      transition: background 0.1s ease, border-color 0.1s ease, color 0.1s ease;
    }
    .seg-btn {
      background: var(--bg-deep); color: var(--text-secondary);
      border: 1px solid var(--border); padding: 8px 4px;
      font-size: 11px; font-weight: 500;
    }
    .seg-btn:hover:not(.active):not(:disabled) { border-color: #4b596b; color: var(--text-primary); }
    .seg-btn.active {
      background: var(--accent); color: var(--accent-fg);
      border-color: var(--accent); font-weight: 700;
    }
    .seg-btn:disabled { opacity: 0.35; cursor: not-allowed; }

    .stack-btn-col { display: flex; flex-direction: column; gap: 6px; }
    .rail-bottom {
      padding-top: 16px; border-top: 1px solid var(--border-subtle);
      display: flex; flex-direction: column; gap: 8px;
    }
    .action-btn {
      width: 100%; background: var(--bg-deep); color: var(--text-secondary);
      border: 1px solid var(--border); padding: 9px 10px;
      font-size: 11px; font-weight: 500; letter-spacing: 0.04em;
    }
    .action-btn:hover { border-color: #4b596b; color: var(--text-primary); }
    .action-btn.primary-neutral {
      background: var(--btn-neutral); color: var(--text-primary);
      border-color: var(--btn-neutral-border); font-weight: 700;
    }
    .action-btn.primary-neutral:hover { background: #2c3644; border-color: #55667d; }
    .action-btn.accent-outline { border-color: var(--sage); color: #8fd4ac; font-weight: 700; }
    .action-btn.accent-outline:hover { background: rgba(93, 163, 122, 0.15); }
    .hidden { display: none !important; }
  </style>
</head>
<body>
  <div class="app-shell">
    <main class="viewport-wrap">
      <canvas id="board-canvas"></canvas>
    </main>

    <aside class="control-rail">
      <div class="rail-top">
        <div class="header-block">
          <div class="brand-title">TAK</div>
          <div class="turn-row">
            <span id="turn-swatch" class="turn-swatch swatch-white"></span>
            <span id="turn-text" class="turn-text">YOUR TURN</span>
          </div>
          <div id="reserves-text" class="reserves-text"></div>
        </div>

        <div class="control-group">
          <div class="group-label">BOARD SIZE</div>
          <div class="btn-grid cols-2">
            <button type="button" class="seg-btn active" data-size="5">5×5</button>
            <button type="button" class="seg-btn" data-size="6">6×6</button>
          </div>
        </div>

        <div class="control-group">
          <div class="group-label">ALGORITHM</div>
          <div class="btn-grid cols-2">
            <button type="button" class="seg-btn active" data-algo="alphabeta">ALPHA-BETA</button>
            <button type="button" class="seg-btn" data-algo="minimax">MINIMAX</button>
          </div>
        </div>

        <div class="control-group">
          <div class="group-label">HEURISTIC</div>
          <div class="btn-grid cols-2">
            <button type="button" class="seg-btn active" data-heuristic="1">H1 ROAD</button>
            <button type="button" class="seg-btn" data-heuristic="2">H2 STACK</button>
          </div>
        </div>

        <div class="control-group">
          <div class="group-label">SEARCH DEPTH</div>
          <div class="btn-grid cols-3">
            <button type="button" class="seg-btn" data-depth="1">D1</button>
            <button type="button" class="seg-btn active" data-depth="2">D2</button>
            <button type="button" class="seg-btn" data-depth="3">D3</button>
          </div>
        </div>

        <div class="control-group">
          <div class="group-label">PIECE</div>
          <div class="btn-grid cols-3">
            <button type="button" class="seg-btn active" data-piece="F">FLAT</button>
            <button type="button" class="seg-btn" data-piece="S">WALL</button>
            <button type="button" class="seg-btn" data-piece="C" id="btn-piece-cap">CAP</button>
          </div>
        </div>

        <div id="stack-actions" class="control-group hidden">
          <div class="group-label" id="carry-label">IN HAND</div>
          <div class="stack-btn-col">
            <button type="button" id="btn-drop-rest" class="action-btn accent-outline hidden">DROP REST HERE</button>
            <button type="button" id="btn-cancel-move" class="action-btn">CANCEL MOVE</button>
          </div>
        </div>
      </div>

      <div class="rail-bottom">
        <button type="button" id="btn-reset-cam" class="action-btn">RESET 3D CAMERA</button>
        <button type="button" id="btn-new-game" class="action-btn primary-neutral">NEW GAME</button>
      </div>
    </aside>
  </div>

<script>
/* === EASY 3D BOARD PALETTE & CAMERA SETTINGS === */
const THEME = {
  bgTop: "#1a2028",
  bgBot: "#0f1318",
  frameTop: "#2b333e",
  frameSide: "#1d232b",
  inlay: "#12161c",
  tileLight: "#CFD7E0",
  tileDark: "#788696",
  tileHoverLight: "#dde4ec",
  tileHoverDark: "#8998aa",
  tileSelected: "#d4944e",
  tileTarget: "#5da37a",
  tileWinRoad: "#e0a458",
  lastMoveRing: "#d4944e",
  coordText: "#9aa8b8",
  wPiece: "#F5F8FA",
  wStroke: "#8a98a8",
  bPiece: "#242C36",
  bStroke: "#5c6b7d"
};

const DEFAULT_YAW = -0.36;
const DEFAULT_PITCH = 0.78;

let boardSize = 5;
let aiDepth = 2;
let useAlphaBeta = true;
let aiHeuristic = 1;
let selectedPiece = "F";
let aiThinking = false;

let yaw = DEFAULT_YAW;
let pitch = DEFAULT_PITCH;
let camDist = 8.6;

let state = null;
let moveState = null;
let hoveredCell = null;

let pieceHitPolys = [];
let tileHitPolys = [];

const canvas = document.getElementById("board-canvas");
const ctx = canvas.getContext("2d");

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [
  a[1] * b[2] - a[2] * b[1],
  a[2] * b[0] - a[0] * b[2],
  a[0] * b[1] - a[1] * b[0]
];
const norm = (a) => {
  const L = Math.hypot(a[0], a[1], a[2]) || 1;
  return [a[0] / L, a[1] / L, a[2] / L];
};
const LIGHT = norm([-0.48, -0.62, 0.88]);

function shadeHex(hex, factor) {
  const n = parseInt(hex.slice(1), 16);
  const r = Math.min(255, Math.max(0, Math.round(((n >> 16) & 255) * factor)));
  const g = Math.min(255, Math.max(0, Math.round(((n >> 8) & 255) * factor)));
  const b = Math.min(255, Math.max(0, Math.round((n & 255) * factor)));
  return `rgb(${r},${g},${b})`;
}

function pointInPoly(px, py, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i][0], yi = poly[i][1];
    const xj = poly[j][0], yj = poly[j][1];
    const intersect = ((yi > py) !== (yj > py)) &&
      (px < ((xj - xi) * (py - yi)) / ((yj - yi) || 1e-9) + xi);
    if (intersect) inside = !inside;
  }
  return inside;
}

function makeBox(cx, cy, z0, z1, hx, hy, angleZ, baseColor, strokeColor, hitTag = null) {
  const ca = Math.cos(angleZ), sa = Math.sin(angleZ);
  const corners2D = [[-hx, -hy], [hx, -hy], [hx, hy], [-hx, hy]].map(([dx, dy]) => [
    cx + dx * ca - dy * sa,
    cy + dx * sa + dy * ca
  ]);
  const B = corners2D.map(([x, y]) => [x, y, z0]);
  const T = corners2D.map(([x, y]) => [x, y, z1]);
  const rawFaces = [
    [T[0], T[1], T[2], T[3]],
    [B[0], B[1], T[1], T[0]],
    [B[1], B[2], T[2], T[1]],
    [B[2], B[3], T[3], T[2]],
    [B[3], B[0], T[0], T[3]],
    [B[3], B[2], B[1], B[0]]
  ];
  return { center: [cx, cy, (z0 + z1) * 0.5], rawFaces, baseColor, strokeColor, hitTag };
}

function makeFrustum(cx, cy, z0, z1, rBot, rTop, sides, baseColor, strokeColor, hitTag = null) {
  const B = [], T = [];
  for (let i = 0; i < sides; i++) {
    const a = (i / sides) * Math.PI * 2 + Math.PI / sides;
    const ca = Math.cos(a), sa = Math.sin(a);
    B.push([cx + rBot * ca, cy + rBot * sa, z0]);
    T.push([cx + rTop * ca, cy + rTop * sa, z1]);
  }
  const rawFaces = [T.slice()];
  for (let i = 0; i < sides; i++) {
    const ni = (i + 1) % sides;
    rawFaces.push([B[i], B[ni], T[ni], T[i]]);
  }
  return { center: [cx, cy, (z0 + z1) * 0.5], rawFaces, baseColor, strokeColor, hitTag };
}

function sumArr(arr) {
  let s = 0;
  for (let i = 0; i < arr.length; i++) s += arr[i];
  return s;
}

function arrEq(a, b) {
  if (a.length !== b.length) return false;
  for (let i = 0; i < a.length; i++) if (a[i] !== b[i]) return false;
  return true;
}

function matchingStackMoves(origin, carry = null, dir = null) {
  if (!state || !state.legal_moves) return [];
  const [sr, sc] = origin;
  return state.legal_moves.filter((mv) => {
    if (mv[0] !== "move" || mv[1] !== sr || mv[2] !== sc) return false;
    if (carry !== null && sumArr(mv[4]) !== carry) return false;
    if (dir !== null && (mv[3][0] !== dir[0] || mv[3][1] !== dir[1])) return false;
    return true;
  });
}

function getStepTargets() {
  const targets = {};
  if (!moveState) return targets;
  const { origin, carry, dir, drops } = moveState;
  const [sr, sc] = origin;

  if (!dir) {
    for (const mv of matchingStackMoves(origin)) {
      if (sumArr(mv[4]) <= carry) {
        const [dr, dc] = mv[3];
        targets[`${sr + dr},${sc + dc}`] = "first_step";
      }
    }
    return targets;
  }

  const [dr, dc] = dir;
  const stepIdx = drops.length;
  const cr = sr + dr * stepIdx;
  const cc = sc + dc * stepIdx;
  const candidates = matchingStackMoves(origin, carry, dir);
  const prefix = drops.slice(0, stepIdx - 1);
  const curCount = drops[stepIdx - 1];

  for (const mv of candidates) {
    const p = mv[4];
    if (p.length >= stepIdx && arrEq(p.slice(0, stepIdx - 1), prefix) && p[stepIdx - 1] >= curCount + 1) {
      targets[`${cr},${cc}`] = "drop_here";
    }
    if (p.length > stepIdx && arrEq(p.slice(0, stepIdx), drops)) {
      targets[`${cr + dr},${cc + dc}`] = "step_forward";
    }
  }
  return targets;
}

function canDropRestHere() {
  if (!moveState || !moveState.dir || !state) return null;
  const { origin, carry, dir, drops } = moveState;
  const rem = carry - sumArr(drops);
  if (rem <= 0) return null;
  const finalDrops = drops.slice(0, -1).concat([drops[drops.length - 1] + rem]);
  return matchingStackMoves(origin, carry, dir).find((mv) => arrEq(mv[4], finalDrops)) || null;
}

function buildPreviewBoard() {
  if (!state) return { grid: [], hand: [], handRC: null };
  const cloneGrid = state.grid.map((row) => row.map((stack) => stack.map((p) => [p[0], p[1]])));
  if (!moveState) return { grid: cloneGrid, hand: [], handRC: null };

  const { origin, carry, dir, drops } = moveState;
  const [sr, sc] = origin;
  const originStack = cloneGrid[sr][sc];
  const hand = originStack.splice(originStack.length - carry, carry);

  if (!dir) return { grid: cloneGrid, hand, handRC: [sr, sc] };

  let cr = sr, cc = sc;
  const [dr, dc] = dir;
  for (const d of drops) {
    cr += dr;
    cc += dc;
    const dropped = hand.splice(0, d);
    const dest = cloneGrid[cr][cc];
    if (dest.length > 0 && dest[dest.length - 1][1] === "S") {
      dest[dest.length - 1] = [dest[dest.length - 1][0], "F"];
    }
    dest.push(...dropped);
  }
  return { grid: cloneGrid, hand, handRC: [cr, cc] };
}

function drawScene() {
  const dpr = window.devicePixelRatio || 1;
  const W = canvas.clientWidth;
  const H = canvas.clientHeight;
  if (!W || !H) return;
  if (canvas.width !== Math.round(W * dpr) || canvas.height !== Math.round(H * dpr)) {
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
  }

  pieceHitPolys = [];
  tileHitPolys = [];

  ctx.save();
  ctx.scale(dpr, dpr);

  const grad = ctx.createLinearGradient(0, 0, 0, H);
  grad.addColorStop(0, THEME.bgTop);
  grad.addColorStop(1, THEME.bgBot);
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, W, H);

  if (!state) { ctx.restore(); return; }

  const N = state.size;
  const half = (N - 1) / 2.0;
  const frameHalf = N * 0.5 + 0.45;
  const inlayHalf = N * 0.5 + 0.06;

  const target = [0, -0.05, 0.14];
  const camPos = [
    target[0] + camDist * Math.cos(pitch) * Math.sin(yaw),
    target[1] - camDist * Math.cos(pitch) * Math.cos(yaw),
    target[2] + camDist * Math.sin(pitch)
  ];
  const fwd = norm(sub(target, camPos));
  const right = norm(cross(fwd, [0, 0, 1]));
  const up = cross(right, fwd);
  const focal = Math.min(W, H) * 1.14;

  function project(p) {
    const v = sub(p, camPos);
    const cz = dot(v, fwd);
    if (cz <= 0.1) return null;
    return [
      W * 0.5 + (dot(v, right) / cz) * focal,
      H * 0.52 - (dot(v, up) / cz) * focal,
      cz
    ];
  }

  function renderSolid(solid, shininess = 0.28) {
    const cSolid = solid.center;
    for (const verts of solid.rawFaces) {
      let fc = [0, 0, 0];
      for (const v of verts) { fc[0] += v[0]; fc[1] += v[1]; fc[2] += v[2]; }
      fc = [fc[0] / verts.length, fc[1] / verts.length, fc[2] / verts.length];

      let n = norm(cross(sub(verts[1], verts[0]), sub(verts[2], verts[0])));
      if (dot(n, sub(fc, cSolid)) < 0) n = [-n[0], -n[1], -n[2]];
      if (dot(n, sub(camPos, fc)) <= 0) continue;

      const pts2d = [];
      let ok = true;
      for (const v of verts) {
        const pr = project(v);
        if (!pr) { ok = false; break; }
        pts2d.push(pr);
      }
      if (!ok) continue;

      const diff = Math.max(0, dot(n, LIGHT));
      const factor = 0.66 + shininess * 1.35 * diff;
      ctx.beginPath();
      ctx.moveTo(pts2d[0][0], pts2d[0][1]);
      for (let i = 1; i < pts2d.length; i++) ctx.lineTo(pts2d[i][0], pts2d[i][1]);
      ctx.closePath();
      ctx.fillStyle = shadeHex(solid.baseColor, factor);
      ctx.fill();
      if (solid.strokeColor) {
        ctx.strokeStyle = solid.strokeColor;
        ctx.lineWidth = 0.78;
        ctx.stroke();
      }
      if (solid.hitTag) pieceHitPolys.push({ ...solid.hitTag, poly: pts2d });
    }
  }

  function drawQuadFlat(pts3d, fill, stroke, lw = 0.8) {
    const pts = pts3d.map(project);
    if (pts.some((p) => !p)) return null;
    ctx.beginPath();
    ctx.moveTo(pts[0][0], pts[0][1]);
    for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
    ctx.closePath();
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = lw; ctx.stroke(); }
    return pts;
  }

  drawQuadFlat(
    [
      [-frameHalf - 0.16, -frameHalf - 0.16, -0.38],
      [frameHalf + 0.30, -frameHalf - 0.16, -0.38],
      [frameHalf + 0.30, frameHalf + 0.10, -0.38],
      [-frameHalf - 0.16, frameHalf + 0.10, -0.38]
    ],
    "rgba(0,0,0,0.48)", null
  );
  renderSolid(makeBox(0, 0, -0.36, -0.02, frameHalf, frameHalf, 0, THEME.frameTop, THEME.frameSide), 0.22);
  drawQuadFlat(
    [[-inlayHalf, -inlayHalf, -0.015], [inlayHalf, -inlayHalf, -0.015], [inlayHalf, inlayHalf, -0.015], [-inlayHalf, inlayHalf, -0.015]],
    THEME.inlay, null
  );

  const { grid: drawGrid, hand, handRC } = buildPreviewBoard();
  const targets = getStepTargets();
  const winRoadSet = new Set((state.winning_road || []).map(([r, c]) => `${r},${c}`));
  const lastMoveSet = new Set((state.last_move_squares || []).map(([r, c]) => `${r},${c}`));

  for (let r = 0; r < N; r++) {
    for (let c = 0; c < N; c++) {
      const cx = (c - half) * 1.0;
      const cy = (half - r) * 1.0;
      const key = `${r},${c}`;
      const isLight = (r + c) % 2 === 0;
      const isHovered = hoveredCell && hoveredCell.kind === "cell" && hoveredCell.r === r && hoveredCell.c === c;

      let col = isLight
        ? (isHovered ? THEME.tileHoverLight : THEME.tileLight)
        : (isHovered ? THEME.tileHoverDark : THEME.tileDark);

      if (winRoadSet.has(key)) col = THEME.tileWinRoad;
      else if (moveState && !moveState.dir && moveState.origin[0] === r && moveState.origin[1] === c) col = THEME.tileSelected;
      else if (targets[key] === "drop_here") col = THEME.tileSelected;
      else if (targets[key]) col = THEME.tileTarget;

      const h = 0.492;
      const stroke = lastMoveSet.has(key) ? THEME.lastMoveRing : "rgba(0,0,0,0.22)";
      const lw = lastMoveSet.has(key) ? 1.8 : 0.7;
      const poly = drawQuadFlat(
        [[cx - h, cy - h, 0], [cx + h, cy - h, 0], [cx + h, cy + h, 0], [cx - h, cy + h, 0]],
        col, stroke, lw
      );
      if (poly) tileHitPolys.push({ kind: "cell", r, c, poly });

      if (targets[key]) {
        const ring = [];
        const zRing = 0.012 + drawGrid[r][c].length * 0.162;
        for (let k = 0; k < 16; k++) {
          const a = (k / 16) * Math.PI * 2;
          ring.push([cx + 0.16 * Math.cos(a), cy + 0.16 * Math.sin(a), zRing]);
        }
        drawQuadFlat(ring, "rgba(255,255,255,0.82)", "rgba(0,0,0,0.55)", 1.0);
      }
    }
  }

  ctx.fillStyle = THEME.coordText;
  ctx.font = "bold 10.5px monospace";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  const files = ["a", "b", "c", "d", "e", "f"];
  const rimOffset = N * 0.5 + 0.25;
  for (let i = 0; i < N; i++) {
    const pf = project([(i - half) * 1.0, -rimOffset, -0.01]);
    if (pf) ctx.fillText(files[i], pf[0], pf[1]);
    const pr = project([-rimOffset, (i - half) * 1.0, -0.01]);
    if (pr) ctx.fillText(String(i + 1), pr[0], pr[1]);
  }

  const solids = [];
  const shadows = [];

  function pushPieceSolids(cx, cy, zBase, color, kind, lifted, hitTag) {
    const pCol = color === "W" ? THEME.wPiece : THEME.bPiece;
    const pStr = color === "W" ? THEME.wStroke : THEME.bStroke;
    if (lifted) shadows.push([cx + 0.14, cy + 0.14, 0.34]);
    else if (zBase < 0.02 && hitTag && hitTag.kind === "cell") shadows.push([cx + 0.06, cy + 0.05, kind === "S" ? 0.28 : 0.36]);

    if (kind === "F") {
      solids.push(makeBox(cx, cy, zBase, zBase + 0.155, 0.34, 0.34, 0, pCol, pStr, hitTag));
      return zBase + 0.16;
    }
    if (kind === "S") {
      solids.push(makeBox(cx, cy, zBase, zBase + 0.56, 0.35, 0.085, Math.PI / 4, pCol, pStr, hitTag));
      return zBase + 0.56;
    }
    solids.push(makeFrustum(cx, cy, zBase, zBase + 0.12, 0.25, 0.23, 10, pCol, pStr, hitTag));
    solids.push(makeFrustum(cx, cy, zBase + 0.12, zBase + 0.48, 0.18, 0.14, 10, pCol, pStr, hitTag));
    solids.push(makeFrustum(cx, cy, zBase + 0.48, zBase + 0.62, 0.22, 0.20, 10, pCol, pStr, hitTag));
    return zBase + 0.62;
  }

  for (let r = 0; r < N; r++) {
    for (let c = 0; c < N; c++) {
      const stack = drawGrid[r][c];
      const cx = (c - half) * 1.0;
      const cy = (half - r) * 1.0;
      const tag = { kind: "cell", r, c };
      let z = 0.0;
      for (let idx = 0; idx < stack.length; idx++) {
        z = pushPieceSolids(cx, cy, z, stack[idx][0], stack[idx][1], false, tag);
      }
      if (handRC && handRC[0] === r && handRC[1] === c && hand.length > 0) {
        z += 0.44;
        for (let idx = 0; idx < hand.length; idx++) {
          z = pushPieceSolids(cx, cy, z, hand[idx][0], hand[idx][1], true, tag);
        }
      }
    }
  }

  function addReservePiles(color, stonesLeft, capsLeft) {
    const sign = color === "W" ? -1 : 1;
    const baseX = sign * (frameHalf + 0.62);
    const pCol = color === "W" ? THEME.wPiece : THEME.bPiece;
    const pStr = color === "W" ? THEME.wStroke : THEME.bStroke;
    const flatTag = color === "W" ? { kind: "reserve", piece: "F" } : null;
    const capTag = color === "W" ? { kind: "reserve", piece: "C" } : null;

    let rem = stonesLeft;
    let pileIdx = 0;
    while (rem > 0) {
      const count = Math.min(5, rem);
      const colOffset = Math.floor(pileIdx / 4);
      const rowOffset = pileIdx % 4;
      const px = baseX + sign * (colOffset * 0.72);
      const py = sign * (1.2 - rowOffset * 0.78);
      for (let h = 0; h < count; h++) {
        const z0 = -0.36 + h * 0.14;
        solids.push(makeBox(px, py, z0, z0 + 0.132, 0.29, 0.29, 0, pCol, pStr, flatTag));
      }
      rem -= count;
      pileIdx++;
    }
    if (capsLeft > 0) {
      pushPieceSolids(baseX, sign * -1.95, -0.36, color, "C", false, capTag);
    }
  }

  addReservePiles("W", state.stones.W, state.caps.W);
  addReservePiles("B", state.stones.B, state.caps.B);

  for (const [sx, sy, rad] of shadows) {
    drawQuadFlat(
      [[sx - rad, sy - rad, 0.004], [sx + rad, sy - rad, 0.004], [sx + rad, sy + rad, 0.004], [sx - rad, sy + rad, 0.004]],
      "rgba(0,0,0,0.25)", null
    );
  }

  solids.sort((a, b) => {
    const ha = (a.center[0] - camPos[0]) ** 2 + (a.center[1] - camPos[1]) ** 2;
    const hb = (b.center[0] - camPos[0]) ** 2 + (b.center[1] - camPos[1]) ** 2;
    if (Math.abs(hb - ha) > 1e-4) return hb - ha;
    return a.center[2] - b.center[2];
  });

  for (const s of solids) renderSolid(s, 0.30);
  ctx.restore();
}

function pickAt(clientX, clientY) {
  const rect = canvas.getBoundingClientRect();
  const x = clientX - rect.left;
  const y = clientY - rect.top;
  for (let i = pieceHitPolys.length - 1; i >= 0; i--) {
    if (pointInPoly(x, y, pieceHitPolys[i].poly)) return pieceHitPolys[i];
  }
  for (let i = tileHitPolys.length - 1; i >= 0; i--) {
    if (pointInPoly(x, y, tileHitPolys[i].poly)) return tileHitPolys[i];
  }
  return null;
}

function syncUI() {
  if (!state) return;
  const swatch = document.getElementById("turn-swatch");
  const turnText = document.getElementById("turn-text");

  if (state.winner) {
    if (state.winner === "W") { swatch.className = "turn-swatch swatch-white"; turnText.textContent = "WHITE WINS"; }
    else if (state.winner === "B") { swatch.className = "turn-swatch swatch-black"; turnText.textContent = "AI WINS"; }
    else { swatch.className = "turn-swatch swatch-white"; turnText.textContent = "DRAW"; }
  } else if (aiThinking || state.turn === "B") {
    swatch.className = "turn-swatch swatch-black";
    turnText.textContent = "AI THINKING...";
  } else if (state.ply < 2) {
    swatch.className = "turn-swatch swatch-white";
    turnText.textContent = "OPENING FLAT";
  } else {
    swatch.className = "turn-swatch swatch-white";
    turnText.textContent = "YOUR TURN";
  }

  const capBtn = document.getElementById("btn-piece-cap");
  const wallBtn = document.querySelector('[data-piece="S"]');
  const openingLock = state.ply < 2;
  capBtn.disabled = openingLock || state.caps.W <= 0;
  wallBtn.disabled = openingLock || state.stones.W <= 0;
  if ((selectedPiece === "C" && capBtn.disabled) || (selectedPiece === "S" && wallBtn.disabled)) {
    setPieceSelection("F");
  }

  const stackBox = document.getElementById("stack-actions");
  const dropRestBtn = document.getElementById("btn-drop-rest");
  const carryLbl = document.getElementById("carry-label");
  if (moveState) {
    carryLbl.textContent = `IN HAND: ${moveState.carry - sumArr(moveState.drops)}`;
    stackBox.classList.remove("hidden");
    dropRestBtn.classList.toggle("hidden", !canDropRestHere());
  } else {
    stackBox.classList.add("hidden");
  }

  const resEl = document.getElementById("reserves-text");
  if (resEl) {
    resEl.innerHTML =
      `Board: ${state.size}×${state.size} | Ply: ${state.ply}<br>` +
      `W (You): ${state.stones.W}S / ${state.caps.W}C<br>` +
      `B (AI) : ${state.stones.B}S / ${state.caps.B}C`;
  }
}

function setPieceSelection(kind) {
  selectedPiece = kind;
  document.querySelectorAll("[data-piece]").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.piece === kind);
  });
}

async function apiPost(url, payload) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  return res.json();
}

async function startNewGame(size = boardSize) {
  boardSize = size;
  moveState = null;
  aiThinking = false;
  camDist = size === 6 ? 9.9 : 8.6;
  document.querySelectorAll("[data-size]").forEach((btn) => {
    btn.classList.toggle("active", Number(btn.dataset.size) === size);
  });
  state = await apiPost("/api/new_game", { size });
  setPieceSelection("F");
  syncUI();
  drawScene();
}

async function runAITurnIfNeeded(expectedGameId) {
  if (!state || state.winner || state.turn !== "B") return;
  aiThinking = true;
  syncUI();
  try {
    const afterAi = await apiPost("/api/ai_move", {
      game_id: expectedGameId,
      depth: aiDepth,
      use_alphabeta: useAlphaBeta,
      heuristic: aiHeuristic
    });
    if (afterAi && !afterAi.error && state && afterAi.game_id === state.game_id) {
      state = afterAi;
    }
  } catch (err) {
    console.error("AI move failed:", err);
  } finally {
    aiThinking = false;
    syncUI();
    drawScene();
  }
}

async function submitHumanMove(mv) {
  if (!state || aiThinking) return;
  const currentGameId = state.game_id;
  moveState = null;
  const updated = await apiPost("/api/human_move", { game_id: currentGameId, move: mv });
  if (updated.error) return;
  state = updated;
  syncUI();
  drawScene();
  await runAITurnIfNeeded(currentGameId);
}

function cancelStackMove() {
  if (moveState) { moveState = null; syncUI(); drawScene(); }
}

function handleBoardClick(hit) {
  if (!hit || !state || state.winner || aiThinking || state.turn !== "W") return;
  if (hit.kind === "reserve") {
    if (state.ply >= 2) {
      if (hit.piece === "C" && state.caps.W > 0) setPieceSelection("C");
      if (hit.piece === "F" && state.stones.W > 0) setPieceSelection("F");
    }
    return;
  }

  const { r, c } = hit;
  if (moveState) {
    const [sr, sc] = moveState.origin;
    const targets = getStepTargets();
    const key = `${r},${c}`;

    if (!moveState.dir && r === sr && c === sc) {
      const validCarries = Array.from(
        new Set(matchingStackMoves([sr, sc]).map((m) => sumArr(m[4])).filter((k) => k < moveState.carry))
      ).sort((a, b) => a - b);
      if (validCarries.length > 0) moveState.carry = validCarries[validCarries.length - 1];
      else moveState = null;
      syncUI(); drawScene();
      return;
    }

    if (targets[key]) {
      const action = targets[key];
      if (action === "first_step") {
        const dr = r - sr, dc = c - sc;
        const dirCarries = matchingStackMoves([sr, sc], null, [dr, dc])
          .map((m) => sumArr(m[4])).filter((k) => k <= moveState.carry);
        moveState.carry = Math.max(...dirCarries);
        moveState.dir = [dr, dc];
        moveState.drops = [1];
      } else if (action === "drop_here") {
        moveState.drops[moveState.drops.length - 1] += 1;
      } else if (action === "step_forward") {
        moveState.drops.push(1);
      }

      if (sumArr(moveState.drops) === moveState.carry) {
        submitHumanMove(["move", sr, sc, moveState.dir, moveState.drops]);
      } else {
        syncUI(); drawScene();
      }
      return;
    }
    if (moveState.dir) return;
    moveState = null;
  }

  const stack = state.grid[r][c];
  if (stack.length === 0) {
    const kind = state.ply < 2 ? "F" : selectedPiece;
    const legal = state.legal_moves.find((m) => m[0] === "place" && m[1] === r && m[2] === c && m[3] === kind);
    if (legal) submitHumanMove(legal);
    return;
  }

  if (stack[stack.length - 1][0] === "W") {
    const movesFromHere = matchingStackMoves([r, c]);
    if (movesFromHere.length > 0) {
      const maxCarry = Math.max(...movesFromHere.map((m) => sumArr(m[4])));
      moveState = { origin: [r, c], carry: maxCarry, dir: null, drops: [] };
      syncUI(); drawScene();
    }
  }
}

let pointerDown = false, didDrag = false, downX = 0, downY = 0, prevX = 0, prevY = 0;

canvas.addEventListener("contextmenu", (e) => { e.preventDefault(); cancelStackMove(); });
canvas.addEventListener("pointerdown", (e) => {
  if (e.button === 2) return;
  pointerDown = true; didDrag = false;
  downX = prevX = e.clientX; downY = prevY = e.clientY;
  canvas.setPointerCapture(e.pointerId);
});
canvas.addEventListener("pointermove", (e) => {
  if (pointerDown) {
    const dx = e.clientX - prevX, dy = e.clientY - prevY;
    if (Math.hypot(e.clientX - downX, e.clientY - downY) > 5) didDrag = true;
    if (didDrag) {
      yaw += dx * 0.0095;
      pitch = Math.max(0.36, Math.min(1.34, pitch + dy * 0.008));
      prevX = e.clientX; prevY = e.clientY;
      drawScene();
    }
    return;
  }
  const hit = pickAt(e.clientX, e.clientY);
  const changed = JSON.stringify(hit ? [hit.kind, hit.r, hit.c, hit.piece] : null) !==
                  JSON.stringify(hoveredCell ? [hoveredCell.kind, hoveredCell.r, hoveredCell.c, hoveredCell.piece] : null);
  hoveredCell = hit;
  canvas.classList.toggle("clickable", Boolean(hit));
  if (changed) drawScene();
});
canvas.addEventListener("pointerup", (e) => {
  if (!pointerDown) return;
  pointerDown = false;
  if (!didDrag && e.button === 0) handleBoardClick(pickAt(e.clientX, e.clientY));
});
canvas.addEventListener("wheel", (e) => {
  e.preventDefault();
  camDist = Math.max(6.2, Math.min(13.5, camDist + e.deltaY * 0.004));
  drawScene();
}, { passive: false });

window.addEventListener("keydown", (e) => {
  if (e.key === "Escape") cancelStackMove();
  if (e.key === "1") setPieceSelection("F");
  if (e.key === "2" && state && state.ply >= 2 && state.stones.W > 0) setPieceSelection("S");
  if (e.key === "3" && state && state.ply >= 2 && state.caps.W > 0) setPieceSelection("C");
});
window.addEventListener("resize", drawScene);

document.querySelectorAll("[data-size]").forEach((btn) => {
  btn.addEventListener("click", () => startNewGame(Number(btn.dataset.size)));
});
document.querySelectorAll("[data-algo]").forEach((btn) => {
  btn.addEventListener("click", () => {
    useAlphaBeta = btn.dataset.algo === "alphabeta";
    document.querySelectorAll("[data-algo]").forEach((b) => {
      b.classList.toggle("active", b.dataset.algo === btn.dataset.algo);
    });
  });
});
document.querySelectorAll("[data-heuristic]").forEach((btn) => {
  btn.addEventListener("click", () => {
    aiHeuristic = Number(btn.dataset.heuristic);
    document.querySelectorAll("[data-heuristic]").forEach((b) => {
      b.classList.toggle("active", Number(b.dataset.heuristic) === aiHeuristic);
    });
  });
});
document.querySelectorAll("[data-depth]").forEach((btn) => {
  btn.addEventListener("click", () => {
    aiDepth = Number(btn.dataset.depth);
    document.querySelectorAll("[data-depth]").forEach((b) => {
      b.classList.toggle("active", Number(b.dataset.depth) === aiDepth);
    });
  });
});
document.querySelectorAll("[data-piece]").forEach((btn) => {
  btn.addEventListener("click", () => { if (!btn.disabled) setPieceSelection(btn.dataset.piece); });
});
document.getElementById("btn-drop-rest").addEventListener("click", () => {
  const mv = canDropRestHere();
  if (mv) submitHumanMove(mv);
});
document.getElementById("btn-cancel-move").addEventListener("click", cancelStackMove);
document.getElementById("btn-reset-cam").addEventListener("click", () => {
  yaw = DEFAULT_YAW; pitch = DEFAULT_PITCH;
  camDist = boardSize === 6 ? 9.9 : 8.6;
  drawScene();
});
document.getElementById("btn-new-game").addEventListener("click", () => startNewGame(boardSize));

(async function init() {
  const res = await fetch("/api/state");
  state = await res.json();
  boardSize = state.size;
  camDist = boardSize === 6 ? 9.9 : 8.6;
  syncUI();
  drawScene();
  await runAITurnIfNeeded(state.game_id);
})();
</script>
</body>
</html>
"""


def _find_winning_road(b: Board, color: str):
    def is_road(r, c):
        top = b.top(r, c)
        return top is not None and top[0] == color and top[1] in ("F", "C")

    q = deque()
    parent = {}
    for r in range(b.size):
        if is_road(r, 0):
            q.append((r, 0))
            parent[(r, 0)] = None
    while q:
        r, c = q.popleft()
        if c == b.size - 1:
            path, cur = [], (r, c)
            while cur is not None:
                path.append(list(cur))
                cur = parent[cur]
            return path[::-1]
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < b.size and 0 <= nc < b.size and (nr, nc) not in parent and is_road(nr, nc):
                parent[(nr, nc)] = (r, c)
                q.append((nr, nc))

    q = deque()
    parent = {}
    for c in range(b.size):
        if is_road(0, c):
            q.append((0, c))
            parent[(0, c)] = None
    while q:
        r, c = q.popleft()
        if r == b.size - 1:
            path, cur = [], (r, c)
            while cur is not None:
                path.append(list(cur))
                cur = parent[cur]
            return path[::-1]
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < b.size and 0 <= nc < b.size and (nr, nc) not in parent and is_road(nr, nc):
                parent[(nr, nc)] = (r, c)
                q.append((nr, nc))
    return None


def _move_touched_squares(move):
    if move[0] == "place":
        return [[move[1], move[2]]]
    _, r, c, (dr, dc), drops = move
    touched = [[r, c]]
    cr, cc = r, c
    for _ in drops:
        cr += dr
        cc += dc
        touched.append([cr, cc])
    return touched


def _json_to_move(raw):
    if raw[0] == "place":
        return ("place", int(raw[1]), int(raw[2]), str(raw[3]))
    if raw[0] == "move":
        dr, dc = int(raw[3][0]), int(raw[3][1])
        drops = tuple(int(x) for x in raw[4])
        return ("move", int(raw[1]), int(raw[2]), (dr, dc), drops)
    raise ValueError("Invalid move")


class _GameSession:
    def __init__(self):
        self.lock = threading.Lock()
        self.game_id = 1
        self.board = Board(5)
        self.last_move_squares = []

    def reset(self, size: int = 5):
        if size not in (5, 6):
            size = 5
        with self.lock:
            self.game_id += 1
            self.board = Board(size)
            self.last_move_squares = []
            return self._serialize_locked()

    def load_tps(self, tps_str: str):
        try:
            loaded = Board.from_tps(tps_str)
            if loaded.size not in (5, 6):
                return {"error": f"Unsupported size {loaded.size}x{loaded.size} (use 5x5 or 6x6)."}, 400
        except Exception as exc:
            return {"error": f"Invalid TPS: {exc}"}, 400
        with self.lock:
            self.game_id += 1
            self.board = loaded
            self.last_move_squares = []
            return self._serialize_locked(), 200

    def serialize(self):
        with self.lock:
            return self._serialize_locked()

    def _serialize_locked(self):
        winner = check_winner(self.board)
        if winner is None and self.board.ply >= 300:
            winner = "draw"
        legal = [] if winner is not None else generate_moves(self.board)
        winning_road = _find_winning_road(self.board, winner) if winner in ("W", "B") else None
        return {
            "game_id": self.game_id,
            "size": self.board.size,
            "turn": self.board.turn,
            "ply": self.board.ply,
            "grid": self.board.grid,
            "stones": self.board.stones,
            "caps": self.board.caps,
            "legal_moves": legal,
            "winner": winner,
            "winning_road": winning_road,
            "last_move_squares": self.last_move_squares,
        }

    def apply_human(self, game_id: int, raw_move):
        mv = _json_to_move(raw_move)
        with self.lock:
            if game_id != self.game_id:
                return self._serialize_locked(), 409
            if check_winner(self.board) is not None or self.board.turn != "W":
                return {"error": "Not White's turn"}, 400
            if mv not in generate_moves(self.board):
                return {"error": "Illegal move"}, 400
            self.board = apply_move(self.board, mv)
            self.last_move_squares = _move_touched_squares(mv)
            return self._serialize_locked(), 200

    def run_ai(self, game_id: int, depth: int, use_alphabeta: bool = True, heuristic: int = 1):
        depth = max(1, min(3, int(depth)))
        heuristic = 2 if int(heuristic) == 2 else 1
        use_alphabeta = bool(use_alphabeta)
        with self.lock:
            if game_id != self.game_id or check_winner(self.board) is not None or self.board.turn != "B":
                return self._serialize_locked(), 200
            board_snapshot = self.board.copy()

        chosen = ai.best_move(board_snapshot, depth, use_alphabeta=use_alphabeta, heuristic=heuristic)

        with self.lock:
            if game_id == self.game_id and check_winner(self.board) is None and self.board.turn == "B":
                self.board = apply_move(self.board, chosen)
                self.last_move_squares = _move_touched_squares(chosen)
            return self._serialize_locked(), 200


_SESSION = _GameSession()


class _Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/state":
            self._send_json(_SESSION.serialize())
            return
        if path in ("/", "/index.html"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def do_POST(self):
        try:
            path = self.path.split("?", 1)[0]
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads((self.rfile.read(length) if length > 0 else b"{}").decode("utf-8"))

            if path == "/api/new_game":
                self._send_json(_SESSION.reset(int(body.get("size", 5))))
            elif path == "/api/human_move":
                payload, code = _SESSION.apply_human(int(body.get("game_id", 0)), body.get("move"))
                self._send_json(payload, code)
            elif path == "/api/ai_move":
                payload, code = _SESSION.run_ai(
                    int(body.get("game_id", 0)),
                    int(body.get("depth", 2)),
                    bool(body.get("use_alphabeta", True)),
                    int(body.get("heuristic", 1)),
                )
                self._send_json(payload, code)
            else:
                self._send_json({"error": "Not found"}, 404)
        except Exception as exc:
            traceback.print_exc()
            self._send_json({"error": str(exc)}, 500)


def launch_gui(host="127.0.0.1", port=8765, open_browser=True, initial_tps: str | None = None):
    if initial_tps:
        _, code = _SESSION.load_tps(initial_tps)
        if code != 200:
            _SESSION.reset(5)
    else:
        _SESSION.reset(5)
    server = None
    chosen_port = port
    for candidate in range(port, port + 15):
        try:
            server = ThreadingHTTPServer((host, candidate), _Handler)
            chosen_port = candidate
            break
        except OSError:
            continue

    if server is None:
        raise RuntimeError("Could not bind a local port for the Tak 3D GUI.")

    url = f"http://{host}:{chosen_port}"
    print(f"Tak 3D GUI running at {url}  (Press Ctrl+C to stop)")
    if open_browser:
        threading.Timer(0.25, lambda: webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nClosed Tak 3D GUI.")
    finally:
        server.server_close()


if __name__ == "__main__":
    import sys
    tps_arg = sys.argv[2] if len(sys.argv) >= 3 and sys.argv[1] == "--tps" else None
    launch_gui(initial_tps=tps_arg)
