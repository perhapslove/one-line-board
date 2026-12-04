// 踩坑修正：4.1.123 的 createProject 已经自带一套默认的 Board1（原理图+PCB），
// 上一步又按官方文档手动建了一套，于是多出 Board1_1 / Schematic1 / PCB2。这里把手动建的那套删掉，只留默认的。
const out = {};
out.delBoard = await eda.dmt_Board.deleteBoard('Board1_1');
await eda.dmt_Project.waitForReady();
out.delSch = await eda.dmt_Schematic.deleteSchematic('b15cfa77d0b1cbda');
out.delPcb = await eda.dmt_Pcb.deletePcb('9dbd5640c2274d57');
await eda.dmt_Project.waitForReady();
out.renameSch = await eda.dmt_Schematic.modifySchematicName('b1949b0b6ce83d21', 'Schematic1');
await eda.dmt_Project.waitForReady();
const info = await eda.dmt_Project.getCurrentProjectInfo();
out.tree = info.data.map(d => d.itemType === 'Board'
  ? { board: d.name, sch: d.schematic && { name: d.schematic.name, uuid: d.schematic.uuid, pages: d.schematic.page.map(p => [p.name, p.uuid]) }, pcb: d.pcb && [d.pcb.name, d.pcb.uuid] }
  : { type: d.itemType, name: d.name, uuid: d.uuid });
return out;
