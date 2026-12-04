// 3D 预览：打开 PCB 的 3D 预览标签页，等它加载（器件 3D 模型要从网上取，多等几秒），截图存盘
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const out = {};
const t3d = await eda.dmt_EditorControl.openPcb3DPreview(tab);
out.t3d = t3d;
if (!t3d) throw new Error('openPcb3DPreview 返回空，3D 预览没打开');
out.ready = await eda.dmt_EditorControl.waitForDocumentReady(t3d, 60000);
const wait = ms => new Promise((res, rej) => { if (!eda.sys_Timer.setTimeoutTimer('w3d-' + Date.now(), ms, res)) rej(new Error('timer')); });
await wait(__CLI__.args.waitMs || 15000);
try { out.engine = await eda.pcb_3DPreview.getEngineInfo(); } catch (e) { out.engineErr = String(e && e.message || e); }
try { out.camera = await eda.pcb_3DPreview.getCamera(); } catch (e) { out.cameraErr = String(e && e.message || e); }
const img = await eda.dmt_EditorControl.getCurrentRenderedAreaImage(t3d);
if (!img) throw new Error('3D 预览截图为空');
try { await eda.sys_FileSystem.deleteFileInFileSystem(__CLI__.args.dst, true); } catch (e) {}
out.saved = [img.size, await eda.sys_FileSystem.saveFileToFileSystem(__CLI__.args.dst, img, undefined)];
return out;
