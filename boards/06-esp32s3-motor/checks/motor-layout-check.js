// 电机驱动板的 PCB 检查（这块板特有，PCB 阶段）：从编辑器读回走线、过孔、焊盘、铺出来的铜，判五件事。判据都在 board.json 的 args 里，跑之前写定。
// 1. 大电流线够粗（args.width）：按 IPC-2221 外层公式 I = k × ΔT^0.44 × A^0.725（A 是截面积 mil²）由电流反算最小线宽，逐段比。
//    每段线要扛的电流这样定：
//    - netCurrent_A 里的网络（两头各一个器件的网络：电机输出、采样、VM_IN）整根网络都按这个电流。
//    - VM 网络有一个源（Q1 的源极）、好几个负载（驱动芯片、两个舵机插座、指示灯）。把这根网络的铜（线段、过孔、焊盘）连成图：
//      是一棵树时，每段线的电流 = 它下游所有负载电流之和；图里有环（走线绕成圈）时没法分，整根网络都按负载总和算（更严）。
//    颈缩：线段两端都在某只焊盘中心 neckRadius_mil 以内，而且那只焊盘本身比要求的线宽还窄（粗线根本进不去），这一小段不判。
//    铜有没连上的孤岛、负载焊盘不在这棵树上，都算问题。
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
    let w = 30, h = 30, rot = 0;
    try { const s = q.getState_Pad(); if (Array.isArray(s)) { w = Number(s[1]) || w; h = Number(s[2]) || w; } rot = q.getState_Rotation() || 0; } catch (e) {}
    pads.push({ ref, num: String(q.getState_PadNumber()), net: q.getState_Net() || '', x: q.getState_X(), y: q.getState_Y(), w, h, rot });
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
const inPad = (x, y, q) => Math.hypot(x - q.x, y - q.y) <= Math.max(q.w, q.h) / 2 + 0.5;
const isNeck = (s, need) => pads.some(q => q.net === s.net && Math.min(q.w, q.h) < need &&
  Math.hypot(s.x1 - q.x, s.y1 - q.y) <= W.neckRadius_mil && Math.hypot(s.x2 - q.x, s.y2 - q.y) <= W.neckRadius_mil);
// 把一根网络的铜连成图，返回 {nodes, edges}：节点 = 焊盘（同一器件同网络的几只焊盘合成一个）、过孔、线段端点；边 = 线段（在别的线段端点落在它中间时切开）
function graph(net) {
  const S = segs.filter(s => s.net === net); const V = vias.filter(v => v.net === net); const Q = pads.filter(q => q.net === net);
  const parent = []; const find = i => (parent[i] === i ? i : (parent[i] = find(parent[i]))); const uni = (i, j) => { parent[find(i)] = find(j); };
  const pts = []; const add = (x, y, kind, tag) => { pts.push({ x, y, kind, tag }); parent.push(pts.length - 1); return pts.length - 1; };
  const padNode = {}; for (const q of Q) { const k = q.ref + '.' + q.num; const i = add(q.x, q.y, 'pad', k); const g = q.ref; if (padNode[g] !== undefined) uni(i, padNode[g]); else padNode[g] = i; q.node = i; }
  for (const v of V) v.node = add(v.x, v.y, 'via', 'via');
  const ends = S.map(s => [add(s.x1, s.y1, 'end'), add(s.x2, s.y2, 'end')]);
  // 端点和焊盘、过孔、别的端点重合就并成一个节点
  for (const [i, j] of ends) for (const e of [i, j]) {
    const pt = pts[e];
    for (const q of Q) if (inPad(pt.x, pt.y, q)) uni(e, q.node);
    for (const v of V) if (Math.hypot(pt.x - v.x, pt.y - v.y) <= v.d / 2 + 0.5) uni(e, v.node);
  }
  for (let m = 0; m < ends.length; m++) for (let n = m + 1; n < ends.length; n++) for (const e of ends[m]) for (const f of ends[n]) if (Math.hypot(pts[e].x - pts[f].x, pts[e].y - pts[f].y) <= 0.5) uni(e, f);
  // 线段切开：别的端点落在这一段中间（离中线 ≤ 0.5 mil）
  const edges = [];
  S.forEach((s, m) => {
    const cut = [[0, ends[m][0]], [1, ends[m][1]]];
    ends.forEach((pair, n) => { if (n === m) return; for (const e of pair) { const [d, t] = segDist(pts[e].x, pts[e].y, s); if (d <= 0.5 && t > 1e-6 && t < 1 - 1e-6) cut.push([t, e]); } });
    cut.sort((u, v) => u[0] - v[0]);
    for (let k = 0; k + 1 < cut.length; k++) edges.push({ seg: s, a: cut[k][1], b: cut[k + 1][1] });
  });
  // 两面的线经过孔相连已经并了；落在同一焊盘上的两面线也并了（通孔焊盘两面都有铜，贴片焊盘只在顶层，底层的线不会落在贴片焊盘里）
  const E = edges.map(e => ({ ...e, a: find(e.a), b: find(e.b) })).filter(e => e.a !== e.b);
  const nodes = new Set(); for (const q of Q) nodes.add(find(q.node)); for (const v of V) nodes.add(find(v.node)); for (const e of E) { nodes.add(e.a); nodes.add(e.b); }
  return { find, Q, nodes, E, segCount: S.length, viaCount: V.length };
}
out.width = {}; let thinTotal = 0;
const judge = (net, segCur, mode) => {
  const rows = []; let minW = 1e9, minNeed = 0, neckSkipped = 0;
  for (const [s, cur] of segCur) {
    const need = needW(cur);
    if (s.w < need - 0.01) {
      if (isNeck(s, need)) { neckSkipped++; continue; }
      rows.push({ width: r2(s.w), need_mil: r2(need), current_A: r2(cur), from: [r2(s.x1), r2(s.y1)], to: [r2(s.x2), r2(s.y2)], layer: s.layer, len_mm: r2(Math.hypot(s.x2 - s.x1, s.y2 - s.y1) * MM) });
    }
    if (s.w < minW) { minW = s.w; minNeed = need; }
  }
  thinTotal += rows.length;
  out.width[net] = { mode, segments: segCur.length, minWidth_mil: segCur.length ? r2(minW) : null, needAtThinnest_mil: r2(minNeed), neckSkipped, tooThin: rows.length, tooThinSample: rows.slice(0, 6) };
  if (!segCur.length) P(`${net} 一段走线都没有读到`);
  if (rows.length) P(`${net} 有 ${rows.length} 段比按电流算的线宽细（不算颈缩），最细的一段见 width.${net}`);
};
for (const [net, cur] of Object.entries(W.netCurrent_A)) {
  out.requiredWidth_mil[net] = r2(needW(cur));
  judge(net, segs.filter(s => s.net === net).map(s => [s, cur]), '整根网络同一个电流');
}
// VM：按树分电流
{
  const net = W.vmNet; const g = graph(net); const total = Object.values(W.vmSinks_A).reduce((t, v) => t + v, 0);
  out.requiredWidth_mil[net + '（负载总和）'] = r2(needW(total));
  const adj = new Map(); for (const n of g.nodes) adj.set(n, []);
  g.E.forEach((e, k) => { adj.get(e.a).push([e.b, k]); adj.get(e.b).push([e.a, k]); });
  const srcNodes = new Set(W.vmSource.map(s => { const q = g.Q.find(z => z.ref + '.' + z.num === s); return q ? g.find(q.node) : null; }).filter(v => v !== null));
  if (srcNodes.size !== 1) P(`VM 的源 ${W.vmSource.join('、')} 在铜上不是同一个节点（读到 ${srcNodes.size} 个）`);
  const root = [...srcNodes][0];
  const sinkAt = new Map(); const sinkMissing = [];
  for (const [s, i] of Object.entries(W.vmSinks_A)) { const q = g.Q.find(z => z.ref + '.' + z.num === s); if (!q) { sinkMissing.push(s); continue; } const n = g.find(q.node); sinkAt.set(n, (sinkAt.get(n) || 0) + i); }
  if (sinkMissing.length) P(`VM 的负载焊盘读不到：${sinkMissing.join('、')}`);
  // 从源出发走一遍：看连没连上、有没有环
  const seen = new Map([[root, null]]); const order = [root]; let cycle = false;
  for (let i = 0; i < order.length; i++) { const u = order[i]; for (const [v, k] of adj.get(u) || []) { if (k === seen.get(u)) continue; if (seen.has(v)) { cycle = true; continue; } seen.set(v, k); order.push(v); } }
  const unreached = [...g.nodes].filter(n => !seen.has(n));
  const sinkUnreached = [...sinkAt.keys()].filter(n => !seen.has(n));
  if (sinkUnreached.length) P(`VM 有 ${sinkUnreached.length} 个负载和源不在同一块铜上（没连上）`);
  let segCur;
  if (cycle) {
    segCur = g.E.map(e => [e.seg, total]);
  } else {
    const sub = new Map(); for (let i = order.length - 1; i >= 0; i--) { const u = order[i]; let t = sinkAt.get(u) || 0; for (const [v, k] of adj.get(u) || []) if (seen.get(v) === k && v !== root) t += sub.get(v) || 0; sub.set(u, t); }
    const edgeCur = new Map(); for (const [v, k] of seen) if (k !== null) edgeCur.set(k, sub.get(v) || 0);
    // 同一根原始线段被切成几截时，每截分别判
    segCur = g.E.map((e, k) => [e.seg, edgeCur.has(k) ? edgeCur.get(k) : 0]);
  }
  out.vmGraph = { nodes: g.nodes.size, edges: g.E.length, segments: g.segCount, vias: g.viaCount, loop: cycle, unreachedNodes: unreached.length, sinks: W.vmSinks_A, total_A: r2(total) };
  judge(net, segCur, cycle ? '有环，整根按负载总和' : '树，按下游负载');
  // 每段电流的分布（给人看：最粗那几段是不是走的大电流）
  const byCur = {}; for (const [s, c] of segCur) { const k = r2(c) + ' A'; byCur[k] = byCur[k] || { n: 0, minW: 1e9 }; byCur[k].n++; byCur[k].minW = Math.min(byCur[k].minW, r2(s.w)); }
  out.vmSegmentsByCurrent = byCur;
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
