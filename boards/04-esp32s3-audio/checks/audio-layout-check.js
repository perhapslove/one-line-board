// 音频摆放核对（这块板特有，PCB 阶段）：读回板上的实际位置、走线和孔，查五件事。
// 1. 麦克风离功放、离喇叭插座够远：进音口中心到功放中心、到插座最近一只焊盘的距离都不小于 minMicToAmp_mm / minMicToConnector_mm；
//    功放输出线（SPK_P、SPK_N）上离进音口最近的一点也不小于 minSpkTrackToMic_mm。
// 2. 功放输出线够粗：SPK_P、SPK_N 的每一段线宽不小于 spkMinWidth_mil；唯一的例外是进出功放焊盘的那一小段（两端都在功放某个焊盘中心
//    spkNeckRadius_mm 以内），因为功放焊盘只有 0.25 mm 宽、间距 0.5 mm，粗线进不去。两根线都要真的布出来（至少一段）。
// 3. 进音孔开对了：进音口中心（麦克风第 micPortPad 号焊盘的平均位置）maxOffset_mil 以内正好有一个孔（板上自己开的独立焊盘孔，或封装自带的挖孔）；孔径在
//    [minDiameter_mil, maxDiameter_mil] 里；镀不镀铜和 hole.plated 一致；焊盘外形不比孔大（不镀铜的孔不该带铜环）。
// 4. 进音孔里没有铜：以孔心为圆心、孔半径 + noCopperRadiusExtra_mil 为半径的圆里，两面都没有铺出来的铜皮、没有走线、没有过孔、
//    没有别的焊盘。反向验证：同一套判断拿到功放中间的散热焊盘上必须读得出铜；麦克风自己的接地环每一段的中心离孔心要在 20–32 mil
//    （环的内外径 ø1.125 / ø1.625 mm，看 TDK 手册第 17 页），证明坐标没读偏。
// 5. 去耦电容离它服务的电源脚够近（同第 3 级的读法）。
// 判据里的数字开跑前写在 board.json 里，出处也写在那里；不看结果改。铺铜图形的读法照第 3 级 checks/sensor-placement-check.js（坐标 10 mil 一格那个坑）。
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const a = __CLI__.args; const r = v => Math.round(v * 100) / 100; const MM = 0.0254;
const comps = {}; const padsOf = {};
for (const c of await eda.pcb_PrimitiveComponent.getAll()) {
  const ref = c.getState_Designator(); const id = c.getState_PrimitiveId();
  comps[ref] = { x: c.getState_X(), y: c.getState_Y(), id };
  padsOf[ref] = (await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id)).map(q => ({ n: String(q.getState_PadNumber()), net: q.getState_Net(), x: q.getState_X(), y: q.getState_Y(), id: q.getState_PrimitiveId() }));
}
for (const ref of [a.mic, a.amp, a.connector, ...a.caps.flatMap(k => [k.cap, k.ref])]) if (!comps[ref]) throw new Error('PCB 上找不到器件 ' + ref);
const out = { problems: [] }; const P = s => out.problems.push(s);
const center = (ref, num) => { const ps = padsOf[ref].filter(q => q.n === String(num)); return ps.length ? [ps.reduce((s, q) => s + q.x, 0) / ps.length, ps.reduce((s, q) => s + q.y, 0) / ps.length] : null; };
const segDist = (px, py, x1, y1, x2, y2) => { const dx = x2 - x1, dy = y2 - y1, L = dx * dx + dy * dy; let t = L ? ((px - x1) * dx + (py - y1) * dy) / L : 0; t = Math.max(0, Math.min(1, t)); return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy)); };
const port = center(a.mic, a.micPortPad);
if (!port) throw new Error(`${a.mic} 上没有第 ${a.micPortPad} 号焊盘`);
out.micPort_mil = port.map(r);
// 1. 距离
const A = comps[a.amp];
out.micToAmp_mm = r(Math.hypot(port[0] - A.x, port[1] - A.y) * MM);
if (out.micToAmp_mm < a.minMicToAmp_mm) P(`麦克风进音口离功放中心 ${out.micToAmp_mm} mm，判据不小于 ${a.minMicToAmp_mm} mm`);
out.micToConnector_mm = r(Math.min(...padsOf[a.connector].map(q => Math.hypot(port[0] - q.x, port[1] - q.y))) * MM);
if (out.micToConnector_mm < a.minMicToConnector_mm) P(`麦克风进音口离喇叭插座最近的焊盘 ${out.micToConnector_mm} mm，判据不小于 ${a.minMicToConnector_mm} mm`);
// 2. 功放输出线
const lines = (await eda.pcb_PrimitiveLine.getAll()).filter(l => l.getState_Layer() === 1 || l.getState_Layer() === 2);
const ampPads = padsOf[a.amp]; const neck = a.spkNeckRadius_mm / MM;
const nearAmp = (x, y) => ampPads.some(q => Math.hypot(x - q.x, y - q.y) <= neck);
let spkMin = 1e9; const thin = []; let wide = 0; const perNet = {}; const widths = {};
for (const l of lines) {
  const net = l.getState_Net(); if (!a.spkNets.includes(net)) continue;
  const w = l.getState_LineWidth(); const x1 = l.getState_StartX(), y1 = l.getState_StartY(), x2 = l.getState_EndX(), y2 = l.getState_EndY();
  perNet[net] = (perNet[net] || 0) + 1; const wk = net + '@' + r(w); widths[wk] = (widths[wk] || 0) + 1;
  spkMin = Math.min(spkMin, segDist(port[0], port[1], x1, y1, x2, y2) - w / 2);
  if (w >= a.spkMinWidth_mil - 0.01) { wide++; continue; }
  if (nearAmp(x1, y1) && nearAmp(x2, y2)) continue;   // 进出功放焊盘的细段，允许
  thin.push({ net, width: r(w), from: [r(x1), r(y1)], to: [r(x2), r(y2)], len_mm: r(Math.hypot(x2 - x1, y2 - y1) * MM) });
}
let arcs = [];
try { arcs = (await eda.pcb_PrimitiveArc.getAll()).filter(q => a.spkNets.includes(q.getState_Net())); } catch (e) { out.arcReadError = String(e && e.message || e); }
for (const q of arcs) if (q.getState_LineWidth() < a.spkMinWidth_mil - 0.01) thin.push({ net: q.getState_Net(), width: r(q.getState_LineWidth()), arc: true });
out.spkSegmentsPerNet = perNet; out.spkWidths = widths; out.spkWideSegments = wide; out.spkArcs = arcs.length;
out.spkThinOutsideNeck = thin.length; out.spkThin = thin.slice(0, 10);
for (const n of a.spkNets) if (!perNet[n]) P(`功放输出线 ${n} 一段走线都没有读到`);
if (thin.length) P(`功放输出线有 ${thin.length} 段比 ${a.spkMinWidth_mil} mil 细，而且不在功放焊盘 ${a.spkNeckRadius_mm} mm 以内`);
out.spkTrackToMic_mm = r(spkMin * MM);
if (spkMin * MM < a.minSpkTrackToMic_mm) P(`功放输出线离麦克风进音口最近 ${out.spkTrackToMic_mm} mm，判据不小于 ${a.minSpkTrackToMic_mm} mm`);
// 3. 进音孔。孔有两种来源，两种都读：
//   ① 板上自己开的独立焊盘孔（board.json 的 pcb.holes）。pcb_PrimitivePad.getAll() 连器件焊盘也返回，所以先把器件焊盘按编号排除；
//   ② 封装里自带的挖孔：封装源码里画在多层（layerId 12）上的 FILL（DRC 里叫 Slot Region，导出时进不镀铜钻孔文件）。
//      PCB 接口拿不到封装内部的这种图元，所以读封装源码，按器件的位置和角度换算到板上；换算对不对，拿同一个封装的焊盘位置核一遍。
//   第一版只读了 ①，因为当时以为封装里没有孔（libfp 只报焊盘）。这是读法的修改，判据（孔径、偏移、镀不镀铜、孔里没铜）没动。
const H = a.hole; const compPadIds = new Set(Object.values(padsOf).flat().map(q => q.id));
const free = (await eda.pcb_PrimitivePad.getAll()).filter(q => !compPadIds.has(q.getState_PrimitiveId()));
const holes = free.filter(q => q.getState_Hole()).map(q => ({ kind: '独立焊盘孔', id: q.getState_PrimitiveId(), no: q.getState_PadNumber(), x: q.getState_X(), y: q.getState_Y(), hole: q.getState_Hole(), pad: q.getState_Pad(), plated: q.getState_Metallization() }));
{
  const mc = (await eda.pcb_PrimitiveComponent.getAll()).find(c => c.getState_Designator() === a.mic);
  const fp = mc.getState_Footprint(); out.micFootprint = fp && { name: fp.name, uuid: fp.uuid, libraryUuid: fp.libraryUuid };
  const src = fp ? await eda.lib_Footprint.getDocumentSource(fp.uuid, fp.libraryUuid) : '';
  const th = (mc.getState_Rotation() || 0) * Math.PI / 180; const cx0 = mc.getState_X(), cy0 = mc.getState_Y();
  const T = (x, y) => [cx0 + x * Math.cos(th) - y * Math.sin(th), cy0 + x * Math.sin(th) + y * Math.cos(th)];
  const fpPads = []; let k = 0;
  for (const line of String(src || '').split('\n')) {
    const head = line.split('||')[0]; if (!head.includes('"type":"FILL"') && !head.includes('"type":"PAD"')) continue;
    const body = JSON.parse(line.split('||')[1].replace(/\|$/, ''));
    if (head.includes('"type":"PAD"')) { fpPads.push(body); continue; }
    if (body.layerId !== 12) continue;
    const flat = Array.isArray(body.path[0]) ? body.path[0] : body.path;
    if (flat[0] !== 'CIRCLE') { holes.push({ kind: '封装自带挖孔（不是圆的，没法判孔径）', id: 'fp-cutout-' + (k++), x: NaN, y: NaN, hole: null, plated: false }); continue; }
    const [x, y] = T(flat[1], flat[2]);
    holes.push({ kind: '封装自带挖孔', id: 'fp-cutout-' + (k++), x, y, hole: ['ROUND', 2 * flat[3]], pad: null, plated: false });
  }
  // 换算自检：封装源码里第一个焊盘换算到板上的位置，和 PCB 上读回的同号焊盘对得上（差 1 mil 以内）
  const p0 = fpPads.find(q => q.num && padsOf[a.mic].some(z => z.n === String(q.num)));
  if (p0) {
    const [x, y] = T(p0.centerX, p0.centerY);
    const dd = Math.min(...padsOf[a.mic].filter(z => z.n === String(p0.num)).map(z => Math.hypot(z.x - x, z.y - y)));
    out.footprintTransformCheck_mil = r(dd);
    if (dd > 1) P(`封装源码换算到板上的焊盘位置和读回的差 ${r(dd)} mil，换算不对，不能据此判封装自带的孔`);
  } else if (src) P('封装源码里找不到能对上的焊盘，没法核对换算');
}
out.holesFound = holes.map(q => ({ kind: q.kind, no: q.no, x: r(q.x), y: r(q.y), hole: q.hole, plated: q.plated }));
const atPort = holes.filter(q => Math.hypot(q.x - port[0], q.y - port[1]) <= H.maxOffset_mil);
let hc = null, hr = 0;
if (atPort.length !== 1) P(`进音口 ${H.maxOffset_mil} mil 以内应该正好有 1 个孔，实际 ${atPort.length} 个`);
else {
  const h = atPort[0]; hc = [h.x, h.y];
  out.holeOffset_mil = r(Math.hypot(h.x - port[0], h.y - port[1]));
  const d = Array.isArray(h.hole) ? h.hole[1] : null; out.holeDiameter_mil = d === null ? null : r(d); hr = (d || 0) / 2;
  if (!Array.isArray(h.hole) || h.hole[0] !== 'ROUND') P(`进音孔不是圆孔：${JSON.stringify(h.hole)}`);
  if (!(d >= H.minDiameter_mil && d <= H.maxDiameter_mil)) P(`进音孔孔径 ${d} mil，判据 ${H.minDiameter_mil} 到 ${H.maxDiameter_mil} mil`);
  out.holeKind = h.kind;
  if (!!h.plated !== !!H.plated) P(`进音孔${h.plated ? '镀了铜' : '没镀铜'}，判据是${H.plated ? '镀铜' : '不镀铜'}`);
  const padW = Array.isArray(h.pad) ? Math.max(Number(h.pad[1]) || 0, Number(h.pad[2]) || 0) : 0;
  out.holePadSize_mil = r(padW);
  if (!H.plated && padW > d + 0.5) P(`进音孔是不镀铜的孔，但焊盘外形 ${padW} mil 比孔径 ${d} mil 大，会留一圈铜`);
}
// 4. 孔里的铜：同一个函数，先用在进音孔上（应该是 0），再用在功放散热焊盘中心（应该读得出铜，证明这套读法有效）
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
for (const q of poured) for (const f of q.getState_PourFills() || []) { let path = f.path; if (path && typeof path.getSource === 'function') path = path.getSource(); walk(path, q.getState_Layer()); }
const olIds = (await eda.pcb_PrimitivePolyline.getAll()).filter(q => q.getState_Layer() === 11).map(q => q.getState_PrimitiveId());
const ob = await eda.pcb_Primitive.getPrimitivesBBox(olIds);
let rminX = 1e9, rmaxX = -1e9, rminY = 1e9, rmaxY = -1e9;
for (const q of rings) for (const [x, y] of q.pts) { rminX = Math.min(rminX, x); rmaxX = Math.max(rmaxX, x); rminY = Math.min(rminY, y); rmaxY = Math.max(rmaxY, y); }
const rawScale = rings.length ? Math.max((ob.maxX - ob.minX) / (rmaxX - rminX), (ob.maxY - ob.minY) / (rmaxY - rminY)) : 0;
const scale = Math.round(rawScale); const scaleOk = scale >= 1 && Math.abs(rawScale - scale) / scale < 0.05;
if (scaleOk) for (const q of rings) q.pts = q.pts.map(([x, y]) => [x * scale, y * scale]);
const inside = (x, y, pts) => { let c = false; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [xi, yi] = pts[i], [xj, yj] = pts[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; };
const inCopper = (x, y, layer) => { let c = false; for (const q of rings) if (q.layer === layer && inside(x, y, q.pts)) c = !c; return c; };
const vias = (await eda.pcb_PrimitiveVia.getAll()).map(v => ({ x: v.getState_X(), y: v.getState_Y(), d: v.getState_Diameter(), net: v.getState_Net() }));
const padBox = {};
for (const [ref, ps] of Object.entries(padsOf)) for (const q of ps) { try { padBox[q.id] = await eda.pcb_Primitive.getPrimitivesBBox([q.id]); } catch (e) { padBox[q.id] = null; } }
const copperIn = (cx, cy, R, skipRef, skipFreeId) => {
  const hits = [];
  for (const l of lines) if (segDist(cx, cy, l.getState_StartX(), l.getState_StartY(), l.getState_EndX(), l.getState_EndY()) - l.getState_LineWidth() / 2 < R) hits.push({ type: l.getState_Layer() === 1 ? '顶层走线' : '底层走线', net: l.getState_Net() });
  for (const v of vias) if (Math.hypot(v.x - cx, v.y - cy) - v.d / 2 < R) hits.push({ type: '过孔', net: v.net });
  for (const [ref, ps] of Object.entries(padsOf)) {
    if (ref === skipRef) continue;
    for (const q of ps) { const bb = padBox[q.id]; if (!bb) continue; const dx = Math.max(bb.minX - cx, 0, cx - bb.maxX), dy = Math.max(bb.minY - cy, 0, cy - bb.maxY); if (Math.hypot(dx, dy) < R) hits.push({ type: '焊盘', ref, pad: q.n }); }
  }
  for (const q of free) { if (q.getState_PrimitiveId() === skipFreeId) continue; const pw = Array.isArray(q.getState_Pad()) ? (Number(q.getState_Pad()[1]) || 0) / 2 : 0; if (Math.hypot(q.getState_X() - cx, q.getState_Y() - cy) - pw < R) hits.push({ type: '别的独立焊盘', no: q.getState_PadNumber() }); }
  const N = 9; const pts = { top: 0, bottom: 0 }; let n = 0;
  for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
    const x = cx - R + 2 * R * (i + 0.5) / N, y = cy - R + 2 * R * (j + 0.5) / N; if (Math.hypot(x - cx, y - cy) > R) continue; n++;
    if (inCopper(x, y, 1)) pts.top++; if (inCopper(x, y, 2)) pts.bottom++;
  }
  if (pts.top || pts.bottom) hits.push({ type: '铺出来的铜皮', pointsInCopper: pts, samplePoints: n });
  return hits;
};
let sanity = { top: 0, bottom: 0 }; let sanityTotal = 0;
for (let i = 0; i < 25; i++) for (let j = 0; j < 25; j++) { const x = ob.minX + (ob.maxX - ob.minX) * (i + 0.5) / 25, y = ob.minY + (ob.maxY - ob.minY) * (j + 0.5) / 25; sanityTotal++; if (inCopper(x, y, 1)) sanity.top++; if (inCopper(x, y, 2)) sanity.bottom++; }
out.poured = { pieces: poured.length, rings: rings.length, unknownTokens, coordScale: scale, coordScaleRaw: Math.round(rawScale * 1000) / 1000, sanityPointsInCopperElsewhere: sanity, sanityPointsPerLayer: sanityTotal };
const pourOk = poured.length && rings.length && !unknownTokens && scaleOk && sanity.top >= sanityTotal / 4 && sanity.bottom >= sanityTotal / 4;
if (!pourOk) P('铜皮的形状没读明白（没有铺铜、有不认识的图形、坐标倍数对不上，或在板上别处读不到大片的铜），不能据此说进音孔里没有铜');
if (hc) {
  const R = hr + H.noCopperRadiusExtra_mil; out.noCopperRadius_mil = r(R);
  const hits = copperIn(hc[0], hc[1], R, a.mic, atPort[0].id);
  out.copperInHole = hits.length; out.copperInHoleHits = hits.slice(0, 10);
  if (hits.length) P(`进音孔（半径 ${r(R)} mil 的圆）里有 ${hits.length} 处铜`);
  // 反向验证一：功放中间的散热焊盘上，同一个函数应该读得出铜（散热焊盘本身，加上铺铜或接过去的线）
  const ep = padsOf[a.amp].reduce((m, q) => (padBox[q.id] && (!m || (padBox[q.id].maxX - padBox[q.id].minX) > (padBox[m.id].maxX - padBox[m.id].minX)) ? q : m), null);
  const ctl = ep ? copperIn(ep.x, ep.y, R, null, null) : [];
  out.controlHitsAtAmpPad = ctl.length; out.controlPad = ep && (a.amp + '.' + ep.n);
  if (!ctl.length) P('反向验证没过：同一套读法在功放散热焊盘上也读不到铜，说明这个检查没读明白，不能据此说进音孔里没有铜');
  // 反向验证二：麦克风自己的接地环，每一段的中心离孔心应该在 20–32 mil
  const ringD = padsOf[a.mic].filter(q => q.n === String(a.micPortPad)).map(q => r(Math.hypot(q.x - hc[0], q.y - hc[1])));
  out.micRingPieceDistance_mil = ringD;
  if (!ringD.length || ringD.some(d => d < 20 || d > 32)) P(`麦克风接地环各段中心离孔心 ${JSON.stringify(ringD)} mil，应该都在 20–32 mil，孔可能开偏了`);
}
// 5. 去耦电容
out.caps_mm = {};
for (const k of a.caps) {
  const target = padsOf[k.ref].find(q => q.n === String(k.pad));
  if (!target) { P(`${k.ref} 上没有第 ${k.pad} 号焊盘`); continue; }
  const same = padsOf[k.cap].filter(q => q.net && q.net === target.net);
  if (!same.length) { P(`${k.cap} 没有焊盘和 ${k.ref} 第 ${k.pad} 脚（${target.net}）在同一个网络上`); continue; }
  const d = Math.min(...same.map(q => Math.hypot(q.x - target.x, q.y - target.y))) * MM;
  out.caps_mm[`${k.cap}→${k.ref}.${k.pad}`] = r(d);
  if (d > k.max_mm) P(`${k.cap} 离 ${k.ref} 第 ${k.pad} 脚 ${r(d)} mm，判据是不大于 ${k.max_mm} mm`);
}
out.maxCapDistance_mm = Math.max(...Object.values(out.caps_mm));
out.regions = (await eda.pcb_PrimitiveRegion.getAll()).map(q => ({ layer: q.getState_Layer(), rules: q.getState_RuleType() }));
out.problemCount = out.problems.length;
out.pass = out.problems.length === 0;
return out;
