// 清理多建的那套板子（改成参数化）：--args {"board":"Board1_1","sch":"<原理图uuid>","pcb":"<PCB uuid>","renameSch":["<要改名的原理图uuid>","Schematic1"]}
const a = __CLI__.args; const out = {};
out.delBoard = await eda.dmt_Board.deleteBoard(a.board);
await eda.dmt_Project.waitForReady();
out.delSch = await eda.dmt_Schematic.deleteSchematic(a.sch);
out.delPcb = await eda.dmt_Pcb.deletePcb(a.pcb);
await eda.dmt_Project.waitForReady();
if (a.renameSch) { out.renameSch = await eda.dmt_Schematic.modifySchematicName(a.renameSch[0], a.renameSch[1]); await eda.dmt_Project.waitForReady(); }
const info = await eda.dmt_Project.getCurrentProjectInfo();
out.tree = info.data.map(d => d.itemType === 'Board'
  ? { board: d.name, sch: d.schematic && { name: d.schematic.name, uuid: d.schematic.uuid, pages: d.schematic.page.map(p => [p.name, p.uuid]) }, pcb: d.pcb && [d.pcb.name, d.pcb.uuid] }
  : { type: d.itemType, name: d.name, uuid: d.uuid });
return out;
