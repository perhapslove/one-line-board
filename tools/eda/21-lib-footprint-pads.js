// 从元件库里读一颗料的封装：每个焊盘的编号、形状、大小、层、有没有孔、孔镀不镀铜（只读，不往工程里放任何东西）。
// --args {"lcsc":"C5656610"}
// 为什么要有它：底部进音的麦克风要在板上开进音孔，有的封装自带这个孔，有的没有；带定位孔的接口座，孔镀不镀铜决定了极速布线引擎会不会贴着它走。
// 这些在放到板上之前就该知道。坐标是封装自身坐标系（mil，原点在封装锚点，没有叠加器件的旋转）。
// 接口：LIB_Footprint.getGeometry（4.1.91 起有，标 beta）。收藏库、扩展库不支持，查不到返回 undefined。
const a = __CLI__.args;
let d = await eda.lib_Device.getByLcscIds(a.lcsc);
if (Array.isArray(d)) d = d[0];
if (!d || !d.uuid) throw new Error('元件库里按立创编号找不到 ' + a.lcsc);
try { const hit = (await eda.lib_Device.search(d.name, undefined, undefined, undefined, 10, 1)).find(x => x.uuid === d.uuid); if (hit) d = hit; } catch (e) {}
const fpUuid = (d.footprint && d.footprint.uuid) || d.footprintUuid; const fpLib = (d.footprint && d.footprint.libraryUuid) || d.libraryUuid;
if (!fpUuid) throw new Error('这颗料没有封装信息');
const g = await eda.lib_Footprint.getGeometry(fpUuid, fpLib);
if (!g || !Array.isArray(g.pads)) throw new Error('读不到封装的几何信息（getGeometry 返回空）');
const r = v => (typeof v === 'number' ? Math.round(v * 100) / 100 : v);
const op = d.otherProperty || {};
return {
  device: d.name, lcsc: op['Supplier Part'] || d.supplierId, manufacturer: d.manufacturer || op['Manufacturer'],
  footprint: (d.footprint && d.footprint.name) || d.footprintName, footprintUuid: fpUuid,
  bodyBBox: g.bodyBBox && Object.fromEntries(Object.entries(g.bodyBBox).map(([k, v]) => [k, r(v)])),
  pads: g.pads.map(q => ({ pad: String(q.padNumber), shape: q.shape, type: q.type, x: r(q.x), y: r(q.y), rot: q.rotation, w: r(q.width), h: r(q.height),
    layers: q.layerIds, hole: q.holeType || null, holeDiameter: r(q.holeDiameter), plated: q.plated }))
    .sort((x, y) => x.pad.localeCompare(y.pad, undefined, { numeric: true })),
};
