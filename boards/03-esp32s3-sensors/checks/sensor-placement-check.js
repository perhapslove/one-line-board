// 传感器摆放核对（这块板特有，PCB 阶段）：读回板上的实际位置，查三件事。
// 1. 温湿度传感器离发热件够远：到稳压芯片中心、到模组外形最近一条边的距离都不小于 minDistance_mm。
// 2. 去耦电容离它服务的电源脚够近：电容上和那只电源脚同一个网络的焊盘中心，到电源脚焊盘中心的距离不大于 max_mm。
// 3. 温湿度传感器正下方没有多余的铜：外形范围（noCopperZone）里，两面都没有铺出来的铜皮、没有过孔、底层没有走线、
//    没有别的器件的焊盘；顶层只允许接到它自己焊盘的走线。依据是奥松手册 4.5 6)：传感器底下不要走线、不要铺铜。
// 判据里的毫米数是设计时定的（官方资料只说「尽量近」「隔离热源」，没有给数字），开跑前就写在 board.json 里，不看结果改。
// --args {"tempSensor":"U3","heatSources":["U1"],"module":"U2","minDistance_mm":20,
//         "caps":[{"cap":"C6","ref":"U3","pad":"2","max_mm":5}, …]}
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const a = __CLI__.args; const r = v => Math.round(v * 100) / 100; const MM = 0.0254;
const comps = {}; const padsOf = {};
for (const c of await eda.pcb_PrimitiveComponent.getAll()) {
  const ref = c.getState_Designator(); const id = c.getState_PrimitiveId();
  const bb = await eda.pcb_Primitive.getPrimitivesBBox([id]);
  comps[ref] = { x: c.getState_X(), y: c.getState_Y(), bbox: bb };
  padsOf[ref] = (await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id)).map(q => ({ n: String(q.getState_PadNumber()), net: q.getState_Net(), x: q.getState_X(), y: q.getState_Y() }));
}
const need = [a.tempSensor, a.module, ...a.heatSources, ...a.caps.flatMap(k => [k.cap, k.ref])];
for (const ref of need) if (!comps[ref]) throw new Error('PCB 上找不到器件 ' + ref);
const out = { problems: [] };
const T = comps[a.tempSensor];
// 1. 离发热件的距离
out.distances_mm = {};
for (const h of a.heatSources) {
  const d = Math.hypot(T.x - comps[h].x, T.y - comps[h].y) * MM; out.distances_mm[a.tempSensor + '-' + h] = r(d);
  if (d < a.minDistance_mm) out.problems.push(`${a.tempSensor} 离 ${h} 只有 ${r(d)} mm，判据是不小于 ${a.minDistance_mm} mm`);
}
const mb = comps[a.module].bbox;
const dx = Math.max(mb.minX - T.x, 0, T.x - mb.maxX), dy = Math.max(mb.minY - T.y, 0, T.y - mb.maxY);
const dm = Math.hypot(dx, dy) * MM; out.distances_mm[a.tempSensor + '-' + a.module + '外形'] = r(dm);
if (dm < a.minDistance_mm) out.problems.push(`${a.tempSensor} 离模组 ${a.module} 的外形只有 ${r(dm)} mm，判据是不小于 ${a.minDistance_mm} mm`);
out.minDistanceToHeat_mm = Math.min(...Object.values(out.distances_mm));
// 2. 去耦电容
out.caps_mm = {};
for (const k of a.caps) {
  const target = padsOf[k.ref].find(q => q.n === String(k.pad));
  if (!target) { out.problems.push(`${k.ref} 上没有第 ${k.pad} 号焊盘`); continue; }
  const same = padsOf[k.cap].filter(q => q.net && q.net === target.net);   // 电容上和这只电源脚同一个网络的那个焊盘
  if (!same.length) { out.problems.push(`${k.cap} 没有焊盘和 ${k.ref} 第 ${k.pad} 脚（${target.net}）在同一个网络上`); continue; }
  const d = Math.min(...same.map(q => Math.hypot(q.x - target.x, q.y - target.y))) * MM;
  out.caps_mm[`${k.cap}→${k.ref}.${k.pad}`] = r(d);
  if (d > k.max_mm) out.problems.push(`${k.cap} 离 ${k.ref} 第 ${k.pad} 脚 ${r(d)} mm，判据是不大于 ${k.max_mm} mm`);
}
out.maxCapDistance_mm = Math.max(...Object.values(out.caps_mm));
// 3. 传感器正下方的铜
const z = { x0: T.bbox.minX, y0: T.bbox.minY, x1: T.bbox.maxX, y1: T.bbox.maxY };
out.noCopperZone_mil = Object.fromEntries(Object.entries(z).map(([k, v]) => [k, r(v)]));
const ownNets = new Set(padsOf[a.tempSensor].map(q => q.net).filter(Boolean));
const inZ = (x, y, m) => x > z.x0 - m && x < z.x1 + m && y > z.y0 - m && y < z.y1 + m;
// 线段和矩形有没有交：先看端点，再看线段和四条边
const segHit = (x1, y1, x2, y2, m) => {
  if (inZ(x1, y1, m) || inZ(x2, y2, m)) return true;
  const X0 = z.x0 - m, X1 = z.x1 + m, Y0 = z.y0 - m, Y1 = z.y1 + m;
  const cross = (ax, ay, bx, by, cx, cy, ex, ey) => { const d = (bx - ax) * (ey - cy) - (by - ay) * (ex - cx); if (!d) return false; const t = ((cx - ax) * (ey - cy) - (cy - ay) * (ex - cx)) / d, u = ((cx - ax) * (by - ay) - (cy - ay) * (bx - ax)) / d; return t >= 0 && t <= 1 && u >= 0 && u <= 1; };
  return cross(x1, y1, x2, y2, X0, Y0, X1, Y0) || cross(x1, y1, x2, y2, X1, Y0, X1, Y1) || cross(x1, y1, x2, y2, X1, Y1, X0, Y1) || cross(x1, y1, x2, y2, X0, Y1, X0, Y0);
};
const hits = [];
for (const l of await eda.pcb_PrimitiveLine.getAll()) {
  const layer = l.getState_Layer(); if (layer !== 1 && layer !== 2) continue;
  if (!segHit(l.getState_StartX(), l.getState_StartY(), l.getState_EndX(), l.getState_EndY(), l.getState_LineWidth() / 2)) continue;
  if (layer === 2) hits.push({ type: '底层走线', net: l.getState_Net() });
  else if (!ownNets.has(l.getState_Net())) hits.push({ type: '顶层走线（不是接到传感器自己焊盘的）', net: l.getState_Net() });
}
for (const v of await eda.pcb_PrimitiveVia.getAll()) if (inZ(v.getState_X(), v.getState_Y(), v.getState_Diameter() / 2)) hits.push({ type: '过孔', net: v.getState_Net() });
for (const [ref, pads] of Object.entries(padsOf)) if (ref !== a.tempSensor) for (const q of pads) if (inZ(q.x, q.y, 0)) hits.push({ type: '别的器件的焊盘', ref, pad: q.n });
// 铺出来的铜皮：把每一片铜的外轮廓和挖空都取出来，在禁区里撒一张网格的点，逐点判断是不是落在铜里（奇偶规则）
const rings = []; let unknownTokens = 0; const poured = await eda.pcb_PrimitivePoured.getAll();
const walk = (path, layer) => {
  if (!Array.isArray(path)) return;
  if (path.length && Array.isArray(path[0])) { for (const sub of path) walk(sub, layer); return; }
  const pts = []; let i = 0;
  while (i < path.length) {
    const t = path[i];
    if (typeof t === 'number') { pts.push([t, path[i + 1]]); i += 2; }
    else if (t === 'L') i += 1;
    else if (t === 'ARC' || t === 'CARC') { pts.push([path[i + 2], path[i + 3]]); i += 4; }   // 圆弧只取终点（铜皮边缘的小圆角，对「禁区里有没有铜」影响不到）
    else if (t === 'R') { const [x, y, w, h] = [path[i + 1], path[i + 2], path[i + 3], path[i + 4]]; pts.push([x, y], [x + w, y], [x + w, y - h], [x, y - h]); i = path.length; }
    else if (t === 'CIRCLE') { const [cx, cy, rad] = [path[i + 1], path[i + 2], path[i + 3]]; for (let k = 0; k < 16; k++) pts.push([cx + rad * Math.cos(k * Math.PI / 8), cy + rad * Math.sin(k * Math.PI / 8)]); i = path.length; }
    else { unknownTokens++; i += 1; }
  }
  if (pts.length >= 3) rings.push({ layer, pts });
};
let fills = 0;
for (const q of poured) {
  const layer = q.getState_Layer();
  for (const f of q.getState_PourFills() || []) {
    fills++;
    let path = f.path;
    if (path && typeof path.getSource === 'function') path = path.getSource();
    walk(path, layer);
  }
}
// 铜皮图形的坐标单位和别的接口不一样：实测是 10 mil 一格（1320 mil 宽的板，铜皮外轮廓读回来是 1.41 到 130.59）。
// 不把倍数写死：拿全部铜皮的外接范围和板框比，算出倍数；算出来不是整数倍、或换算后板上别处读不到大片的铜，就判「没读明白」。
const ol0 = (await eda.pcb_PrimitivePolyline.getAll()).filter(q => q.getState_Layer() === 11).map(q => q.getState_PrimitiveId());
const ob0 = await eda.pcb_Primitive.getPrimitivesBBox(ol0);
let rminX = 1e9, rmaxX = -1e9, rminY = 1e9, rmaxY = -1e9;
for (const q of rings) for (const [x, y] of q.pts) { rminX = Math.min(rminX, x); rmaxX = Math.max(rmaxX, x); rminY = Math.min(rminY, y); rmaxY = Math.max(rmaxY, y); }
const rawScale = rings.length ? Math.max((ob0.maxX - ob0.minX) / (rmaxX - rminX), (ob0.maxY - ob0.minY) / (rmaxY - rminY)) : 0;
const scale = Math.round(rawScale);
const scaleOk = scale >= 1 && Math.abs(rawScale - scale) / scale < 0.05;
if (scaleOk) for (const q of rings) q.pts = q.pts.map(([x, y]) => [x * scale, y * scale]);
const inside = (x, y, pts) => { let c = false; for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [xi, yi] = pts[i], [xj, yj] = pts[j]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; };
const N = 13; let copperPoints = 0; const byLayer = {};
for (const layer of [1, 2]) {
  const rs = rings.filter(q => q.layer === layer); let n = 0;
  for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
    const x = z.x0 + (z.x1 - z.x0) * (i + 0.5) / N, y = z.y0 + (z.y1 - z.y0) * (j + 0.5) / N;
    let c = false; for (const q of rs) if (inside(x, y, q.pts)) c = !c;
    if (c) n++;
  }
  byLayer[layer === 1 ? 'top' : 'bottom'] = n; copperPoints += n;
}
out.poured = { pieces: poured.length, fills, rings: rings.length, unknownTokens, coordScale: scale, coordScaleRaw: Math.round(rawScale * 1000) / 1000, samplePointsPerLayer: N * N, pointsInCopper: byLayer };
// 自检：同一套判断拿板子上一个「肯定有铜」的点试一下（两面都应该至少有一处落在铜里），防止解析错了却报「没有铜」
const ob = ob0;
let sanity = { top: 0, bottom: 0 }; let sanityTotal = 0;
for (const layer of [1, 2]) {
  const rs = rings.filter(q => q.layer === layer);
  for (let i = 0; i < 25; i++) for (let j = 0; j < 25; j++) {
    const x = ob.minX + (ob.maxX - ob.minX) * (i + 0.5) / 25, y = ob.minY + (ob.maxY - ob.minY) * (j + 0.5) / 25;
    if (inZ(x, y, 0)) continue;
    if (layer === 1) sanityTotal++;
    let c = false; for (const q of rs) if (inside(x, y, q.pts)) c = !c;
    if (c) sanity[layer === 1 ? 'top' : 'bottom']++;
  }
}
out.poured.sanityPointsInCopperElsewhere = sanity; out.poured.sanityPointsPerLayer = sanityTotal;
if (copperPoints) hits.push({ type: '铺出来的铜皮', pointsInCopper: byLayer });
// 两面都是整板铺地，板上别处应该有大片的铜：每一面至少四分之一的撒点落在铜里才算读对了
const sanityOk = sanity.top >= sanityTotal / 4 && sanity.bottom >= sanityTotal / 4;
if (!poured.length || !rings.length || unknownTokens || !scaleOk || !sanityOk) out.problems.push('铜皮的形状没读明白（没有铺铜、有不认识的图形、坐标倍数对不上，或在板上别处读不到大片的铜），不能据此说传感器下面没有铜');
out.copperUnderSensor = hits.length; out.hits = hits.slice(0, 20);
if (hits.length) out.problems.push(`${a.tempSensor} 正下方有 ${hits.length} 处不该有的铜`);
out.regions = (await eda.pcb_PrimitiveRegion.getAll()).map(q => ({ name: q.getState_RegionName(), layer: q.getState_Layer(), rules: q.getState_RuleType() }));
out.problemCount = out.problems.length;
out.pass = out.problems.length === 0;
return out;
