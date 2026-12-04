// PCB 第一步：打开 PCB 文档，把原理图的器件和连接关系「导入变更」到 PCB，然后列出每颗器件现在的位置和焊盘范围
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
const ready = await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
let imported = null;
if (__CLI__.args && __CLI__.args.doImport) imported = await eda.pcb_Document.importChanges(undefined, true);
const comps = await eda.pcb_PrimitiveComponent.getAll();
const list = [];
for (const c of comps) {
  const pads = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId());
  const xs = pads.map(q => q.getState_X()), ys = pads.map(q => q.getState_Y());
  list.push({ ref: c.getState_Designator(), id: c.getState_PrimitiveId(), x: c.getState_X(), y: c.getState_Y(), rot: c.getState_Rotation(), layer: c.getState_Layer(),
    padBox: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)].map(v => Math.round(v * 10) / 10),
    pads: pads.map(q => [q.getState_PadNumber(), q.getState_Net(), Math.round(q.getState_X() * 10) / 10, Math.round(q.getState_Y() * 10) / 10]) });
}
return { tab, ready, imported, n: list.length, nets: await eda.pcb_Net.getAllNetsName(), list };
