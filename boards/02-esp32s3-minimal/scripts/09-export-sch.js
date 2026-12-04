// 原理图这一侧的导出：整页图片、网表（Protel2 文本 + 嘉立创 JSON）、物料清单 BOM（csv）
const dir = __CLI__.args.dir; const out = {};
const save = async (name, data) => {
  try { await eda.sys_FileSystem.deleteFileInFileSystem(dir + name, true); } catch (e) {}
  return await eda.sys_FileSystem.saveFileToFileSystem(dir + name, data, undefined);
};
await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
const png = await eda.sch_ManufactureData.getPngFile('sch', { width: 3600 });
out.png = [png && png.size, await save('schematic.png', png)];
const net = await eda.sch_ManufactureData.getNetlistFile('netlist', 'Protel2');
out.protel = [net && net.name, net && net.size, await save('netlist/netlist-protel2.net', net)];
const j = await eda.sch_Netlist.getNetlist('JLCEDA');
out.jlc = [j.length, await save('netlist/netlist-jlceda.json', new Blob([j], { type: 'application/json' }))];
const bom = await eda.sch_ManufactureData.getBomFile('bom', 'csv');
out.bom = [bom && bom.name, bom && bom.size, bom && bom.type, await save('bom-from-schematic.csv', bom)];
return out;
