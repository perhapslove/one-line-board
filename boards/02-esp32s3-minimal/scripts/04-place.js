// 把选好的器件按表放到原理图上（Source API，不需要图页在前台），放完马上读回每个引脚的编号、名字、坐标
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const ctx = { projectId: p.uuid, schematicName: b.schematic.name, pageName: b.schematic.page[0].name };
const LIB = await eda.lib_LibrariesList.getSystemLibraryUuid();
const placed = [];
for (const it of __CLI__.args.parts) {
  const r = await eda.sch_SourcePrimitiveComponent.add({ ...ctx, libraryUuid: LIB, name: it.name, x: it.x, y: it.y, designator: it.ref, rotation: it.rot, mirror: false });
  if (!r.ok) { placed.push({ ref: it.ref, name: it.name, error: r.error }); continue; }
  const id = r.value.primitiveId;
  const g = await eda.sch_SourcePin.getGeometry({ ...ctx, primitiveId: id });
  placed.push({ ref: it.ref, name: it.name, id, value: r.value,
    bbox: g.ok && g.value[0] ? g.value[0].bodyBBox : null,
    pins: g.ok ? g.value.map(q => ({ pinId: q.pinId, n: q.pinNumber, name: q.pinName, x: q.x, y: q.y, side: q.side, len: q.length, dir: q.direction })) : g.error });
}
const persisted = await eda.sch_SourceDocument.waitForPersistReady({ projectId: ctx.projectId, timeoutMs: 60000 });
return { ctx, placed, persisted };
