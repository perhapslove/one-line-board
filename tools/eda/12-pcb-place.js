// PCB 布局：按布局表把每颗器件挪到位（坐标、角度），画板框；然后读回每颗器件的外形范围和焊盘位置做核对。
// --args {"place":{"U1":[x,y,角度], …}, "board":[x0,y0,x1,y1], "drawOutline":true, "reset":true}   单位 mil
// reset=true：先删掉 PCB 上已有的走线、过孔、铺铜和旧板框（改了布局重来时用），不动器件。所以这一步可以重复跑。
const p = await eda.dmt_Project.getCurrentProjectInfo();
if (!p) throw new Error('没有当前工程');
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const { place, board, drawOutline, reset } = __CLI__.args;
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
out.saved = await eda.pcb_Document.save();
return out;
