// 封装自带的过孔接上它所在那只焊盘的网络（06 板加的）。
// 为什么要有它：有的元件库封装在散热焊盘里自带几个过孔（06 板 DRV8833 的 TSSOP-16-EP 封装：4 个，Ø12 / 24 mil，在散热焊盘中心 ±0.5 mm），
// 库里这些过孔不带网络。放到板上以后它们有时是空网络（06 板第 3～5 次跑时读回来是空的），DRC 就报「贴片焊盘和过孔间距不够」——
// 不带网络的过孔压在 GND 焊盘里，等于两个不同网络的铜叠在一起。电气上过孔压在焊盘里就是和焊盘连着的，所以把网络补上。
// 只动：器件自己的过孔（图元编号以器件编号开头）、现在网络是空的、中心落在同一颗器件某只焊盘范围里的。别的都不碰。
// 这一步可以重复跑：已经有网络的不动。
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const out = { footprintVias: 0, netted: [], leftEmpty: [] };
const vias = await eda.pcb_PrimitiveVia.getAll();
for (const c of await eda.pcb_PrimitiveComponent.getAll()) {
  const cid = c.getState_PrimitiveId(); const ref = c.getState_Designator();
  const own = vias.filter(v => String(v.getState_PrimitiveId()).startsWith(cid) && v.getState_PrimitiveId() !== cid);
  if (!own.length) continue;
  const pads = [];
  for (const q of await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(cid)) {
    let w = 0, h = 0; try { const s = q.getState_Pad(); if (Array.isArray(s)) { w = Number(s[1]) || 0; h = Number(s[2]) || w; } } catch (e) {}
    const rot = ((q.getState_Rotation() || 0) % 180 + 180) % 180; if (rot === 90) [w, h] = [h, w];
    pads.push({ num: String(q.getState_PadNumber()), net: q.getState_Net() || '', x: q.getState_X(), y: q.getState_Y(), w, h });
  }
  for (const v of own) {
    out.footprintVias++;
    const x = v.getState_X(), y = v.getState_Y();
    const hit = pads.filter(q => q.net && Math.abs(x - q.x) <= q.w / 2 && Math.abs(y - q.y) <= q.h / 2);
    if (v.getState_Net()) continue;
    if (hit.length !== 1) { out.leftEmpty.push({ ref, id: v.getState_PrimitiveId(), x, y, padsHit: hit.length }); continue; }
    await eda.pcb_PrimitiveVia.modify(v.getState_PrimitiveId(), { net: hit[0].net });
    const after = await eda.pcb_PrimitiveVia.get(v.getState_PrimitiveId());
    out.netted.push({ ref, pad: hit[0].num, net: after && after.getState_Net(), x: Math.round(x * 100) / 100, y: Math.round(y * 100) / 100 });
  }
}
out.saved = await eda.pcb_Document.save();
return out;
