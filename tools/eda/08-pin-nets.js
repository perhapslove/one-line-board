// 读工程：读出指定器件（按位号）的型号、立创编号、封装，和每只引脚接在哪个网络上。
// 数据来源：SCH_Netlist.getNetlist('JLCEDA')，返回 JSON，components[*].pinInfoMap[引脚号] = { name, number, net }
// --args {"designator":"U1"}
const p = await eda.dmt_Project.getCurrentProjectInfo();
if (!p) throw new Error('没有当前工程');
const b = p.data.find(d => d.itemType === 'Board');
const tabId = await eda.dmt_EditorControl.openDocument(b.schematic.page[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tabId, 60000);
const consistent = await eda.sch_Document.waitForAllDocsConsistent({ timeoutMs: 60000 });
const nl = JSON.parse(await eda.sch_Netlist.getNetlist('JLCEDA'));
const want = __CLI__.args.designator;
const comp = Object.values(nl.components).find(c => c.props.Designator === want);
if (!comp) throw new Error('网表里找不到位号 ' + want);
return {
  designator: want, device: comp.props.DeviceName, manufacturer: comp.props.Manufacturer, lcsc: comp.props['Supplier Part'], footprint: comp.props.FootprintName,
  consistent: consistent && consistent.ok,
  pins: Object.values(comp.pinInfoMap).map(q => ({ pin: q.number, name: q.name, net: q.net }))
       .sort((a, b) => String(a.pin).localeCompare(String(b.pin), undefined, { numeric: true })),
};
