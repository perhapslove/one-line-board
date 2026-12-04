// 摄像头摆放检查（这块板特有，PCB 阶段）：从编辑器读回，判三件事。判据都在 board.json 的 args 里，跑之前写定。
// 1. 排线座靠板边、开口朝外：开口方向 = 从 24 只信号焊盘的中心指向两只固定脚焊盘的中心（钜硕图纸：固定脚在开口一侧）；
//    找和这个方向最一致的那条板边，夹角 ≤ maxAngle_deg；排线座外形范围在这个方向上的最外沿离那条板边 ≤ maxEdgeGap_mil、最多伸出 maxOverhang_mil。
//    外形范围（getPrimitivesBBox）包含封装的丝印外框，不一定就是塑料外壳的前沿——这是近似，写在记录里。
// 2. 三路电的去耦：排线座每只电源脚（supplyPins），同一网络上最近的一颗电容（位号 C 开头）的焊盘中心，离这只脚的焊盘中心 ≤ maxCapDistance_mm。
// 3. PCLK、XCLK（shortNets）：这根网络上所有走线段的长度加起来 ≤ maxShortNetLength_mm，而且整根网络只有两只焊盘（模组一只、排线座一只，没有支线）。
// 反向验证（第 3 级学到的：数出来小才算过的，要在「应该大」的地方也量一下）：同一个量长度的函数，量 USB_DP 和 CAM_SIOD 两根长线，读数应该明显大于 0。
// --args 见 board.json 的 camera-layout
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const a = __CLI__.args; const MM = 0.0254; const r = v => Math.round(v * 100) / 100;
const out = { problems: [] };
const P = s => out.problems.push(s);
const comps = await eda.pcb_PrimitiveComponent.getAll();
const padsOf = async c => (await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId()))
  .map(q => ({ num: String(q.getState_PadNumber()), net: q.getState_Net() || '', x: q.getState_X(), y: q.getState_Y() }));
const allPads = [];
for (const c of comps) for (const q of await padsOf(c)) allPads.push({ ref: c.getState_Designator(), ...q });
const conn = comps.find(c => c.getState_Designator() === a.conn);
if (!conn) throw new Error('找不到排线座 ' + a.conn);
const cp = allPads.filter(q => q.ref === a.conn);
const sig = cp.filter(q => Number(q.num) >= 1 && Number(q.num) <= a.signalPads);
const nails = cp.filter(q => a.nailPads.includes(q.num));
const avg = (arr, k) => arr.reduce((s, q) => s + q[k], 0) / arr.length;
const S = [avg(sig, 'x'), avg(sig, 'y')], N = [avg(nails, 'x'), avg(nails, 'y')];
const L = Math.hypot(N[0] - S[0], N[1] - S[1]); const d = [(N[0] - S[0]) / L, (N[1] - S[1]) / L];
out.connRotation = conn.getState_Rotation(); out.openingDir = [r(d[0]), r(d[1])];
const outl = (await eda.pcb_PrimitivePolyline.getAll()).filter(q => q.getState_Layer() === 11).map(q => q.getState_PrimitiveId());
const ob = await eda.pcb_Primitive.getPrimitivesBBox(outl);
const bb = await eda.pcb_Primitive.getPrimitivesBBox([conn.getState_PrimitiveId()]);
out.boardOutline_mil = [r(ob.minX), r(ob.minY), r(ob.maxX), r(ob.maxY)]; out.connBBox_mil = [r(bb.minX), r(bb.minY), r(bb.maxX), r(bb.maxY)];
const edges = [
  { edge: 'left', n: [-1, 0], gap: bb.minX - ob.minX }, { edge: 'right', n: [1, 0], gap: ob.maxX - bb.maxX },
  { edge: 'bottom', n: [0, -1], gap: bb.minY - ob.minY }, { edge: 'top', n: [0, 1], gap: ob.maxY - bb.maxY }];
for (const e of edges) e.dot = d[0] * e.n[0] + d[1] * e.n[1];
const best = edges.reduce((m, e) => (e.dot > m.dot ? e : m));
out.edge = best.edge; out.edgeGap_mil = r(best.gap);
out.openingAngle_deg = r(Math.acos(Math.max(-1, Math.min(1, best.dot))) * 180 / Math.PI);
// 第 1 脚在哪一头（给人看：开口朝左时第 1 脚应该在上，见 README）
const p1 = sig.find(q => q.num === '1'), p24 = sig.find(q => q.num === String(a.signalPads));
out.pin1_mil = [r(p1.x), r(p1.y)]; out.pinLast_mil = [r(p24.x), r(p24.y)];
if (out.openingAngle_deg > a.maxAngle_deg) P(`排线座开口方向和最近的板边（${best.edge}）夹角 ${out.openingAngle_deg}°，超过 ${a.maxAngle_deg}°`);
if (best.gap > a.maxEdgeGap_mil) P(`排线座前沿离 ${best.edge} 板边 ${r(best.gap)} mil，超过 ${a.maxEdgeGap_mil} mil（没靠边）`);
if (best.gap < -a.maxOverhang_mil) P(`排线座伸出 ${best.edge} 板边 ${r(-best.gap)} mil，超过 ${a.maxOverhang_mil} mil`);
// 开口那一面前面不能有别的器件（在排线座和板边之间）
const front = [];
for (const c of comps) {
  const ref = c.getState_Designator(); if (ref === a.conn) continue;
  const cb = await eda.pcb_Primitive.getPrimitivesBBox([c.getState_PrimitiveId()]);
  const overlapY = cb.minY < bb.maxY && cb.maxY > bb.minY, overlapX = cb.minX < bb.maxX && cb.maxX > bb.minX;
  if ((best.edge === 'left' && overlapY && cb.maxX <= bb.minX + 1) || (best.edge === 'right' && overlapY && cb.minX >= bb.maxX - 1) ||
      (best.edge === 'bottom' && overlapX && cb.maxY <= bb.minY + 1) || (best.edge === 'top' && overlapX && cb.minY >= bb.maxY - 1)) front.push(ref);
}
out.partsInFrontOfOpening = front;
if (front.length) P(`排线座开口前面（它和板边之间）有器件：${front.join('、')}`);
// 2. 去耦
out.capDistance_mm = {};
for (const s of a.supplyPins) {
  const pad = cp.find(q => q.num === s.pin);
  if (!pad || pad.net !== s.net) { P(`${a.conn}.${s.pin} 应该接 ${s.net}，读回 ${pad && pad.net}`); continue; }
  const caps = allPads.filter(q => q.ref.startsWith('C') && q.net === s.net).map(q => ({ ref: q.ref, mm: Math.hypot(q.x - pad.x, q.y - pad.y) * MM }));
  caps.sort((u, v) => u.mm - v.mm);
  out.capDistance_mm[s.net] = caps.length ? `${caps[0].ref} ${r(caps[0].mm)}` : '没有';
  if (!caps.length || caps[0].mm > a.maxCapDistance_mm) P(`${s.net}（${a.conn}.${s.pin}）最近的去耦电容 ${caps.length ? caps[0].ref + ' ' + r(caps[0].mm) + ' mm' : '没有'}，超过 ${a.maxCapDistance_mm} mm`);
}
// 3. 走线长度
const lines = await eda.pcb_PrimitiveLine.getAll();
const vias = await eda.pcb_PrimitiveVia.getAll();
const lengthOf = net => lines.filter(l => l.getState_Net() === net && [1, 2].includes(l.getState_Layer()))
  .reduce((s, l) => s + Math.hypot(l.getState_EndX() - l.getState_StartX(), l.getState_EndY() - l.getState_StartY()), 0) * MM;
out.netLength_mm = {}; out.netPads = {}; out.netVias = {};
for (const net of a.shortNets) {
  const len = lengthOf(net); const pads = allPads.filter(q => q.net === net).map(q => q.ref + '.' + q.num);
  out.netLength_mm[net] = r(len); out.netPads[net] = pads; out.netVias[net] = vias.filter(v => v.getState_Net() === net).length;
  if (len > a.maxShortNetLength_mm) P(`${net} 走线总长 ${r(len)} mm，超过 ${a.maxShortNetLength_mm} mm`);
  if (len <= 0) P(`${net} 读到的走线长度是 0，没布线或读法有问题`);
  if (pads.length !== 2) P(`${net} 接了 ${pads.length} 只焊盘（${pads.join('、')}），应该只有模组和排线座两只`);
}
out.referenceLength_mm = { USB_DP: r(lengthOf('USB_DP')), CAM_SIOD: r(lengthOf('CAM_SIOD')) };
out.problemCount = out.problems.length;
out.pass = out.problems.length === 0;
return out;
