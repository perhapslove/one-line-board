// 电机驱动板的 PCB 检查（这块板特有，PCB 阶段）：从编辑器读回走线、过孔、焊盘、铺出来的铜，判五件事。判据都在 board.json 的 args 里，跑之前写定。
// 1. 大电流线够粗（args.width）：按 IPC-2221 外层公式 I = k × ΔT^0.44 × A^0.725（A 是截面积 mil²）由电流反算最小线宽，逐段比。
//    每段线要扛的电流：把这根网络的铜（线段、过孔、焊盘）连成一张电阻网，每段线的电导按 线宽 / 长度 算（同一层铜厚一样，常数约掉），
//    在源焊盘注入、负载焊盘流出（VM：源 Q1 源极，负载 = vmSinks_A；netCurrent_A 里的网络：两头各一个器件，一头进、一头出这个电流），解一遍直流，
//    得到每段线实际分到的电流。同一颗器件同网络的几只焊盘算一个点（器件内部连着）。铜连没连上按「铜有没有碰到」判：
//    线段端点落在焊盘范围里（加半个线宽）、落在过孔铜环上、和同一层另一段的端点或中线隔着不到半个线宽。
//    第一次跑用的是「端点 0.5 mil 内才算连上、有环就整根按总电流」的读法，读错了（见 README 6.5），改成现在这样；判据（公式、温升、电流）没动。
//    颈缩：线段两端都在某只焊盘中心 neckRadius_mil 以内、那只焊盘本身比要求的线宽还窄（粗线根本进不去）、而且这段的电流不超过那颗器件自己进出的电流，这一小段不判。
//    负载焊盘和源不在同一块铜上，算问题。
// 2. 驱动芯片散热焊盘下的过孔（args.thermal）：中心落在散热焊盘范围里的 GND 过孔数 ≥ minViasInEp，落在 TI 示例铜面范围（metalHalf_mil）里的 ≥ minViasInMetal；
//    孔径 ≥ minHole_mil；每个过孔在底层都碰到 GND 铜（过孔中心在底层铜皮里，或铜皮边缘离过孔中心不超过过孔半径 + 0.5 mil：花焊盘连法）。
// 3. 大电流的地回到电源输入端（args.zone）：电机这一区的器件都在 rect_mil 里、单片机那几颗都在外面；
//    每个大电流的接地焊盘到 J2 负极的直线不穿过模组和 USB 座的外形范围，长度 ≤ maxReturn_mm。这是几何上的近似：铺铜里的电流其实散开走，这里查的是「最短的那条路不经过单片机底下」。
// 4. 去耦和采样电阻离脚近（args.decouple）：同一网络上那颗器件最近的焊盘中心到芯片那只脚的中心 ≤ max_mm。
// 5. 接线端子靠板边（args.edge）：外形范围在那条板边方向上离板边 ≤ maxGap_mil、伸出不超过 maxOverhang_mil。进线口朝哪边这里判不了（见 README）。
// 反向验证（第 3 级学到的）：线宽那一项同时报每根网络读到的段数和最细的一段，过孔那一项同时数整板的过孔，铜皮那一项同时在板上别处取点，证明读得到东西。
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
  segs.push({ net: l.getState_Net() || '', layer, w: l.getState_LineWidth(), x1: l.getState_StartX(), y1: l.getState_StartY(), x2: l.getState_EndX(), y2: l.getState_EndY(), arc: false });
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
out.requiredWidth_mil = {};
const segDist = (px, py, s) => { const dx = s.x2 - s.x1, dy = s.y2 - s.y1, L = dx * dx + dy * dy; let t = L ? ((px - s.x1) * dx + (py - s.y1) * dy) / L : 0; t = Math.max(0, Math.min(1, t)); return [Math.hypot(px - (s.x1 + t * dx), py - (s.y1 + t * dy)), t]; };
const padHalf = q => { const rot = ((Math.round(q.rot || 0) % 180) + 180) % 180; return rot === 90 ? [q.h / 2, q.w / 2] : [q.w / 2, q.h / 2]; };
const padLayerOk = (q, layer) => q.layer === 12 || q.layer === layer;
const nearPad = (x, y, q, m) => { const [hx, hy] = padHalf(q); const dx = Math.max(0, Math.abs(x - q.x) - hx), dy = Math.max(0, Math.abs(y - q.y) - hy); return Math.hypot(dx, dy) <= m; };
// 颈缩免判只给「电流就是从这颗器件进出」的那一小段：焊盘比要求的线宽窄、两端都在它 neckRadius_mil 以内、而且这段的电流不超过这颗器件自己进出的电流。
// 第一次跑看到的教训：电流只是路过一颗小电容的焊盘（6.3 A 从 0805 焊盘旁边 30 mil 的线过）也被当成颈缩免判了，这是放松了，改严。
let TERM = {};
const isNeck = (s, need, cur) => pads.some(q => q.net === s.net && Math.min(q.w, q.h) < need && cur <= (TERM[q.ref] || 0) + 1e-6 &&
  Math.hypot(s.x1 - q.x, s.y1 - q.y) <= W.neckRadius_mil && Math.hypot(s.x2 - q.x, s.y2 - q.y) <= W.neckRadius_mil);
// 一根网络的电阻网：返回 {segCur: [[线段, 电流]], unreached: [...负载]}
function solve(net, source, sinks) {
  const S = segs.filter(s => s.net === net); const V = vias.filter(v => v.net === net); const Q = pads.filter(q => q.net === net);
  const parent = []; const find = i => (parent[i] === i ? i : (parent[i] = find(parent[i]))); const uni = (i, j) => { parent[find(i)] = find(j); };
  const node = () => { parent.push(parent.length); return parent.length - 1; };
  const grp = {}; for (const q of Q) { if (grp[q.ref] === undefined) grp[q.ref] = node(); q.node = grp[q.ref]; }
  for (const v of V) v.node = node();
  const ends = S.map(s => [node(), node()]);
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
  // 端点落在同一层另一段的中间：把那一段在这一点切开
  const edges = [];
  S.forEach((s, m) => {
    const L = Math.hypot(s.x2 - s.x1, s.y2 - s.y1); const cut = [[0, ends[m][0]], [1, ends[m][1]]];
    S.forEach((o, n) => { if (n === m || o.layer !== s.layer) return; for (const [k, x, y] of [[0, o.x1, o.y1], [1, o.x2, o.y2]]) { const [d, t] = segDist(x, y, s); if (d <= s.w / 2 && t * L > s.w / 2 && (1 - t) * L > s.w / 2) cut.push([t, ends[n][k]]); } });
    cut.sort((u, v) => u[0] - v[0]);
    for (let k = 0; k + 1 < cut.length; k++) edges.push({ seg: s, a: cut[k][1], b: cut[k + 1][1], g: s.w / Math.max((cut[k + 1][0] - cut[k][0]) * L, 0.5) });
  });
  const E = edges.map(e => ({ ...e, a: find(e.a), b: find(e.b) }));
  const srcN = find(grp[source]);
  // 从源能走到的节点
  const adj = new Map(); for (const e of E) { if (e.a === e.b) continue; for (const [u, v] of [[e.a, e.b], [e.b, e.a]]) { if (!adj.has(u)) adj.set(u, []); adj.get(u).push(v); } }
  const seen = new Set([srcN]); const st = [srcN]; while (st.length) { const u = st.pop(); for (const v of adj.get(u) || []) if (!seen.has(v)) { seen.add(v); st.push(v); } }
  const inj = new Map(); const unreached = [];
  for (const [ref, i] of Object.entries(sinks)) { const n = grp[ref] === undefined ? null : find(grp[ref]); if (n === null || !seen.has(n)) { unreached.push(ref); continue; } inj.set(n, (inj.get(n) || 0) - i); }
  const idx = new Map(); for (const n of seen) if (n !== srcN) idx.set(n, idx.size);
  const N = idx.size; const A = Array.from({ length: N }, () => new Float64Array(N + 1));
  for (const e of E) { if (e.a === e.b || !seen.has(e.a)) continue; const ia = idx.get(e.a), ib = idx.get(e.b);
    if (ia !== undefined) { A[ia][ia] += e.g; if (ib !== undefined) A[ia][ib] -= e.g; } if (ib !== undefined) { A[ib][ib] += e.g; if (ia !== undefined) A[ib][ia] -= e.g; } }
  for (const [n, i] of inj) if (idx.has(n)) A[idx.get(n)][N] += i;
  for (let c = 0; c < N; c++) { let p = c; for (let r = c + 1; r < N; r++) if (Math.abs(A[r][c]) > Math.abs(A[p][c])) p = r; [A[c], A[p]] = [A[p], A[c]]; const d = A[c][c] || 1e-30;
    for (let r = 0; r < N; r++) { if (r === c || !A[r][c]) continue; const f = A[r][c] / d; for (let k = c; k <= N; k++) A[r][k] -= f * A[c][k]; } }
  const Vn = new Map([[srcN, 0]]); for (const [n, i] of idx) Vn.set(n, A[i][N] / (A[i][i] || 1e-30));
  const segCur = E.map(e => [e.seg, (e.a === e.b || !Vn.has(e.a) || !Vn.has(e.b)) ? 0 : Math.abs(e.g * (Vn.get(e.a) - Vn.get(e.b)))]);
  return { segCur, unreached, nodes: seen.size, edges: E.length, segments: S.length, vias: V.length, padGroups: Object.keys(grp), maxSink: Math.max(0, ...Object.values(sinks)) };
}
out.width = {}; let thinTotal = 0;
const judge = (net, r, label) => {
  const rows = []; let minW = 1e9, neckSkipped = 0, maxCur = 0;
  for (const [s, cur] of r.segCur) {
    maxCur = Math.max(maxCur, cur); const need = needW(cur);
    if (s.w < minW) minW = s.w;
    if (s.w < need - 0.01) {
      if (isNeck(s, need, cur)) { neckSkipped++; continue; }
      rows.push({ width: r2(s.w), need_mil: r2(need), current_A: r2(cur), from: [r2(s.x1), r2(s.y1)], to: [r2(s.x2), r2(s.y2)], layer: s.layer, len_mm: r2(Math.hypot(s.x2 - s.x1, s.y2 - s.y1) * MM) });
    }
  }
  rows.sort((u, v) => v.current_A - u.current_A);
  thinTotal += rows.length;
  out.width[net] = { label, segments: r.segments, pieces: r.segCur.length, vias: r.vias, nodes: r.nodes, minWidth_mil: r.segments ? r2(minW) : null, maxSegmentCurrent_A: r2(maxCur), neckSkipped, tooThin: rows.length, tooThinSample: rows.slice(0, 8) };
  if (!r.segments) P(`${net} 一段走线都没有读到`);
  if (r.unreached.length) P(`${net} 的负载 ${r.unreached.join('、')} 和源不在同一块铜上`);
  if (rows.length) P(`${net} 有 ${rows.length} 段比按分到的电流算的线宽细（不算颈缩），见 width.${net}`);
  // 反向自检：最大的那段电流不能比最大的负载还小，不然就是电流没读出来（源和负载被并成了一个点），检查会白白通过
  if (r.segments && maxCur < r.maxSink - 1e-6) P(`${net} 读到的最大分段电流 ${r2(maxCur)} A 比最大的负载 ${r2(r.maxSink)} A 还小，电流没读出来`);
};
for (const [net, cur] of Object.entries(W.netCurrent_A)) {
  out.requiredWidth_mil[net] = r2(needW(cur));
  const refs = [...new Set(pads.filter(q => q.net === net).map(q => q.ref))];
  if (refs.length !== 2) { P(`${net} 应该正好连两颗器件，读到 ${refs.join('、')}`); continue; }
  TERM = { [refs[0]]: cur, [refs[1]]: cur };
  judge(net, solve(net, refs[0], { [refs[1]]: cur }), `${refs[0]} 进、${refs[1]} 出 ${cur} A`);
}
{
  const net = W.vmNet; const total = Object.values(W.vmSinks_A).reduce((t, v) => t + v, 0);
  out.requiredWidth_mil[net + '（负载总和）'] = r2(needW(total));
  const src = [...new Set(W.vmSource.map(s => s.split('.')[0]))];
  if (src.length !== 1) P(`VM 的源 ${W.vmSource.join('、')} 应该是同一颗器件`);
  const sinks = {}; for (const [s, i] of Object.entries(W.vmSinks_A)) sinks[s.split('.')[0]] = (sinks[s.split('.')[0]] || 0) + i;
  TERM = { ...sinks, [src[0]]: total };
  const r = solve(net, src[0], sinks);
  judge(net, r, `${src[0]} 进，${Object.entries(sinks).map(([k, v]) => k + ' ' + v + ' A').join('、')} 出`);
  const byCur = {}; for (const [s, c] of r.segCur) { const k = (c < 0.05 ? '<0.05' : c < 1 ? '0.05-1' : c < 2.5 ? '1-2.5' : c < 4.5 ? '2.5-4.5' : '>=4.5') + ' A'; byCur[k] = byCur[k] || { pieces: 0, minWidth_mil: 1e9 }; byCur[k].pieces++; byCur[k].minWidth_mil = Math.min(byCur[k].minWidth_mil, r2(s.w)); }
  out.vmPiecesByCurrent = byCur;
  // 给人看：分到 0.5 A 以上的每一段（线宽、电流、要求、算不算颈缩）
  out.vmHeavyPieces = r.segCur.filter(([s, c]) => c >= 0.5).map(([s, c]) => ({ w: r2(s.w), A: r2(c), need: r2(needW(c)), neck: s.w < needW(c) - 0.01 && isNeck(s, needW(c), c), layer: s.layer,
    from: [r2(s.x1), r2(s.y1)], to: [r2(s.x2), r2(s.y2)] })).sort((u, v) => v.A - u.A);
}
// ---- 2. 散热过孔
{
  const T = a.thermal; const ep = padOf(T.ic + '.' + T.epPad)[0];
  if (!ep) P(`找不到 ${T.ic} 的散热焊盘 ${T.epPad}`);
  else {
    const rot = ((comps[T.ic].rot || 0) % 180 + 180) % 180;
    const [hw, hh] = rot === 90 ? [ep.h / 2, ep.w / 2] : [ep.w / 2, ep.h / 2];
    const [mx, my] = T.metalHalf_mil;
    const gv = vias.filter(v => v.net === T.net);
    const inEp = gv.filter(v => Math.abs(v.x - ep.x) <= hw && Math.abs(v.y - ep.y) <= hh);
    const inMetal = gv.filter(v => Math.abs(v.x - ep.x) <= mx && Math.abs(v.y - ep.y) <= my);
    out.thermal = { epCenter: [r2(ep.x), r2(ep.y)], epHalf_mil: [r2(hw), r2(hh)], metalHalf_mil: [mx, my], viasInEp: inEp.length, viasInMetal: inMetal.length,
      holes_mil: [...new Set(inMetal.map(v => r2(v.hole)))], allViasOnBoard: vias.length, gndViasOnBoard: gv.length };
    if (inEp.length < T.minViasInEp) P(`散热焊盘范围里的 ${T.net} 过孔 ${inEp.length} 个，少于 ${T.minViasInEp}`);
    if (inMetal.length < T.minViasInMetal) P(`TI 示例铜面范围里的 ${T.net} 过孔 ${inMetal.length} 个，少于 ${T.minViasInMetal}`);
    if (inMetal.some(v => v.hole < T.minHole_mil - 0.01)) P(`有散热过孔孔径小于 ${T.minHole_mil} mil`);
    T._vias = inMetal;
  }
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
if (a.thermal._vias) {
  const rows = a.thermal._vias.map(v => { const solid = inCopper(v.x, v.y, 2); const ed = edgeDist(v.x, v.y, 2); return { at: [r2(v.x), r2(v.y)], bottomSolid: solid, bottomEdge_mil: r2(ed), touches: solid || ed <= v.d / 2 + 0.5 }; });
  out.thermal.bottomCopper = { solid: rows.filter(q => q.bottomSolid).length, spokeOrEdge: rows.filter(q => !q.bottomSolid && q.touches).length, notTouching: rows.filter(q => !q.touches).length, sample: rows.slice(0, 4) };
  if (rows.some(q => !q.touches)) P(`有 ${rows.filter(q => !q.touches).length} 个散热过孔在底层碰不到 GND 铜`);
  // 反向验证：板上别处（四个角往里 100 mil）底层应该读得到铜
  const probe = [[ob.minX + 100, ob.minY + 100], [ob.maxX - 100, ob.minY + 100], [ob.minX + 100, ob.maxY - 100], [ob.maxX - 100, ob.maxY - 100]].map(([x, y]) => inCopper(x, y, 2));
  out.thermal.sanityCornersBottomCopper = probe;
  if (!probe.some(Boolean)) P('板子四个角的底层都读不到铜，铺铜读法有问题');
  delete a.thermal._vias;
}
out.pour = { pieces: poured.length, rings: rings.length, unknownTokens, coordScale: scale };
// ---- 3. 分区和回流
{
  const Z = a.zone; const [zx0, zy0, zx1, zy1] = Z.rect_mil; out.zone = { outside: [], inside: [] };
  for (const ref of Z.motorParts) { const bb = await bbox(ref); if (!(bb[0] >= zx0 - 0.5 && bb[2] <= zx1 + 0.5 && bb[1] >= zy0 - 0.5 && bb[3] <= zy1 + 0.5)) { out.zone.outside.push(ref); } }
  for (const ref of Z.mcuParts) { const bb = await bbox(ref); if (bb[2] > zx0 && bb[0] < zx1 && bb[3] > zy0 && bb[1] < zy1) out.zone.inside.push(ref); }
  if (out.zone.outside.length) P(`电机区的器件伸出了电机区：${out.zone.outside.join('、')}`);
  if (out.zone.inside.length) P(`单片机那几颗器件进了电机区：${out.zone.inside.join('、')}`);
  const to = center(Z.returnTo); const keep = []; for (const ref of Z.keepAway) keep.push([ref, await bbox(ref)]);
  const hitBox = (x1, y1, x2, y2, bb) => { for (let k = 0; k <= 200; k++) { const x = x1 + (x2 - x1) * k / 200, y = y1 + (y2 - y1) * k / 200; if (x >= bb[0] && x <= bb[2] && y >= bb[1] && y <= bb[3]) return true; } return false; };
  out.returnPaths_mm = {};
  for (const s of Z.returnPads) {
    const c = center(s); if (!c || !to) { P(`回流起点 ${s} 或终点 ${Z.returnTo} 读不到`); continue; }
    const len = Math.hypot(c[0] - to[0], c[1] - to[1]) * MM; out.returnPaths_mm[s] = r2(len);
    for (const [ref, bb] of keep) if (hitBox(c[0], c[1], to[0], to[1], bb)) P(`${s} 到 ${Z.returnTo} 的直线穿过 ${ref}`);
    if (len > Z.maxReturn_mm) P(`${s} 到 ${Z.returnTo} 直线 ${r2(len)} mm，超过 ${Z.maxReturn_mm} mm`);
  }
}
// ---- 4. 去耦距离
out.decouple_mm = {};
for (const d of a.decouple) {
  const pin = padOf(d.pin)[0]; if (!pin) { P(`读不到 ${d.pin}`); continue; }
  if (pin.net !== d.net) P(`${d.pin} 应该接 ${d.net}，读回 ${pin.net}`);
  const near = pads.filter(q => q.ref === d.part && q.net === d.net).map(q => Math.hypot(q.x - pin.x, q.y - pin.y) * MM);
  const m = near.length ? Math.min(...near) : null; out.decouple_mm[d.part + '→' + d.pin] = m === null ? '没有' : r2(m);
  if (m === null || m > d.max_mm) P(`${d.part} 离 ${d.pin}（${d.net}）${m === null ? '不在同一网络' : r2(m) + ' mm'}，判据 ≤ ${d.max_mm} mm`);
}
// ---- 5. 端子靠板边
{
  const E = a.edge; out.edge = {};
  for (const ref of E.parts) {
    const bb = await bbox(ref); const gap = { right: ob.maxX - bb[2], left: bb[0] - ob.minX, top: ob.maxY - bb[3], bottom: bb[1] - ob.minY }[E.edge];
    out.edge[ref] = { gap_mil: r2(gap), bbox: bb.map(r2) };
    if (gap > E.maxGap_mil) P(`${ref} 离 ${E.edge} 板边 ${r2(gap)} mil，超过 ${E.maxGap_mil} mil`);
    if (gap < -E.maxOverhang_mil) P(`${ref} 伸出 ${E.edge} 板边 ${r2(-gap)} mil，超过 ${E.maxOverhang_mil} mil`);
  }
  out.boardBBox = [r2(ob.minX), r2(ob.minY), r2(ob.maxX), r2(ob.maxY)];
}
out.tooThinSegments = thinTotal;
out.problemCount = out.problems.length;
out.pass = out.problems.length === 0;
return out;
