// PCB 布局：按布局表把每颗器件挪到位（坐标、角度），可选画板框；然后读回每颗器件的外形范围和焊盘位置做核对
const { place, board, drawOutline } = __CLI__.args;
const comps = await eda.pcb_PrimitiveComponent.getAll();
const r = v => Math.round(v * 10) / 10; const out = { moved: 0, missing: [], list: [] };
for (const c of comps) {
  const ref = c.getState_Designator(); const t = place[ref];
  if (!t) { out.missing.push(ref); continue; }
  await eda.pcb_PrimitiveComponent.modify(c.getState_PrimitiveId(), { x: t[0], y: t[1], rotation: t[2] });
  out.moved++;
}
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
return out;
