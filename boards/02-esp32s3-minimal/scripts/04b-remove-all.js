// 把第一次试放的器件全部删掉（因为最下面一排压到了图纸右下角的标题栏，要整体上移重放）
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const ctx = { projectId: p.uuid, schematicName: b.schematic.name, pageName: b.schematic.page[0].name };
let ok = 0; const bad = [];
for (const id of __CLI__.args.ids) {
  const r = await eda.sch_SourcePrimitiveComponent.remove({ ...ctx, primitiveId: id, withWires: true });
  if (r.ok) ok++; else bad.push({ id, e: r.error });
}
return { ok, bad };
