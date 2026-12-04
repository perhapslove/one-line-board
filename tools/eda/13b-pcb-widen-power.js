// 把电源网络的走线加粗：--args {"nets":["3V3","VBUS"],"width":20}。自动布线全板一个线宽（10 mil），电源线要走大电流，事后加粗。
// 加粗后必须重跑 DRC；如果报间距错误，用 {"width":10} 再跑一次就改回去了。
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const { nets, width } = __CLI__.args; const out = { changed: 0, byNet: {}, widths: {} };
// 坑：改线宽后，编辑器会把首尾相接的同宽线段合并，旧的图元 ID 就失效了（报 Cannot read properties of undefined (reading 'isAsync')）。
// 所以每一轮都重新取一遍全部走线，改到没有需要改的为止。
out.errors = 0;
// 坑（04 板）：极速引擎在细间距的芯片里面会故意走比默认线宽更细的「颈缩」线段（04 板功放两只电源脚之间那一段只有 5 mil）。
// 原来这里把它们也加粗到 20，报间距后再退回 fallback（10 mil），比原来还粗，退不干净。所以比 fallback 还细的线段是引擎有意为之，不加粗、不动。
const fallback0 = __CLI__.args.fallback || 10;
out.necksKept = (await eda.pcb_PrimitiveLine.getAll()).filter(l => (l.getState_Layer() === 1 || l.getState_Layer() === 2) && nets.includes(l.getState_Net()) && l.getState_LineWidth() < fallback0 - 0.01).length;
for (let round = 0; round < 20; round++) {
  const todo = (await eda.pcb_PrimitiveLine.getAll()).filter(l => (l.getState_Layer() === 1 || l.getState_Layer() === 2) && nets.includes(l.getState_Net()) && Math.abs(l.getState_LineWidth() - width) > 0.01 && l.getState_LineWidth() >= fallback0 - 0.01);
  if (!todo.length) break;
  for (const l of todo) {
    try { await eda.pcb_PrimitiveLine.modify(l.getState_PrimitiveId(), { lineWidth: width }); out.changed++; out.byNet[l.getState_Net()] = (out.byNet[l.getState_Net()] || 0) + 1; }
    catch (e) { out.errors++; }
  }
}
// 加粗后有的线段会离旁边的焊盘太近。做法：跑 DRC，把报「间距」的那几段电源线改回原来的宽度（args.fallback，默认 10），再跑，直到没有间距错误。
const fallback = __CLI__.args.fallback || 10; out.reverted = [];
for (let round = 0; round < 6; round++) {
  const d = await eda.pcb_Drc.checkDetailed({ includeGroups: true, includeItems: true });
  const bad = new Set();
  for (const v of d.violations || []) if (v.errorType === 'Safe Spacing') for (const k of ['obj1', 'obj2']) if (v[k + 'Type'] === 'Track') bad.add(v[k]);
  if (!bad.size) break;
  for (const id of bad) {
    try { const l = await eda.pcb_PrimitiveLine.get(id); if (l && nets.includes(l.getState_Net())) { await eda.pcb_PrimitiveLine.modify(id, { lineWidth: fallback }); out.reverted.push({ id, net: l.getState_Net(), from: [Math.round(l.getState_StartX()), Math.round(l.getState_StartY())], to: [Math.round(l.getState_EndX()), Math.round(l.getState_EndY())] }); } }
    catch (e) { out.errors++; }
  }
}
for (const l of await eda.pcb_PrimitiveLine.getAll()) { const layer = l.getState_Layer(); if (layer === 1 || layer === 2) { const k = l.getState_Net() + '@' + Math.round(l.getState_LineWidth()); if (nets.includes(l.getState_Net())) out.widths[k] = (out.widths[k] || 0) + 1; } }
out.passed = await eda.pcb_Drc.check(true, false, false);
try {
  const d = await eda.pcb_Drc.checkDetailed({ includeGroups: true, includeItems: true });
  out.groups = d.groups.filter(g => g.count).map(g => ({ name: g.name, count: g.count }));
  // 剩下的间距错误是什么对什么、在哪：退不干净时好知道是不是加粗造成的（比如「线到孔」就不是，是布线时线从不镀铜的孔上穿过去了）
  out.spacingLeft = (d.violations || []).filter(v => v.errorType === 'Safe Spacing').slice(0, 10)
    .map(v => ({ a: v.obj1Type, b: v.obj2Type, x: Math.round(v.position.x * 10) / 10, y: Math.round(v.position.y * 10) / 10, layers: v.layerIds, rule: v.ruleName }));
} catch (e) { out.detailErr = String(e && e.message || e); }
out.saved = await eda.pcb_Document.save();
return out;
