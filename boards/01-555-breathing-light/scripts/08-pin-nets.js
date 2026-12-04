// 专项验证：读出指定器件（按位号）每个引脚接在哪个网络上
// 数据来源：SCH_Netlist.getNetlist('JLCEDA')，返回 JSON，components[*].pinInfoMap[引脚号] = { name, number, net }
await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
const nl = JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const want = __CLI__.args.designator;
const comp = Object.values(nl.components).find(c => c.props.Designator === want);
if (!comp) throw new Error('网表里找不到位号 ' + want);
return {
  designator: want, device: comp.props.DeviceName, lcsc: comp.props['Supplier Part'], footprint: comp.props.FootprintName,
  pins: Object.values(comp.pinInfoMap).map(q => ({ pin: q.number, name: q.name, net: q.net }))
       .sort((a, b) => String(a.pin).localeCompare(String(b.pin), undefined, { numeric: true })),
};
