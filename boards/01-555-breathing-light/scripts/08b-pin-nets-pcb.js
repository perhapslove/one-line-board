// 专项验证（PCB 一侧）：读出指定器件每个焊盘接在哪个网络上
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const want = __CLI__.args.designator;
const c = (await eda.pcb_PrimitiveComponent.getAll()).find(x => x.getState_Designator() === want);
if (!c) throw new Error('PCB 上找不到位号 ' + want);
const pads = await eda.pcb_PrimitiveComponent.getAllPinsByPrimitiveId(c.getState_PrimitiveId());
return { designator: want, pads: pads.map(q => ({ pad: q.getState_PadNumber(), net: q.getState_Net() })).sort((a, b) => String(a.pad).localeCompare(String(b.pad), undefined, { numeric: true })) };
