// PCB 设计规则检查（DRC）：线距、线宽、孔、板边、以及「PCB 的连接关系和原理图是否一致」；顺手存一张 PCB 截图
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const out = {};
out.ruleName = await eda.pcb_Drc.getCurrentRuleConfigurationName();
out.passed = await eda.pcb_Drc.check(true, false, false);
try { out.detail = await eda.pcb_Drc.checkDetailed({ includeGroups: true }); } catch (e) { out.detailErr = String(e && e.message || e); }
try { const rl = await eda.pcb_Document.getRatlines(); out.ratlines = rl && rl.total; } catch (e) { out.ratlinesErr = String(e); }
if (__CLI__.args && __CLI__.args.shot) {
  await eda.pcb_Document.zoomToBoardOutline();
  const img = await eda.dmt_EditorControl.getCurrentRenderedAreaImage(tab);
  try { await eda.sys_FileSystem.deleteFileInFileSystem(__CLI__.args.shot, true); } catch (e) {}
  out.shot = [img && img.size, await eda.sys_FileSystem.saveFileToFileSystem(__CLI__.args.shot, img, undefined)];
}
return out;
