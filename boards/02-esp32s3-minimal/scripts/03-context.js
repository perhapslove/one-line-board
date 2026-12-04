// 读当前工程的身份信息（工程 ID、原理图名、图页名），并试写一个文件，确认这个目录能写
await eda.dmt_Project.waitForReady();
const p = await eda.dmt_Project.getCurrentProjectInfo();
if (!p) throw new Error('没有当前工程');
const b = p.data.find(d => d.itemType === 'Board');
const out = { projectId: p.uuid, name: p.friendlyName, board: b.name, schematicName: b.schematic.name, schUuid: b.schematic.uuid,
  pages: b.schematic.page.map(x => [x.name, x.uuid]), pcb: [b.pcb.name, b.pcb.uuid] };
const dir = __CLI__.args.dir;
out.writeTest = await eda.sys_FileSystem.saveFileToFileSystem(dir + 'write-test.txt', new Blob(['ok'], { type: 'text/plain' }), undefined);
return out;
