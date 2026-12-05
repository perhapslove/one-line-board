// 铺铜：在顶层和底层各铺一整块铜皮（默认接地 GND）。作用：给地线更宽的回路、帮芯片散热，也省掉一根根拉地线。铺完重建铜皮并保存。
// --args {"board":[x0,y0,x1,y1], "net":"GND"}   单位 mil
// 板上已有的铺铜会先删掉再铺，所以这一步可以重复跑。
const p = await eda.dmt_Project.getCurrentProjectInfo();
if (!p) throw new Error('没有当前工程');
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const [x0, y0, x1, y1] = __CLI__.args.board; const net = __CLI__.args.net || 'GND';
const old = await eda.pcb_PrimitivePour.getAllPrimitiveId();
const out = { before: old.length, made: [] };
// 按表打过孔（06 板加的：驱动芯片散热焊盘下的散热过孔）。args.vias 每组 {name, pad:"U3.17", net, hole_mil, diameter_mil, at_mil:[[dx, dy], …]}，
// 过孔打在「焊盘中心 + (dx, dy)」上，偏移按板子坐标，不跟器件转（olb.py 先把 board.json 里网格写法 dx_mil × dy_mil 展开成 at_mil）。
// 为什么放在铺铜这一步：自动布线那一步每次先清掉板上所有过孔（12b-pcb-clear-routes.js），布线前打的过孔会被清掉；
// 放在这里，铺出来的铜能连上它们，后面补布地线（保留已有的线和过孔）、DRC 都能看到它们。布线时那块地方要用禁止区域空出来（pcb.keepouts）。
// 这一步可以重复跑：先删掉同一网络、同一位置（0.5 mil 以内）、同样大小的旧过孔再打。
out.vias = []; out.viaErrors = []; out.viasRemovedFirst = 0;
for (const g of __CLI__.args.vias || []) {
  const [ref, num] = String(g.pad).split('.');
  const comp = (await eda.pcb_PrimitiveComponent.getAll()).find(c => c.getState_Designator() === ref);
  const ps = comp ? (await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(comp.getState_PrimitiveId())).filter(q => String(q.getState_PadNumber()) === String(num)) : [];
  if (!ps.length) { out.viaErrors.push({ name: g.name, e: '找不到焊盘 ' + g.pad }); continue; }
  const cx = ps.reduce((t, q) => t + q.getState_X(), 0) / ps.length, cy = ps.reduce((t, q) => t + q.getState_Y(), 0) / ps.length;
  const want = (g.at_mil || []).map(([dx, dy]) => [cx + dx, cy + dy]);
  const oldV = (await eda.pcb_PrimitiveVia.getAll()).filter(v => v.getState_Net() === g.net && Math.abs(v.getState_HoleDiameter() - g.hole_mil) < 0.01 &&
    want.some(([x, y]) => Math.hypot(v.getState_X() - x, v.getState_Y() - y) < 0.5)).map(v => v.getState_PrimitiveId());
  if (oldV.length) { await eda.pcb_PrimitiveVia.delete(oldV); out.viasRemovedFirst += oldV.length; }
  for (const [x, y] of want) {
    try {
      const v = await eda.pcb_PrimitiveVia.create(g.net, x, y, g.hole_mil, g.diameter_mil);
      if (!v) throw new Error('create 返回空');
      out.vias.push({ name: g.name, id: v.getState_PrimitiveId(), net: v.getState_Net(), x: Math.round(v.getState_X() * 100) / 100, y: Math.round(v.getState_Y() * 100) / 100, hole: v.getState_HoleDiameter(), d: v.getState_Diameter() });
    } catch (e) { out.viaErrors.push({ name: g.name, at: [x, y], e: String(e && e.message || e) }); }
  }
}
if (old.length) await eda.pcb_PrimitivePour.delete(old);
for (const [layer, name] of [[1, net + '_TOP'], [2, net + '_BOTTOM']]) {
  const poly = eda.pcb_MathPolygon.createPolygon([x0, y0, 'L', x1, y0, x1, y1, x0, y1, x0, y0]);
  const pour = await eda.pcb_PrimitivePour.create(net, layer, poly, 'solid', false, name, 0, 10, false);
  out.made.push(pour ? { id: pour.getState_PrimitiveId(), layer: pour.getState_Layer(), name: pour.getState_PourName() } : null);
}
try { out.rebuild = await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); } catch (e) { out.rebuildErr = String(e && e.message || e); }
out.poured = (await eda.pcb_PrimitivePoured.getAllPrimitiveId()).length;
out.saved = await eda.pcb_Document.save();
try { const rl = await eda.pcb_Document.getRatlines({ limit: 1 }); out.ratlines = rl && rl.total; } catch (e) { out.ratlinesErr = String(e && e.message || e); }
return out;
