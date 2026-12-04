// 收尾：把 PCB 和原理图各存一次，等磁盘上的工程文件写完。关会话之前调。
const p = await eda.dmt_Project.getCurrentProjectInfo();
if (!p) throw new Error('没有当前工程');
const b = p.data.find(d => d.itemType === 'Board');
const out = {};
try { const t = await eda.dmt_EditorControl.openDocument(b.pcb.uuid); await eda.dmt_EditorControl.waitForDocumentReady(t, 60000); out.pcbSaved = await eda.pcb_Document.save(); } catch (e) { out.pcbErr = String(e && e.message || e); }
try { const t = await eda.dmt_EditorControl.openDocument(b.schematic.page[0].uuid); await eda.dmt_EditorControl.waitForDocumentReady(t, 60000); out.schSaved = await eda.sch_Document.save(); } catch (e) { out.schErr = String(e && e.message || e); }
out.persisted = await eda.sch_SourceDocument.waitForPersistReady({ projectId: p.uuid, timeoutMs: 60000 });
return out;
