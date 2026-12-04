// 选型第一轮：到系统元件库（立创商城库）里按关键词批量搜索，每个词取前几条
// 关键词从命令行 --args 传入：{"queries":[{"wd":"TP4056","limit":5}, ...]}
const groups = await eda.lib_Device.batchSearchDevices({ queries: __CLI__.args.queries });
return groups.map(g => ({
  wd: g.wd, total: g.total,
  devices: g.devices.map(d => ({
    uuid: d.uuid, title: d.title,
    lcsc: d.attributes['Supplier Part'], mfr: d.attributes['Manufacturer'],
    mpn: d.attributes['Manufacturer Part'], value: d.attributes['Value'],
    pkg: d.attributes['Supplier Footprint'] || d.attributes['Package'],
    cls: d.attributes['JLCPCB Part Class'] || d.attributes['LCSC Part Class'],
    fp: d.footprint && d.footprint.name, sym: d.symbol && d.symbol.name,
    desc: (d.description || '').slice(0, 80),
  })),
}));
