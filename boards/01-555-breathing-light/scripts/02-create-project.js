// 建工程骨架：空工程 → 原理图 → 图页 → PCB → 把原理图和 PCB 绑成一块「板子」
const uuid = await eda.dmt_Project.createProject(
  '锂电555呼吸灯练习',        // 友好名称（界面上显示的名字）
  'lipo-555-breathing-led',   // 工程名（只允许字母数字中划线）
  undefined, undefined,
  '嘉立创EDA CLI 练习题：锂电池供电、Type-C 充电的 555 呼吸灯板',
  undefined,
  EDMT_ProjectFileFormat.EPRJ3
);
if (!uuid) throw new Error('createProject 返回 undefined，创建失败');
const opened = await eda.dmt_Project.openProject(uuid);
await eda.dmt_Project.waitForReady();
const schUuid = await eda.dmt_Schematic.createSchematic();
const pageUuid = await eda.dmt_Schematic.createSchematicPage(schUuid);
const pcbUuid = await eda.dmt_Pcb.createPcb();
const boardName = await eda.dmt_Board.createBoard(schUuid, pcbUuid);
await eda.dmt_Project.waitForReady();
const info = await eda.dmt_Project.getCurrentProjectInfo();
return { uuid, opened, schUuid, pageUuid, pcbUuid, boardName, info };
