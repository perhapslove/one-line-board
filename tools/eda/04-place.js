// 放器件：把器件表（parts.json）里的器件按坐标放到原理图上（Source API，不需要图页在前台），放完马上读回每只引脚的编号、名字、坐标。
// --args {"parts":[{"ref":"U1","name":"<元件库里的器件名>","x":…,"y":…,"rot":0}, …], "replace":true}
// replace=true 时，图上已有同位号的器件会连同它的引出线一起删掉再重放，所以这一步可以重复跑。
// 返回里的 offGrid 列出坐标不是 5 的整数倍的引脚：这种脚 ERC 会报「不在网格上」，要回去挪器件坐标（01 板的红色 LED 踩过）。
const p = await eda.dmt_Project.getCurrentProjectInfo();
if (!p) throw new Error('没有当前工程');
const b = p.data.find(d => d.itemType === 'Board');
const ctx = { projectId: p.uuid, schematicName: b.schematic.name, pageName: b.schematic.page[0].name };
const LIB = await eda.lib_LibrariesList.getSystemLibraryUuid();
const placed = []; const errors = []; const removed = []; const offGrid = [];
for (const it of __CLI__.args.parts) {
  const old = await eda.sch_SourcePrimitiveComponent.get({ ...ctx, designator: it.ref });
  if (old.ok && old.value) {
    if (!__CLI__.args.replace) { errors.push({ ref: it.ref, error: '图上已经有这个位号了' }); continue; }
    const id = old.value.primitiveId || old.value.id;
    const rm = await eda.sch_SourcePrimitiveComponent.remove({ ...ctx, primitiveId: id, withWires: true });
    if (!rm.ok) { errors.push({ ref: it.ref, error: rm.error }); continue; }
    removed.push(it.ref);
  }
  const r = await eda.sch_SourcePrimitiveComponent.add({ ...ctx, libraryUuid: LIB, name: it.name, x: it.x, y: it.y, designator: it.ref, rotation: it.rot, mirror: false });
  if (!r.ok) { errors.push({ ref: it.ref, name: it.name, error: r.error }); continue; }
  const id = r.value.primitiveId;
  const g = await eda.sch_SourcePin.getGeometry({ ...ctx, primitiveId: id });
  if (!g.ok) { errors.push({ ref: it.ref, name: it.name, error: g.error }); continue; }
  for (const q of g.value) if (Math.abs(q.x / 5 - Math.round(q.x / 5)) > 1e-6 || Math.abs(q.y / 5 - Math.round(q.y / 5)) > 1e-6) offGrid.push({ pin: it.ref + '.' + q.pinNumber, x: q.x, y: q.y });
  placed.push({ ref: it.ref, name: it.name, id, bbox: g.value[0] ? g.value[0].bodyBBox : null,
    pins: g.value.map(q => ({ pinId: q.pinId, n: q.pinNumber, name: q.pinName, x: q.x, y: q.y, side: q.side, len: q.length, dir: q.direction })) });
}
const persisted = await eda.sch_SourceDocument.waitForPersistReady({ projectId: ctx.projectId, timeoutMs: 60000 });
return { ctx, wanted: __CLI__.args.parts.length, placedCount: placed.length, removed, errors, offGrid, persisted, placed };
