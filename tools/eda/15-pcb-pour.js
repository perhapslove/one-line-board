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
