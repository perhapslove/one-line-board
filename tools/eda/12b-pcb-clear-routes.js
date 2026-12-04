// 推倒重来用：删掉 PCB 上所有走线、过孔、铺铜，可选删掉旧板框（args.outlineId），不动器件
const p = await eda.dmt_Project.getCurrentProjectInfo();
if (!p) throw new Error('没有当前工程');
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const out = {};
const lines = await eda.pcb_PrimitiveLine.getAllPrimitiveId(); out.lines = lines.length;
if (lines.length) out.delLines = await eda.pcb_PrimitiveLine.delete(lines);
const vias = await eda.pcb_PrimitiveVia.getAllPrimitiveId(); out.vias = vias.length;
if (vias.length) out.delVias = await eda.pcb_PrimitiveVia.delete(vias);
const pours = await eda.pcb_PrimitivePour.getAllPrimitiveId(); out.pours = pours.length;
if (pours.length) out.delPours = await eda.pcb_PrimitivePour.delete(pours);
if (__CLI__.args && __CLI__.args.outlineId) out.delOutline = await eda.pcb_PrimitivePolyline.delete([__CLI__.args.outlineId]);
out.saved = await eda.pcb_Document.save();
out.after = { lines: (await eda.pcb_PrimitiveLine.getAllPrimitiveId()).length, vias: (await eda.pcb_PrimitiveVia.getAllPrimitiveId()).length, polylines: (await eda.pcb_PrimitivePolyline.getAllPrimitiveId()).length };
return out;
