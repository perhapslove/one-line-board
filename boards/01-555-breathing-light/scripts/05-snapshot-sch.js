// 可选：先删掉指定器件（args.removeIds），再打开原理图图页、等画面刷新、导出整页 PNG
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const ctx = { projectId: p.uuid, schematicName: b.schematic.name, pageName: b.schematic.page[0].name };
const out = { removed: [] };
for (const id of (__CLI__.args.removeIds || [])) {
  const r = await eda.sch_SourcePrimitiveComponent.remove({ ...ctx, primitiveId: id, withWires: true });
  out.removed.push(r);
}
const tabId = await eda.dmt_EditorControl.openDocument(b.schematic.page[0].uuid);
out.docReady = await eda.dmt_EditorControl.waitForDocumentReady(tabId, 60000);
out.consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
const png = await eda.sch_ManufactureData.getPngFile('sch', { width: 3000 });
if (!png) throw new Error('getPngFile 返回空');
const dst = __CLI__.args.dst;
try { await eda.sys_FileSystem.deleteFileInFileSystem(dst, true); } catch (e) {}
out.saved = await eda.sys_FileSystem.saveFileToFileSystem(dst, png, undefined);
out.png = { name: png.name, size: png.size, type: png.type };
return out;
