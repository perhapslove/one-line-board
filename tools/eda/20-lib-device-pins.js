// 从元件库里读一颗候选料的引脚表（不往工程里放任何东西，只读）。
// --args {"lcsc":"C47773"}  按立创编号取（推荐，精确）
// --args {"name":"RT9013-33GB"}  按器件名搜；必须正好有一条名字完全相同的，否则把搜到的列出来让人挑
// 返回：器件名、厂家、立创编号、封装名、符号的每只引脚 [引脚号, 引脚名]。引脚来自 LIB_Symbol.getGeometry。
// 局限：多子部件的符号只读第一个部件。
const a = __CLI__.args; let d = null; let found = null;
if (a.lcsc) {
  d = await eda.lib_Device.getByLcscIds(a.lcsc);
  if (Array.isArray(d)) d = d[0];
  if (!d || !d.uuid) throw new Error('元件库里按立创编号找不到 ' + a.lcsc);
  // getByLcscIds 返回的是摘要，封装名、符号名是空的；再按器件名搜一次，用同一个 uuid 的那条补全
  try { const hit = (await eda.lib_Device.search(d.name, undefined, undefined, undefined, 10, 1)).find(x => x.uuid === d.uuid); if (hit) d = hit; } catch (e) {}
} else {
  const items = await eda.lib_Device.search(a.name, undefined, undefined, undefined, 10, 1);
  found = items.map(x => ({ name: x.name, lcsc: x.otherProperty && x.otherProperty['Supplier Part'], manufacturer: x.manufacturer, footprint: x.footprint && x.footprint.name }));
  const exact = items.filter(x => x.name === a.name);
  if (exact.length !== 1) throw new Error('按名字搜到 ' + exact.length + ' 条完全同名的，定不下来。搜到的有：' + JSON.stringify(found) + '。请改用立创编号。');
  d = exact[0];
}
const symUuid = (d.symbol && d.symbol.uuid) || d.symbolUuid; const symLib = (d.symbol && d.symbol.libraryUuid) || d.libraryUuid;
if (!symUuid) throw new Error('这颗料没有符号信息');
const g = await eda.lib_Symbol.getGeometry(symUuid, symLib);
if (!g || !Array.isArray(g.pins)) throw new Error('读不到符号的引脚（getGeometry 返回空）');
const op = d.otherProperty || {};
return {
  device: d.name, manufacturer: d.manufacturer || op['Manufacturer'], mpn: op['Manufacturer Part'] || d.manufacturerId, lcsc: op['Supplier Part'] || d.supplierId,
  footprint: (d.footprint && d.footprint.name) || d.footprintName, symbol: (d.symbol && d.symbol.name) || d.symbolName, datasheet: op['Datasheet'],
  deviceUuid: d.uuid, symbolUuid: symUuid, libraryUuid: d.libraryUuid, editorVersion: eda.sys_Environment.getEditorCurrentVersion(),
  pins: g.pins.map(q => ({ pin: String(q.pinNumber), name: q.pinName }))
        .sort((x, y) => x.pin.localeCompare(y.pin, undefined, { numeric: true })),
};
