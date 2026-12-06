// PCB 布局：按布局表把每颗器件挪到位（坐标、角度），画板框；然后读回每颗器件的外形范围和焊盘位置做核对。
// --args {"place":{"U1":[x,y,角度], …}, "board":[x0,y0,x1,y1], "drawOutline":true, "reset":true, "keepouts":[…]}   单位 mil
// reset=true：先删掉 PCB 上已有的走线、过孔、铺铜和旧板框（改了布局重来时用），不动器件。所以这一步可以重复跑。
// keepouts（可选）：禁止区域。每项 {"name":"…","layer":"top"|"bottom","rules":["no-pour","no-wire",…],
//   "ref":"U3","margin_mil":30}（围着某颗器件的外形范围再外扩一圈）或 {"rect_mil":[x0,y0,x1,y1]}（直接给矩形）。
//   每次跑这一步都先把 PCB 上已有的禁止区域全部删掉，再按表重建（和 reset 清走线、铺铜是一个意思：这一步之后板上只有表里写的东西）。
//   踩过的坑：本想只删名字以 olb: 开头的。实测区域建出来时名字读得到，之后用 getAll 再读，名字是空的，按名字认不出自己建的，
//   结果每重跑一次就多叠一份（03 板跑了 5 次，叠了 10 块）。所以改成全删。封装自带的区域不在 getAll 的返回里，不受影响。
//   第三种写法（04 板加的）：{"pad":"U3.3","half_mil":14}，以那只焊盘的中心为中心的正方形。
// holes（可选，04 板加的）：板上自己开的孔，见下面「板上自己开的孔」。
// texts（可选，07 板加的）：丝印文字，见文件末尾「丝印文字」。
const p = await eda.dmt_Project.getCurrentProjectInfo();
if (!p) throw new Error('没有当前工程');
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const { place, board, drawOutline, reset, keepouts } = __CLI__.args;
const r = v => Math.round(v * 10) / 10; const out = { moved: 0, missing: [], notOnPcb: [], list: [] };
if (reset) {
  const cleared = {};
  for (const [k, api] of [['lines', eda.pcb_PrimitiveLine], ['vias', eda.pcb_PrimitiveVia], ['pours', eda.pcb_PrimitivePour]]) {
    const ids = await api.getAllPrimitiveId(); cleared[k] = ids.length; if (ids.length) await api.delete(ids);
  }
  const outl = (await eda.pcb_PrimitivePolyline.getAll()).filter(q => q.getState_Layer() === 11).map(q => q.getState_PrimitiveId());
  cleared.outlines = outl.length; if (outl.length) await eda.pcb_PrimitivePolyline.delete(outl);
  out.cleared = cleared;
}
const comps = await eda.pcb_PrimitiveComponent.getAll();
const onPcb = new Set();
for (const c of comps) {
  const ref = c.getState_Designator(); const t = place[ref]; onPcb.add(ref);
  if (!t) { out.missing.push(ref); continue; }     // PCB 上有、布局表里没有
  await eda.pcb_PrimitiveComponent.modify(c.getState_PrimitiveId(), { x: t[0], y: t[1], rotation: t[2] });
  out.moved++;
}
for (const ref of Object.keys(place)) if (!onPcb.has(ref)) out.notOnPcb.push(ref);   // 布局表里有、PCB 上没有
if (drawOutline) {
  const [x0, y0, x1, y1] = board;
  const poly = eda.pcb_MathPolygon.createPolygon([x0, y0, 'L', x1, y0, x1, y1, x0, y1, x0, y0]);
  const o = await eda.pcb_PrimitivePolyline.create('', 11, poly, 10, false);
  out.outline = o && o.getState_PrimitiveId();
}
for (const c of await eda.pcb_PrimitiveComponent.getAll()) {
  const id = c.getState_PrimitiveId();
  const bb = await eda.pcb_Primitive.getPrimitivesBBox([id]);
  const pads = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(id);
  out.list.push({ ref: c.getState_Designator(), x: r(c.getState_X()), y: r(c.getState_Y()), rot: c.getState_Rotation(),
    bbox: bb && [r(bb.minX), r(bb.minY), r(bb.maxX), r(bb.maxY)],
    pads: pads.map(q => [q.getState_PadNumber(), q.getState_Net(), r(q.getState_X()), r(q.getState_Y())]) });
}
// 「某颗器件的某号焊盘」的中心：同一个号有好几块焊盘时（04 板麦克风的接地环是 4 段拼成的）取它们的平均位置。
const padCenter = (spec) => {
  const [ref, num] = String(spec).split('.');
  const c = out.list.find(q => q.ref === ref); if (!c) return null;
  const ps = c.pads.filter(q => String(q[0]) === num); if (!ps.length) return null;
  return [ps.reduce((s, q) => s + q[2], 0) / ps.length, ps.reduce((s, q) => s + q[3], 0) / ps.length];
};
// 板上自己开的孔（04 板加的）：pcb.holes 每项 {"name":"…","pad":"U3.3","diameter_mil":24,"plated":false}，孔心落在那颗器件那号焊盘的中心。
//   用处：底部进音的麦克风，封装里没有进音孔，要在它的进音口正下方开一个不镀铜的孔。孔是一个「没有铜环、孔径等于焊盘大小」的独立焊盘。
//   每次跑这一步都先删掉上一次建的（焊盘编号以 OLB 开头的焊盘），再按表重建，所以挪了器件孔会跟着走。
//   踩过的坑（04 板）：建的时候传的编号 olb-U3-sound-port，存下去变成了 OLBU3SOUNDPORT（转大写、去掉了 -），按 olb- 找就找不到，会越叠越多。
//   另外 pcb_PrimitivePad.getAll() 返回的不只是独立焊盘，器件上的焊盘也在里面，所以只能靠编号认。
//   再一个坑：先用 olb.py libfp 看封装里有没有自带的孔。04 板的麦克风封装自带一个 ø0.40 mm 的多层挖孔，再开一个就是两孔重叠，DRC 报孔距。
out.holesRemoved = 0; out.holes = []; out.holeErrors = [];
const oldHoles = (await eda.pcb_PrimitivePad.getAll()).filter(q => String(q.getState_PadNumber() || '').toUpperCase().startsWith('OLB')).map(q => q.getState_PrimitiveId());
if (oldHoles.length) { await eda.pcb_PrimitivePad.delete(oldHoles); out.holesRemoved = oldHoles.length; }
for (const h of __CLI__.args.holes || []) {
  const at = padCenter(h.pad); const d = h.diameter_mil;
  if (!at || !(d > 0)) { out.holeErrors.push({ name: h.name, e: '找不到 ' + h.pad + ' 这只焊盘，或孔径没写' }); continue; }
  try {
    const g = await eda.pcb_PrimitivePad.create(12, 'OLB' + String(h.name).replace(/[^A-Za-z0-9]/g, '').toUpperCase(), at[0], at[1], 0, ['ELLIPSE', d, d], '', ['ROUND', d], 0, 0, 0, !!h.plated, 0);
    if (!g) throw new Error('create 返回空');
    out.holes.push({ name: h.name, id: g.getState_PrimitiveId(), padNumber: g.getState_PadNumber(), x: r(g.getState_X()), y: r(g.getState_Y()),
      hole: g.getState_Hole(), plated: g.getState_Metallization(), layer: g.getState_Layer() });
  } catch (e) { out.holeErrors.push({ name: h.name, e: String(e && e.message || e) }); }
}
// 禁止区域：器件挪到位以后再建（要用到挪完之后的外形范围）
const RULE = { 'no-component': 2, 'no-wire': 5, 'no-fill': 6, 'no-pour': 7 }; const LAYER = { top: 1, bottom: 2 };
const oldRegions = (await eda.pcb_PrimitiveRegion.getAll()).map(q => q.getState_PrimitiveId());
if (oldRegions.length) await eda.pcb_PrimitiveRegion.delete(oldRegions);
out.keepoutsRemoved = oldRegions.length; out.keepouts = []; out.keepoutErrors = [];
for (const k of keepouts || []) {
  let rect = k.rect_mil;
  if (!rect && k.pad) {   // 以某只焊盘的中心为中心、边长 2 × half_mil 的正方形（04 板：围着麦克风进音孔）
    // half_mil 也可以写 [x 方向半宽, y 方向半宽]（06 板：驱动芯片两列焊盘之间的长方形），方向按板子坐标，不跟器件转
    const at = padCenter(k.pad); const [hx, hy] = Array.isArray(k.half_mil) ? k.half_mil : [k.half_mil || 0, k.half_mil || 0];
    if (at && hx > 0 && hy > 0) rect = [at[0] - hx, at[1] - hy, at[0] + hx, at[1] + hy];
  }
  if (!rect && k.ref) {
    const c = out.list.find(q => q.ref === k.ref); const m = k.margin_mil || 0;
    if (c && c.bbox) rect = [c.bbox[0] - m, c.bbox[1] - m, c.bbox[2] + m, c.bbox[3] + m];
  }
  const rules = (k.rules || []).map(n => RULE[n]);
  if (!rect || !LAYER[k.layer] || !rules.length || rules.some(v => !v)) { out.keepoutErrors.push({ name: k.name, e: '矩形、层或规则没写对' }); continue; }
  const [x0, y0, x1, y1] = rect;
  const poly = eda.pcb_MathPolygon.createPolygon([x0, y0, 'L', x1, y0, x1, y1, x0, y1, x0, y0]);
  try {
    const g = await eda.pcb_PrimitiveRegion.create(LAYER[k.layer], poly, rules, 'olb:' + k.name, 6, false);
    if (!g) throw new Error('create 返回空');
    out.keepouts.push({ name: g.getState_RegionName(), layer: g.getState_Layer(), rules: g.getState_RuleType(), rect_mil: rect.map(r), id: g.getState_PrimitiveId() });
  } catch (e) { out.keepoutErrors.push({ name: k.name, e: String(e && e.message || e) }); }
}
// 丝印文字（07 板加的）：pcb.texts 每项 {"name":"…","text":"+","layer":"top"|"bottom","size_mil":60,"line_mil":8}，
//   位置写 "at_mil":[x,y]（板子坐标），或 "pad":"J3.1" + "offset_mil":[dx,dy]（相对那只焊盘中心，板子坐标方向）。文字中心对在这一点（对齐方式 CENTER）。
//   用处：电池插座的 + / − 标记（库封装的丝印只有外框）。每次跑这一步先删掉板上内容和表里某一项相同的文字，再按表重建，重跑不会叠。
//   只删内容相同的：区域那个坑（名字读不回来、只能全删）这里不用踩，文字的内容读得回来。
out.texts = []; out.textErrors = []; out.textsRemoved = 0;
const TL = { top: 3, bottom: 4 }; const want = __CLI__.args.texts || [];
if (want.length) {
  const same = new Set(want.map(t => String(t.text)));
  const old = (await eda.pcb_PrimitiveString.getAll()).filter(s => same.has(String(s.getState_Text()))).map(s => s.getState_PrimitiveId());
  if (old.length) { await eda.pcb_PrimitiveString.delete(old); out.textsRemoved = old.length; }
}
for (const t of want) {
  let at = t.at_mil;
  if (!at && t.pad) { const c = padCenter(t.pad); const [dx, dy] = t.offset_mil || [0, 0]; if (c) at = [c[0] + dx, c[1] + dy]; }
  if (!at || !TL[t.layer || 'top'] || !t.text) { out.textErrors.push({ name: t.name, e: '位置（at_mil 或 pad）、层或文字没写对' }); continue; }
  try {
    const g = await eda.pcb_PrimitiveString.create(TL[t.layer || 'top'], at[0], at[1], String(t.text), 'default', t.size_mil || 60, t.line_mil || 8, 5, 0, false, 0, (t.layer || 'top') === 'bottom', false);
    if (!g) throw new Error('create 返回空');
    out.texts.push({ name: t.name, id: g.getState_PrimitiveId(), text: g.getState_Text(), layer: g.getState_Layer(), x: r(g.getState_X()), y: r(g.getState_Y()), size: g.getState_FontSize() });
  } catch (e) { out.textErrors.push({ name: t.name, e: String(e && e.message || e) }); }
}
out.saved = await eda.pcb_Document.save();
return out;
