// 建工程：名字从 --args 传入 {"friendlyName":"…","name":"…","description":"…"}。
// 两块板都踩过的坑：4.1.123 新建工程会自带一套 Board1（原理图 + PCB），而且是「晚到」的，
// waitForReady 刚返回时工程树里还没有它。所以这里：
//   1. 先轮询等最多 8 秒，等到板子就不补建；
//   2. 等不到才照官方文档补建一套；
//   3. 补建之后再等 3 秒复查，如果自带的那套这时才冒出来（变成两套），就把自己补建的那套删掉。
// 返回工程树；「是不是正好一套板子」由调用方判断。
const a = __CLI__.args;
const sleep = ms => new Promise((res, rej) => { if (!eda.sys_Timer.setTimeoutTimer('olb-wait-' + Date.now() + '-' + Math.random(), ms, res)) rej(new Error('定时器没排上')); });
const boardsOf = info => info.data.filter(d => d.itemType === 'Board');
const uuid = await eda.dmt_Project.createProject(a.friendlyName, a.name, undefined, undefined, a.description, undefined, EDMT_ProjectFileFormat.EPRJ3);
if (!uuid) throw new Error('createProject 返回 undefined，创建失败（工程名可能重复了）');
const opened = await eda.dmt_Project.openProject(uuid);
await eda.dmt_Project.waitForReady();
let info = await eda.dmt_Project.getCurrentProjectInfo();
let waited = 0;
for (; waited < 8 && !boardsOf(info).length; waited++) { await sleep(1000); info = await eda.dmt_Project.getCurrentProjectInfo(); }
let created = null; let removedOwn = null;
if (!boardsOf(info).length) {
  const schUuid = await eda.dmt_Schematic.createSchematic();
  const pageUuid = await eda.dmt_Schematic.createSchematicPage(schUuid);
  const pcbUuid = await eda.dmt_Pcb.createPcb();
  const boardName = await eda.dmt_Board.createBoard(schUuid, pcbUuid);
  await eda.dmt_Project.waitForReady();
  created = { schUuid, pageUuid, pcbUuid, boardName };
  await sleep(3000);
  info = await eda.dmt_Project.getCurrentProjectInfo();
  if (boardsOf(info).length > 1) {
    removedOwn = { delBoard: await eda.dmt_Board.deleteBoard(boardName) };
    await eda.dmt_Project.waitForReady();
    removedOwn.delSch = await eda.dmt_Schematic.deleteSchematic(schUuid);
    removedOwn.delPcb = await eda.dmt_Pcb.deletePcb(pcbUuid);
    await eda.dmt_Project.waitForReady();
    info = await eda.dmt_Project.getCurrentProjectInfo();
  }
}
const tree = info.data.map(d => d.itemType === 'Board'
  ? { board: d.name, sch: d.schematic && { name: d.schematic.name, uuid: d.schematic.uuid, pages: d.schematic.page.map(p => [p.name, p.uuid]) }, pcb: d.pcb && [d.pcb.name, d.pcb.uuid] }
  : { type: d.itemType, name: d.name, uuid: d.uuid });
let persisted = null;
try { persisted = await eda.sch_SourceDocument.waitForPersistReady({ projectId: uuid, timeoutMs: 60000 }); } catch (e) { persisted = { err: String(e && e.message || e) }; }
return { uuid, opened, name: info.name, friendlyName: info.friendlyName, waitedSeconds: waited, selfCreatedBoard: created, removedOwn,
  boards: boardsOf(info).length, tree, persisted, projectsPaths: await eda.sys_FileSystem.getProjectsPaths() };
