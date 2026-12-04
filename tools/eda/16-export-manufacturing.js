// 导出生产文件：Gerber 压缩包（含钻孔文件）、物料清单 BOM、贴片坐标文件、3D 模型（STEP）
// 只导出文件，不调用任何下单接口（getPcbOrderUrl 之类会生成真实订单数据，这里一律不碰）
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const dir = __CLI__.args.dir; const out = {};
const save = async (name, data) => {
  if (!data) return 'NO_DATA';
  try { await eda.sys_FileSystem.deleteFileInFileSystem(dir + name, true); } catch (e) {}
  return await eda.sys_FileSystem.saveFileToFileSystem(dir + name, data, undefined);
};
const step = async (key, fn) => { try { out[key] = await fn(); } catch (e) { out[key + '_ERR'] = String(e && e.message || e); } };
await step('gerber', async () => { const f = await eda.pcb_ManufactureData.getGerberFile('gerber'); return [f && f.name, f && f.size, await save('gerber.zip', f)]; });
await step('bomXlsx', async () => { const f = await eda.pcb_ManufactureData.getBomFile('bom', 'xlsx'); return [f && f.name, f && f.size, await save('bom.xlsx', f)]; });
await step('bomCsv', async () => { const f = await eda.pcb_ManufactureData.getBomFile('bom', 'csv'); return [f && f.name, f && f.size, await save('bom-utf16.csv', f)]; });
await step('pnpXlsx', async () => { const f = await eda.pcb_ManufactureData.getPickAndPlaceFile('pick-and-place', 'xlsx', 'mm'); return [f && f.name, f && f.size, await save('pick-and-place.xlsx', f)]; });
await step('pnpCsv', async () => { const f = await eda.pcb_ManufactureData.getPickAndPlaceFile('pick-and-place', 'csv', 'mm'); return [f && f.name, f && f.size, await save('pick-and-place-utf16.csv', f)]; });
await step('step3d', async () => { const f = await eda.pcb_ManufactureData.get3DFile('board-3d', 'step', ['Component Model', 'Silkscreen', 'Via', 'Wire In Signal Layer'], 'Outfit', true); return [f && f.name, f && f.size, await save('board-3d.step', f)]; });
await step('pcbNetlist', async () => { const f = await eda.pcb_ManufactureData.getNetlistFile('pcb-netlist'); return [f && f.name, f && f.size, await save('pcb-netlist' + (f && f.name && f.name.includes('.') ? f.name.slice(f.name.lastIndexOf('.')) : '.txt'), f)]; });
return out;
