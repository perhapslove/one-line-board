// PCB 布局：按布局表把每颗器件挪到位（坐标、角度），画板框；然后读回每颗器件的外形范围和焊盘位置做核对。
// --args {"place":{"U1":[x,y,角度], …}, "board":[x0,y0,x1,y1], "drawOutline":true, "reset":true, "keepouts":[…]}   单位 mil
// reset=true：先删掉 PCB 上已有的走线、过孔、铺铜和旧板框（改了布局重来时用），不动器件。所以这一步可以重复跑。
// keepouts（可选）：禁止区域。每项 {"name":"…","layer":"top"|"bottom","rules":["no-pour","no-wire",…],
//   "ref":"U3","margin_mil":30}（围着某颗器件的外形范围再外扩一圈）或 {"rect_mil":[x0,y0,x1,y1]}（直接给矩形）。
//   每次跑这一步都先把 PCB 上已有的禁止区域全部删掉，再按表重建（和 reset 清走线、铺铜是一个意思：这一步之后板上只有表里写的东西）。
//   踩过的坑：本想只删名字以 olb: 开头的。实测区域建出来时名字读得到，之后用 getAll 再读，名字是空的，按名字认不出自己建的，
//   结果每重跑一次就多叠一份（03 板跑了 5 次，叠了 10 块）。所以改成全删。封装自带的区域不在 getAll 的返回里，不受影响。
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
// 禁止区域：器件挪到位以后再建（要用到挪完之后的外形范围）
const RULE = { 'no-component': 2, 'no-wire': 5, 'no-fill': 6, 'no-pour': 7 }; const LAYER = { top: 1, bottom: 2 };
const oldRegions = (await eda.pcb_PrimitiveRegion.getAll()).map(q => q.getState_PrimitiveId());
if (oldRegions.length) await eda.pcb_PrimitiveRegion.delete(oldRegions);
out.keepoutsRemoved = oldRegions.length; out.keepouts = []; out.keepoutErrors = [];
for (const k of keepouts || []) {
  let rect = k.rect_mil;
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
out.saved = await eda.pcb_Document.save();
return out;
