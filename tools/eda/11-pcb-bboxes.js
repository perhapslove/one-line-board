// 读每颗器件的整体外形范围（含丝印），换算成相对器件原点的偏移，供排布局用
const comps = await eda.pcb_PrimitiveComponent.getAll();
const out = {};
for (const c of comps) {
  const id = c.getState_PrimitiveId();
  const bb = await eda.pcb_Primitive.getPrimitivesBBox([id]);
  const x = c.getState_X(), y = c.getState_Y(), r = v => Math.round(v * 10) / 10;
  out[c.getState_Designator()] = { id, rot: c.getState_Rotation(), rel: bb && [r(bb.minX - x), r(bb.minY - y), r(bb.maxX - x), r(bb.maxY - y)] };
}
return out;
