// 选型：用模糊搜索 search()，每个关键词取前 N 条；返回立创编号、封装、符号等
const out = [];
for (const q of __CLI__.args.queries) {
  try {
    const items = await eda.lib_Device.search(q.wd, undefined, undefined, undefined, q.limit || 5, 1);
    out.push({ wd: q.wd, n: items.length, devices: items.map(d => ({
      uuid: d.uuid, lib: d.libraryUuid, name: d.name,
      sym: d.symbol && d.symbol.name, fp: d.footprint && d.footprint.name,
      m3d: d.model3D && d.model3D.name,
      desc: (d.description || '').slice(0, 60),
      other: d.otherProperty,
    })) });
  } catch (e) { out.push({ wd: q.wd, err: String(e && e.message || e), code: e && e.code, details: e && e.details }); }
}
return out;
