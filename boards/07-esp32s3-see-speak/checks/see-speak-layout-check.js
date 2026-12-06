// 会看会说的小设备板的 PCB 检查（这块板特有，PCB 阶段）：从编辑器读回走线、过孔、焊盘、铺出来的铜、丝印文字，判六件事。判据都在 board.json 的 args 里，第一次跑之前写定。
// 读法照第 6 级 checks/motor-layout-check.js（电流树、散热过孔、铺铜读法都是从那里搬来的，那边第一次跑踩过的坑已经改过），这里推广成「好几棵电流树」。
// 1. 大电流线够粗（args.width）：按 IPC-2221 外层公式 I = k × ΔT^0.44 × A^0.725（A 是截面积 mil²）由电流反算最小线宽，逐段比。
//    每根网络一棵树（args.width.trees：net、source 一颗器件、sinks_A 每颗负载器件拿多少电流）。把这根网络的铜（线段、过孔、焊盘）连成一张电阻网，
//    每段线的电导按 线宽 / 长度 算（同一层铜厚一样，常数约掉），在源器件注入、负载器件流出，解一遍直流，得到每段线实际分到的电流。
//    同一颗器件同网络的几只焊盘算一个点（器件内部连着）。铜连没连上按「铜有没有碰到」判：线段端点落在焊盘范围里（加半个线宽）、落在过孔铜环上、
//    和同一层另一段的端点或中线隔着不到半个线宽。
//    颈缩：线段两端都在某只焊盘中心 neckRadius_mil 以内、那只焊盘本身比要求的线宽还窄（粗线根本进不去）、而且这段的电流不超过那颗器件自己进出的电流，这一小段不判。
//    负载和源不在同一块铜上，算问题。反向自检：每棵树里分到的最大电流不能比最大的负载还小（不然是源和负载被并成了一个点，检查会白白通过）。
//    电流数由原理图阶段的 see-speak-wiring-check.py 第 39 条核过（不小于它按最坏情况算出来的），这里只用。
// 2. 散热焊盘下的过孔（args.thermal，一项一颗芯片）：中心落在散热焊盘范围（epHalf_mil，板子坐标方向的半宽，从 olb.py libfp 读的封装尺寸）里的 net 过孔 ≥ minViasInEp；
//    孔径 ≥ minHole_mil；每个过孔在底层都碰到 net 的铜（过孔中心在底层铜皮里，或铜皮边缘离过孔中心不超过过孔半径 + 0.5 mil：花焊盘连法）。
// 3. 去耦电容、串联电阻离脚近（args.near）：part 上和 pin 同一网络的焊盘里，最近的那只中心到 pin 中心 ≤ max_mm；pin 读回的网络要等于 net。
// 4. 麦克风旁边的电容（args.mic）：Syntiant 手册第 5 页「Capacitors near the microphone should not contain Class 2 dielectrics」。
//    c0g 里列的电容（介质由原理图检查第 28 条从型号读出是 C0G）以外的电容都按 Class 2 算：它们每只焊盘中心离麦克风每只焊盘中心 ≥ minClass2_mm；
//    并且离麦克风电源脚（vddPin）最近的、同网络的电容是 c0g 里的那颗。
// 5. 插座、开关靠板边（args.edge）：外形范围在那条板边方向上离板边 ≤ maxGap_mil、伸出不超过 maxOverhang_mil；写了 minOverhang_mil 的（拨动开关的拨杆）还要至少伸出这么多。
// 6. 电池插座的 + / − 丝印（args.marks）：顶层丝印上要有内容正好是 text 的文字，离对应焊盘中心 ≤ maxDistance_mm，而且离这只焊盘比离另一只近；
//    焊盘读回的网络要等于 net（+ 是 BAT、− 是 BAT_N）。反向自检：丝印层上一共读到几处文字也报出来。
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const a = __CLI__.args; const MM = 0.0254; const r2 = v => Math.round(v * 100) / 100;
const out = { problems: [] }; const P = s => out.problems.push(s);
// ---- 读器件和焊盘
const comps = {}; const pads = [];
for (const c of await eda.pcb_PrimitiveComponent.getAll()) {
  const ref = c.getState_Designator(); const id = c.getState_PrimitiveId();
  comps[ref] = { id, x: c.getState_X(), y: c.getState_Y(), rot: c.getState_Rotation() };
  for (const q of await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id)) {
    let w = 30, h = 30, rot = 0, layer = 1;
    try { const s = q.getState_Pad(); if (Array.isArray(s)) { w = Number(s[1]) || w; h = Number(s[2]) || w; } rot = q.getState_Rotation() || 0; layer = q.getState_Layer(); } catch (e) {}
    pads.push({ ref, num: String(q.getState_PadNumber()), net: q.getState_Net() || '', x: q.getState_X(), y: q.getState_Y(), w, h, rot, layer });
  }
}
const padOf = s => { const [ref, num] = String(s).split('.'); return pads.filter(q => q.ref === ref && q.num === num); };
const center = s => { const ps = padOf(s); return ps.length ? [ps.reduce((t, q) => t + q.x, 0) / ps.length, ps.reduce((t, q) => t + q.y, 0) / ps.length] : null; };
const bbox = async ref => { const bb = await eda.pcb_Primitive.getPrimitivesBBox([comps[ref].id]); return [bb.minX, bb.minY, bb.maxX, bb.maxY]; };
// ---- 读走线、圆弧、过孔
const segs = [];
for (const l of await eda.pcb_PrimitiveLine.getAll()) {
  const layer = l.getState_Layer(); if (layer !== 1 && layer !== 2) continue;
  segs.push({ net: l.getState_Net() || '', layer, w: l.getState_LineWidth(), x1: l.getState_StartX(), y1: l.getState_StartY(), x2: l.getState_EndX(), y2: l.getState_EndY() });
}
try {
  for (const q of await eda.pcb_PrimitiveArc.getAll()) {
    const layer = q.getState_Layer(); if (layer !== 1 && layer !== 2) continue;
    segs.push({ net: q.getState_Net() || '', layer, w: q.getState_LineWidth(), x1: q.getState_StartX(), y1: q.getState_StartY(), x2: q.getState_EndX(), y2: q.getState_EndY(), arc: true });
  }
} catch (e) { out.arcReadError = String(e && e.message || e); }
const vias = (await eda.pcb_PrimitiveVia.getAll()).map(v => ({ net: v.getState_Net() || '', x: v.getState_X(), y: v.getState_Y(), hole: v.getState_HoleDiameter(), d: v.getState_Diameter() }));
// ---- 1. 线宽
const W = a.width; const ipc = W.ipc;
const needW = i => Math.pow(i / (ipc.k * Math.pow(ipc.dT_C, 0.44)), 1 / 0.725) / ipc.copper_mil;
const segDist = (px, py, s) => { const dx = s.x2 - s.x1, dy = s.y2 - s.y1, L = dx * dx + dy * dy; let t = L ? ((px - s.x1) * dx + (py - s.y1) * dy) / L : 0; t = Math.max(0, Math.min(1, t)); return [Math.hypot(px - (s.x1 + t * dx), py - (s.y1 + t * dy)), t]; };
const padHalf = q => { const rot = ((Math.round(q.rot || 0) % 180) + 180) % 180; return rot === 90 ? [q.h / 2, q.w / 2] : [q.w / 2, q.h / 2]; };
const padLayerOk = (q, layer) => q.layer === 12 || q.layer === layer;
const nearPad = (x, y, q, m) => { const [hx, hy] = padHalf(q); const dx = Math.max(0, Math.abs(x - q.x) - hx), dy = Math.max(0, Math.abs(y - q.y) - hy); return Math.hypot(dx, dy) <= m; };
let TERM = {};
const isNeck = (s, need, cur) => pads.some(q => q.net === s.net && Math.min(q.w, q.h) < need && cur <= (TERM[q.ref] || 0) + 1e-6 &&
  Math.hypot(s.x1 - q.x, s.y1 - q.y) <= W.neckRadius_mil && Math.hypot(s.x2 - q.x, s.y2 - q.y) <= W.neckRadius_mil);
function solve(net, source, sinks) {
  const S = segs.filter(s => s.net === net); const V = vias.filter(v => v.net === net); const Q = pads.filter(q => q.net === net);
  const parent = []; const find = i => (parent[i] === i ? i : (parent[i] = find(parent[i]))); const uni = (i, j) => { parent[find(i)] = find(j); };
  const node = () => { parent.push(parent.length); return parent.length - 1; };
  const grp = {}; for (const q of Q) { if (grp[q.ref] === undefined) grp[q.ref] = node(); q.node = grp[q.ref]; }
  for (const v of V) v.node = node();
  const ends = S.map(() => [node(), node()]);
  S.forEach((s, m) => {
    for (const [e, x, y] of [[ends[m][0], s.x1, s.y1], [ends[m][1], s.x2, s.y2]]) {
      for (const q of Q) if (padLayerOk(q, s.layer) && nearPad(x, y, q, s.w / 2)) uni(e, q.node);
      for (const v of V) if (Math.hypot(x - v.x, y - v.y) <= v.d / 2 + s.w / 2) uni(e, v.node);
    }
  });
  for (let m = 0; m < S.length; m++) for (let n = m + 1; n < S.length; n++) {
    if (S[m].layer !== S[n].layer) continue; const tol = Math.min(S[m].w, S[n].w) / 2;
    const pm = [[S[m].x1, S[m].y1], [S[m].x2, S[m].y2]], pn = [[S[n].x1, S[n].y1], [S[n].x2, S[n].y2]];
    for (let i = 0; i < 2; i++) for (let j = 0; j < 2; j++) if (Math.hypot(pm[i][0] - pn[j][0], pm[i][1] - pn[j][1]) <= tol) uni(ends[m][i], ends[n][j]);
  }
  const edges = [];
  S.forEach((s, m) => {
    const L = Math.hypot(s.x2 - s.x1, s.y2 - s.y1); const cut = [[0, ends[m][0]], [1, ends[m][1]]];
    S.forEach((o, n) => { if (n === m || o.layer !== s.layer) return; for (const [k, x, y] of [[0, o.x1, o.y1], [1, o.x2, o.y2]]) { const [d, t] = segDist(x, y, s); if (d <= s.w / 2 && t * L > s.w / 2 && (1 - t) * L > s.w / 2) cut.push([t, ends[n][k]]); } });
    cut.sort((u, v) => u[0] - v[0]);
    for (let k = 0; k + 1 < cut.length; k++) edges.push({ seg: s, a: cut[k][1], b: cut[k + 1][1], g: s.w / Math.max((cut[k + 1][0] - cut[k][0]) * L, 0.5) });
  });
  const E = edges.map(e => ({ ...e, a: find(e.a), b: find(e.b) }));
  if (grp[source] === undefined) return { segCur: [], unreached: Object.keys(sinks), noSource: true, segments: S.length, vias: V.length, nodes: 0, maxSink: 0 };
  const srcN = find(grp[source]);
  const adj = new Map(); for (const e of E) { if (e.a === e.b) continue; for (const [u, v] of [[e.a, e.b], [e.b, e.a]]) { if (!adj.has(u)) adj.set(u, []); adj.get(u).push(v); } }
  const seen = new Set([srcN]); const st = [srcN]; while (st.length) { const u = st.pop(); for (const v of adj.get(u) || []) if (!seen.has(v)) { seen.add(v); st.push(v); } }
  const inj = new Map(); const unreached = [];
  for (const [ref, i] of Object.entries(sinks)) { const n = grp[ref] === undefined ? null : find(grp[ref]); if (n === null || !seen.has(n)) { unreached.push(ref); continue; } inj.set(n, (inj.get(n) || 0) - i); }
  const idx = new Map(); for (const n of seen) if (n !== srcN) idx.set(n, idx.size);
  const N = idx.size; const A = Array.from({ length: N }, () => new Float64Array(N + 1));
  for (const e of E) { if (e.a === e.b || !seen.has(e.a)) continue; const ia = idx.get(e.a), ib = idx.get(e.b);
    if (ia !== undefined) { A[ia][ia] += e.g; if (ib !== undefined) A[ia][ib] -= e.g; } if (ib !== undefined) { A[ib][ib] += e.g; if (ia !== undefined) A[ib][ia] -= e.g; } }
  for (const [n, i] of inj) if (idx.has(n)) A[idx.get(n)][N] += i;
  for (let c = 0; c < N; c++) { let pv = c; for (let rr = c + 1; rr < N; rr++) if (Math.abs(A[rr][c]) > Math.abs(A[pv][c])) pv = rr; [A[c], A[pv]] = [A[pv], A[c]]; const d = A[c][c] || 1e-30;
    for (let rr = 0; rr < N; rr++) { if (rr === c || !A[rr][c]) continue; const f = A[rr][c] / d; for (let k = c; k <= N; k++) A[rr][k] -= f * A[c][k]; } }
  const Vn = new Map([[srcN, 0]]); for (const [n, i] of idx) Vn.set(n, A[i][N] / (A[i][i] || 1e-30));
  const segCur = E.map(e => [e.seg, (e.a === e.b || !Vn.has(e.a) || !Vn.has(e.b)) ? 0 : Math.abs(e.g * (Vn.get(e.a) - Vn.get(e.b)))]);
  return { segCur, unreached, nodes: seen.size, segments: S.length, vias: V.length, maxSink: Math.max(0, ...Object.values(sinks)) };
}
out.width = {}; out.requiredWidth_mil = {}; let thinTotal = 0;
for (const t of W.trees) {
  const total = Object.values(t.sinks_A).reduce((s, v) => s + v, 0);
  out.requiredWidth_mil[t.net] = r2(needW(total));
  TERM = { ...t.sinks_A, [t.source]: total };
  const r = solve(t.net, t.source, t.sinks_A);
  const rows = []; let minW = 1e9, neckSkipped = 0, maxCur = 0;
  for (const [s, cur] of r.segCur) {
    maxCur = Math.max(maxCur, cur); const need = needW(cur); if (s.w < minW) minW = s.w;
    if (s.w < need - 0.01) {
      if (isNeck(s, need, cur)) { neckSkipped++; continue; }
      rows.push({ width: r2(s.w), need_mil: r2(need), current_A: r2(cur), from: [r2(s.x1), r2(s.y1)], to: [r2(s.x2), r2(s.y2)], layer: s.layer, len_mm: r2(Math.hypot(s.x2 - s.x1, s.y2 - s.y1) * MM) });
    }
  }
  rows.sort((u, v) => v.current_A - u.current_A); thinTotal += rows.length;
  out.width[t.net] = { from: t.source, total_A: r2(total), segments: r.segments, pieces: r.segCur.length, vias: r.vias, nodes: r.nodes, minWidth_mil: r.segments ? r2(minW) : null,
    maxSegmentCurrent_A: r2(maxCur), neckSkipped, tooThin: rows.length, tooThinSample: rows.slice(0, 6) };
  if (r.noSource) P(`${t.net} 上读不到源器件 ${t.source} 的焊盘`);
  if (!r.segments) P(`${t.net} 一段走线都没有读到`);
  if (r.unreached.length) P(`${t.net} 的负载 ${r.unreached.join('、')} 和源 ${t.source} 不在同一块铜上`);
  if (rows.length) P(`${t.net} 有 ${rows.length} 段比按分到的电流算的线宽细（不算颈缩），见 width.${t.net}`);
  if (r.segments && maxCur < r.maxSink - 1e-6) P(`${t.net} 读到的最大分段电流 ${r2(maxCur)} A 比最大的负载 ${r2(r.maxSink)} A 还小，电流没读出来`);
}
// ---- 铺出来的铜（照第 3 级的读法：坐标 10 mil 一格，按板框比出倍数）
const rings = []; let unknownTokens = 0; const poured = await eda.pcb_PrimitivePoured.getAll();
const walk = (path, layer) => {
  if (!Array.isArray(path)) return;
  if (path.length && Array.isArray(path[0])) { for (const sub of path) walk(sub, layer); return; }
  const pts = []; let i = 0;
  while (i < path.length) {
    const t = path[i];
    if (typeof t === 'number') { pts.push([t, path[i + 1]]); i += 2; }
    else if (t === 'L') i += 1;
    else if (t === 'ARC' || t === 'CARC') { pts.push([path[i + 2], path[i + 3]]); i += 4; }
    else if (t === 'R') { const [x, y, w, h] = [path[i + 1], path[i + 2], path[i + 3], path[i + 4]]; pts.push([x, y], [x + w, y], [x + w, y - h], [x, y - h]); i = path.length; }
    else if (t === 'CIRCLE') { const [cx, cy, rad] = [path[i + 1], path[i + 2], path[i + 3]]; for (let k = 0; k < 16; k++) pts.push([cx + rad * Math.cos(k * Math.PI / 8), cy + rad * Math.sin(k * Math.PI / 8)]); i = path.length; }
    else { unknownTokens++; i += 1; }
  }
  if (pts.length >= 3) rings.push({ layer, pts });
};
for (const q of poured) { const layer = q.getState_Layer(); for (const f of q.getState_PourFills() || []) { let path = f.path; if (path && typeof path.getSource === 'function') path = path.getSource(); walk(path, layer); } }
const ol0 = (await eda.pcb_PrimitivePolyline.getAll()).filter(q => q.getState_Layer() === 11).map(q => q.getState_PrimitiveId());
const ob = await eda.pcb_Primitive.getPrimitivesBBox(ol0);
let rminX = 1e9, rmaxX = -1e9, rminY = 1e9, rmaxY = -1e9;
for (const q of rings) for (const [x, y] of q.pts) { rminX = Math.min(rminX, x); rmaxX = Math.max(rmaxX, x); rminY = Math.min(rminY, y); rmaxY = Math.max(rmaxY, y); }
const rawScale = rings.length ? Math.max((ob.maxX - ob.minX) / (rmaxX - rminX), (ob.maxY - ob.minY) / (rmaxY - rminY)) : 0;
const scale = Math.round(rawScale); const scaleOk = scale >= 1 && Math.abs(rawScale - scale) / scale < 0.05;
if (scaleOk) for (const q of rings) q.pts = q.pts.map(([x, y]) => [x * scale, y * scale]);
else P(`铺铜图形的坐标倍数读不明白（${rawScale}）`);
const inside = (x, y, pts) => { let c = false; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [xi, yi] = pts[i], [xj, yj] = pts[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; };
const inCopper = (x, y, layer) => { let c = false; for (const q of rings) if (q.layer === layer && inside(x, y, q.pts)) c = !c; return c; };
const edgeDist = (x, y, layer) => { let m = 1e9; for (const q of rings) { if (q.layer !== layer) continue; for (let i = 0, j = q.pts.length - 1; i < q.pts.length; j = i++) { const [d] = segDist(x, y, { x1: q.pts[j][0], y1: q.pts[j][1], x2: q.pts[i][0], y2: q.pts[i][1] }); m = Math.min(m, d); } } return m; };
out.pour = { pieces: poured.length, rings: rings.length, unknownTokens, coordScale: scale };
// ---- 2. 散热过孔
out.thermal = {};
for (const T of a.thermal) {
  const c = center(T.ic + '.' + T.epPad);
  if (!c) { P(`找不到 ${T.ic} 的散热焊盘 ${T.epPad}`); continue; }
  const ep = padOf(T.ic + '.' + T.epPad)[0];
  if (ep.net !== T.net) P(`${T.ic}.${T.epPad} 读回的网络是 ${ep.net}，应该是 ${T.net}`);
  const [hw, hh] = T.epHalf_mil;
  const inEp = vias.filter(v => v.net === T.net && Math.abs(v.x - c[0]) <= hw && Math.abs(v.y - c[1]) <= hh);
  const rows = inEp.map(v => { const solid = inCopper(v.x, v.y, 2); const ed = edgeDist(v.x, v.y, 2); return { at: [r2(v.x), r2(v.y)], hole: r2(v.hole), bottomSolid: solid, bottomEdge_mil: r2(ed), touches: solid || ed <= v.d / 2 + 0.5 }; });
  out.thermal[T.ic] = { epCenter: [r2(c[0]), r2(c[1])], epHalf_mil: T.epHalf_mil, viasInEp: inEp.length, holes_mil: [...new Set(inEp.map(v => r2(v.hole)))],
    bottomSolid: rows.filter(q => q.bottomSolid).length, bottomSpokeOrEdge: rows.filter(q => !q.bottomSolid && q.touches).length, bottomNotTouching: rows.filter(q => !q.touches).length, sample: rows.slice(0, 4) };
  if (inEp.length < T.minViasInEp) P(`${T.ic} 散热焊盘范围里的 ${T.net} 过孔 ${inEp.length} 个，少于 ${T.minViasInEp}`);
  if (inEp.some(v => v.hole < T.minHole_mil - 0.01)) P(`${T.ic} 有散热过孔孔径小于 ${T.minHole_mil} mil`);
  if (rows.some(q => !q.touches)) P(`${T.ic} 有 ${rows.filter(q => !q.touches).length} 个散热过孔在底层碰不到 ${T.net} 铜`);
}
{ // 反向验证：板上四个角往里 100 mil 的底层应该读得到铜；整板过孔数
  const probe = [[ob.minX + 100, ob.minY + 100], [ob.maxX - 100, ob.minY + 100], [ob.minX + 100, ob.maxY - 100], [ob.maxX - 100, ob.maxY - 100]].map(([x, y]) => inCopper(x, y, 2));
  out.sanity = { cornersBottomCopper: probe, allViasOnBoard: vias.length, gndViasOnBoard: vias.filter(v => v.net === 'GND').length, segmentsOnBoard: segs.length };
  if (!probe.some(Boolean)) P('板子四个角的底层都读不到铜，铺铜读法有问题');
}
// ---- 3. 去耦电容、串联电阻离脚近
out.near_mm = {};
for (const d of a.near) {
  const pin = padOf(d.pin)[0]; if (!pin) { P(`读不到 ${d.pin}`); continue; }
  if (pin.net !== d.net) P(`${d.pin} 应该接 ${d.net}，读回 ${pin.net}`);
  const cand = pads.filter(q => q.ref === d.part && q.net === d.net).map(q => Math.hypot(q.x - pin.x, q.y - pin.y) * MM);
  const m = cand.length ? Math.min(...cand) : null; out.near_mm[d.part + '→' + d.pin] = m === null ? '没有' : r2(m);
  if (m === null || m > d.max_mm) P(`${d.part} 离 ${d.pin}（${d.net}）${m === null ? '不在同一网络' : r2(m) + ' mm'}，判据 ≤ ${d.max_mm} mm`);
}
// ---- 4. 麦克风旁边的电容
{
  const M = a.mic; const micPads = pads.filter(q => q.ref === M.ref);
  if (!micPads.length) P(`读不到麦克风 ${M.ref}`);
  const vdd = padOf(M.ref + '.' + M.vddPin)[0];
  const caps = [...new Set(pads.filter(q => /^C\d+$/.test(q.ref)).map(q => q.ref))];
  const dist = ref => Math.min(...pads.filter(q => q.ref === ref).flatMap(q => micPads.map(m => Math.hypot(q.x - m.x, q.y - m.y)))) * MM;
  const class2 = caps.filter(c => !M.c0g.includes(c)).map(c => [c, dist(c)]).sort((u, v) => u[1] - v[1]);
  out.mic = { capsOnBoard: caps.length, c0g: M.c0g, nearestClass2: class2.slice(0, 3).map(([c, d]) => [c, r2(d)]) };
  const close = class2.filter(([, d]) => d < M.minClass2_mm);
  if (close.length) P(`Class 2 介质的电容离麦克风焊盘不到 ${M.minClass2_mm} mm：${close.map(([c, d]) => c + ' ' + r2(d) + ' mm').join('、')}`);
  if (vdd) {
    const same = caps.map(c => [c, Math.min(...pads.filter(q => q.ref === c && q.net === vdd.net).map(q => Math.hypot(q.x - vdd.x, q.y - vdd.y)))]).filter(([, d]) => isFinite(d)).sort((u, v) => u[1] - v[1]);
    out.mic.vddNet = vdd.net; out.mic.nearestOnVdd = same.slice(0, 3).map(([c, d]) => [c, r2(d * MM)]);
    if (!same.length || !M.c0g.includes(same[0][0])) P(`离麦克风电源脚最近的 ${vdd.net} 电容是 ${same.length ? same[0][0] : '（没有）'}，应该是 ${M.c0g.join('、')}`);
  } else P(`读不到 ${M.ref}.${M.vddPin}`);
}
// ---- 5. 插座、开关靠板边
out.edge = {}; out.boardBBox = [r2(ob.minX), r2(ob.minY), r2(ob.maxX), r2(ob.maxY)];
for (const E of a.edge) {
  if (!comps[E.ref]) { P(`读不到 ${E.ref}`); continue; }
  const bb = await bbox(E.ref); const gap = { right: ob.maxX - bb[2], left: bb[0] - ob.minX, top: ob.maxY - bb[3], bottom: bb[1] - ob.minY }[E.edge];
  out.edge[E.ref] = { edge: E.edge, gap_mil: r2(gap), bbox: bb.map(r2) };
  if (E.maxGap_mil !== undefined && gap > E.maxGap_mil) P(`${E.ref} 离 ${E.edge} 板边 ${r2(gap)} mil，超过 ${E.maxGap_mil} mil`);
  if (gap < -E.maxOverhang_mil) P(`${E.ref} 伸出 ${E.edge} 板边 ${r2(-gap)} mil，超过 ${E.maxOverhang_mil} mil`);
  if (E.minOverhang_mil !== undefined && -gap < E.minOverhang_mil) P(`${E.ref} 只伸出 ${E.edge} 板边 ${r2(-gap)} mil，不到 ${E.minOverhang_mil} mil（${E.why || ''}）`);
}
// ---- 6. 电池插座的 + / − 丝印
{
  const K = a.marks; const strs = (await eda.pcb_PrimitiveString.getAll()).map(s => ({ text: String(s.getState_Text()), layer: s.getState_Layer(), x: s.getState_X(), y: s.getState_Y() }));
  out.marks = { stringsOnBoard: strs.length, onLayer: strs.filter(s => s.layer === K.layer).length, items: {} };
  const ps = K.items.map(it => padOf(K.ref + '.' + it.pad)[0]);
  K.items.forEach((it, i) => {
    const q = ps[i]; if (!q) { P(`读不到 ${K.ref}.${it.pad}`); return; }
    if (q.net !== it.net) P(`${K.ref}.${it.pad} 读回的网络是 ${q.net}，应该是 ${it.net}`);
    const hits = strs.filter(s => s.layer === K.layer && s.text === it.text).map(s => ({ ...s, d: Math.hypot(s.x - q.x, s.y - q.y) * MM, dOther: Math.min(...ps.filter((o, j) => o && j !== i).map(o => Math.hypot(s.x - o.x, s.y - o.y) * MM)) }));
    hits.sort((u, v) => u.d - v.d); const h = hits[0];
    out.marks.items[it.text] = h ? { pad: it.pad, net: q.net, at: [r2(h.x), r2(h.y)], toPad_mm: r2(h.d), toOtherPad_mm: r2(h.dOther), found: hits.length } : { pad: it.pad, found: 0 };
    if (!h) P(`丝印层上没有内容是「${it.text}」的文字`);
    else {
      if (h.d > K.maxDistance_mm) P(`「${it.text}」离 ${K.ref}.${it.pad} ${r2(h.d)} mm，判据 ≤ ${K.maxDistance_mm} mm`);
      if (!(h.d < h.dOther)) P(`「${it.text}」离 ${K.ref}.${it.pad} 不比离另一只焊盘近，看不出标的是哪只脚`);
    }
  });
}
out.tooThinSegments = thinTotal;
out.problemCount = out.problems.length;
out.pass = out.problems.length === 0;
return out;
