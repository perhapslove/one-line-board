// 建工程：名字从 --args 传入 {"friendlyName":"…","name":"…","description":"…"}。
// 第 1 级踩过的坑：4.1.123 新建工程已经自带一套 Board1（原理图 + PCB），所以这里先看工程树，
// 只有真的没有板子时才按官方文档补建，避免多出一套。
// 第 2 级又踩了一次：默认那套板子是「晚到」的，waitForReady 刚返回时工程树里还没有它，
// 所以要先轮询等几秒（最多 8 秒），等不到才补建。（本次工程是用没加等待的旧版脚本建的，多出的那套已用 02b 删掉。）
const a = __CLI__.args;
const uuid = await eda.dmt_Project.createProject(a.friendlyName, a.name, undefined, undefined, a.description, undefined, EDMT_ProjectFileFormat.EPRJ3);
if (!uuid) throw new Error('createProject 返回 undefined，创建失败');
const opened = await eda.dmt_Project.openProject(uuid);
await eda.dmt_Project.waitForReady();
let info = await eda.dmt_Project.getCurrentProjectInfo();
const sleep = ms => new Promise(res => eda.sys_Timer.setTimeoutTimer('wait-board-' + Date.now(), ms, res));
for (let i = 0; i < 8 && !info.data.some(d => d.itemType === 'Board'); i++) { await sleep(1000); info = await eda.dmt_Project.getCurrentProjectInfo(); }
let created = null;
if (!info.data.some(d => d.itemType === 'Board')) {
  const schUuid = await eda.dmt_Schematic.createSchematic();
  const pageUuid = await eda.dmt_Schematic.createSchematicPage(schUuid);
  const pcbUuid = await eda.dmt_Pcb.createPcb();
  const boardName = await eda.dmt_Board.createBoard(schUuid, pcbUuid);
  await eda.dmt_Project.waitForReady();
  created = { schUuid, pageUuid, pcbUuid, boardName };
  info = await eda.dmt_Project.getCurrentProjectInfo();
}
const tree = info.data.map(d => d.itemType === 'Board'
  ? { board: d.name, sch: d.schematic && { name: d.schematic.name, uuid: d.schematic.uuid, pages: d.schematic.page.map(p => [p.name, p.uuid]) }, pcb: d.pcb && [d.pcb.name, d.pcb.uuid] }
  : { type: d.itemType, name: d.name, uuid: d.uuid });
return { uuid, opened, selfCreatedBoard: created, friendlyName: info.friendlyName, tree };
