// 铺铜：在顶层和底层各铺一整块接地（GND）铜皮。作用：给地线更宽的回路、帮充电芯片散热。铺完重建铜皮并保存。
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const [x0, y0, x1, y1] = __CLI__.args.board;
const out = { before: (await eda.pcb_PrimitivePour.getAllPrimitiveId()).length, made: [] };
for (const [layer, name] of [[1, 'GND_TOP'], [2, 'GND_BOTTOM']]) {
  const poly = eda.pcb_MathPolygon.createPolygon([x0, y0, 'L', x1, y0, x1, y1, x0, y1, x0, y0]);
  const pour = await eda.pcb_PrimitivePour.create('GND', layer, poly, 'solid', false, name, 0, 10, false);
  out.made.push(pour ? { id: pour.getState_PrimitiveId(), layer: pour.getState_Layer(), name: pour.getState_PourName() } : null);
}
try { out.rebuild = await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); } catch (e) { out.rebuildErr = String(e && e.message || e); }
out.poured = (await eda.pcb_PrimitivePoured.getAllPrimitiveId()).length;
out.saved = await eda.pcb_Document.save();
return out;
