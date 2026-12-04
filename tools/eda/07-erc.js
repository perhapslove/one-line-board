// 电气规则检查（ERC；嘉立创里原理图这一侧也叫 DRC）：先保存、等画面重建，再跑检查，返回每一条违规
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tabId = await eda.dmt_EditorControl.openDocument(b.schematic.page[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tabId, 60000);
const saved = await eda.sch_Document.save();
const consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
const verbose = await eda.sch_Drc.check(true, false, true);
const passed = await eda.sch_Drc.check(true, false, false);
return { saved, consistent, passed, count: verbose.length, violations: verbose };
