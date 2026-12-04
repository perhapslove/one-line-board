// 天线禁布核对：算出模组天线区在板上的位置，再数一数有没有铜（走线、过孔、别的器件的焊盘、铺出来的铜皮）落在天线区里。
// 天线区的尺寸取自官方手册的推荐焊盘图：从模组顶边往下 6 mm、全宽 18 mm。换算成封装坐标（mil）：相对模组原点 x ±354.33，y 从 +407.69 到 +645.47。
// --args {"module":"U2","antenna":{"halfW":354.33,"y0":407.69,"y1":645.47}}
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const a = __CLI__.args; const r = v => Math.round(v * 100) / 100;
const comps = await eda.pcb_PrimitiveComponent.getAll();
const u = comps.find(c => c.getState_Designator() === a.module);
if (!u) throw new Error('找不到模组 ' + a.module);
if (u.getState_Rotation() !== 0) throw new Error('这个脚本只按模组 0 度摆放来算');
const zone = { x0: u.getState_X() - a.antenna.halfW, x1: u.getState_X() + a.antenna.halfW, y0: u.getState_Y() + a.antenna.y0, y1: u.getState_Y() + a.antenna.y1 };
const out = { moduleXY: [r(u.getState_X()), r(u.getState_Y())], antennaZone_mil: Object.fromEntries(Object.entries(zone).map(([k, v]) => [k, r(v)])) };
// 板框：边框层（11）上所有折线的外接矩形
const outl = (await eda.pcb_PrimitivePolyline.getAll()).filter(q => q.getState_Layer() === 11).map(q => q.getState_PrimitiveId());
const ob = await eda.pcb_Primitive.getPrimitivesBBox(outl);
out.boardOutline_mil = ob && { minX: r(ob.minX), minY: r(ob.minY), maxX: r(ob.maxX), maxY: r(ob.maxY) };
out.antennaStartsAboveBoardTopBy_mil = r(zone.y0 - ob.maxY);
out.antennaOutsideBoard = zone.y0 >= ob.maxY;
const inZone = (x, y, m) => x > zone.x0 - m && x < zone.x1 + m && y > zone.y0 - m && y < zone.y1 + m;
const hits = [];
let maxCopperY = -1e9;
for (const l of await eda.pcb_PrimitiveLine.getAll()) {
  const layer = l.getState_Layer(); if (layer !== 1 && layer !== 2) continue;
  const w = l.getState_LineWidth() / 2;
  for (const [x, y] of [[l.getState_StartX(), l.getState_StartY()], [l.getState_EndX(), l.getState_EndY()]]) {
    maxCopperY = Math.max(maxCopperY, y + w);
    if (inZone(x, y, w)) hits.push({ type: 'line', net: l.getState_Net(), x: r(x), y: r(y) });
  }
}
for (const v of await eda.pcb_PrimitiveVia.getAll()) {
  const x = v.getState_X(), y = v.getState_Y(), m = v.getState_Diameter() / 2; maxCopperY = Math.max(maxCopperY, y + m);
  if (inZone(x, y, m)) hits.push({ type: 'via', net: v.getState_Net(), x: r(x), y: r(y) });
}
let maxPadY = -1e9;
for (const c of comps) {
  const pads = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId());
  for (const q of pads) { maxPadY = Math.max(maxPadY, q.getState_Y()); if (inZone(q.getState_X(), q.getState_Y(), 30)) hits.push({ type: 'pad', ref: c.getState_Designator(), pad: q.getState_PadNumber() }); }
}
const pourIds = await eda.pcb_PrimitivePour.getAllPrimitiveId();
if (pourIds.length) { const pb = await eda.pcb_Primitive.getPrimitivesBBox(pourIds); out.pourOutlineMaxY = pb && r(pb.maxY); out.pourOutlineInsideBoard = pb && pb.maxY <= ob.maxY + 0.01; }
out.pours = pourIds.length;
out.maxLineOrViaCopperY = r(maxCopperY); out.maxPadCenterY = r(maxPadY);
out.copperInAntennaZone = hits.length; out.hits = hits.slice(0, 20);
out.pass = out.antennaOutsideBoard && hits.length === 0 && (!pourIds.length || out.pourOutlineInsideBoard);
return out;
