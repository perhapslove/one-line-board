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
// getGeometry 只给焊盘。封装里画在多层（layerId 12）上的 FILL 是挖孔（DRC 里叫 Slot Region，导出 Gerber 时进不镀铜钻孔文件），
// getGeometry 不报，要读封装源码才看得到（04 板：麦克风封装自带一个 ø0.40 mm 的进音孔，就是这样漏看的）。
const cutouts = []; const vias = [];
// 封装里自带的过孔（VIA）getGeometry 也不报（06 板：DRV8833 的 TSSOP-16-EP 封装散热焊盘里自带 4 个，没看到，和自己打的散热过孔撞了孔距）。
try {
  const src = await eda.lib_Footprint.getDocumentSource(fpUuid, fpLib);
  for (const line of String(src || '').split('\n')) {
    if (line.startsWith('{"type":"VIA"')) {
      const v = JSON.parse(line.split('||')[1].replace(/\|$/, ''));
      vias.push({ x: r(v.centerX), y: r(v.centerY), hole: r(v.holeDiameter), diameter: r(v.viaDiameter), net: v.netName || '' });
      continue;
    }
    if (!line.startsWith('{"type":"FILL"')) continue;
    const body = JSON.parse(line.split('||')[1].replace(/\|$/, ''));
    if (body.layerId !== 12) continue;
    const path = body.path; const flat = Array.isArray(path[0]) ? path[0] : path;
    if (flat[0] === 'CIRCLE') cutouts.push({ shape: 'CIRCLE', x: r(flat[1]), y: r(flat[2]), diameter: r(2 * flat[3]) });
    else cutouts.push({ shape: 'POLYGON', path: JSON.stringify(path).slice(0, 200) });
  }
} catch (e) { cutouts.push({ error: String(e && e.message || e) }); }
return {
  cutouts, vias,
  device: d.name, lcsc: op['Supplier Part'] || d.supplierId, manufacturer: d.manufacturer || op['Manufacturer'],
  footprint: (d.footprint && d.footprint.name) || d.footprintName, footprintUuid: fpUuid,
  bodyBBox: g.bodyBBox && Object.fromEntries(Object.entries(g.bodyBBox).map(([k, v]) => [k, r(v)])),
  pads: g.pads.map(q => ({ pad: String(q.padNumber), shape: q.shape, type: q.type, x: r(q.x), y: r(q.y), rot: q.rotation, w: r(q.width), h: r(q.height),
    layers: q.layerIds, hole: q.holeType || null, holeDiameter: r(q.holeDiameter), plated: q.plated }))
    .sort((x, y) => x.pad.localeCompare(y.pad, undefined, { numeric: true })),
};
