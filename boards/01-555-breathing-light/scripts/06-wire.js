// 连线：给每个要接的引脚画一小段引出线，并把网络名写在线上；同名的线在电气上就是连在一起的。
// 引脚坐标一律现读（getGeometry），不自己算。有意不接的脚设成「非连接」。
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const ctx = { projectId: p.uuid, schematicName: b.schematic.name, pageName: b.schematic.page[0].name };
const { ids, nets, stub, partial } = __CLI__.args;   // partial=true 表示这次只连 ids 里列出的器件   // ids: {位号: 图元ID}
const L = stub || 20;
const seen = new Set(); const made = []; const nc = []; const problems = [];
for (const ref of Object.keys(ids)) {
  const g = await eda.sch_SourcePin.getGeometry({ ...ctx, primitiveId: ids[ref] });
  if (!g.ok) { problems.push({ ref, e: g.error }); continue; }
  for (const pin of g.value) {
    const key = ref + '.' + pin.pinNumber; seen.add(key);
    const want = nets[key];
    if (!want) { problems.push({ key, e: '网表里没有这只脚' }); continue; }
    const [net, expectName] = want;
    if (expectName && expectName !== pin.pinName) { problems.push({ key, e: `引脚名对不上：期望 ${expectName}，库里是 ${pin.pinName}` }); continue; }
    if (net === 'NC') {
      const r = await eda.sch_SourcePin.setNoConnect({ ...ctx, primitiveId: ids[ref], pinId: pin.pinId, noConnect: true });
      nc.push({ key, ok: r.ok, e: r.error }); continue;
    }
    const s = String(pin.side).toLowerCase();
    const end = s === 'left' ? [pin.x - L, pin.y] : s === 'right' ? [pin.x + L, pin.y] : s === 'top' ? [pin.x, pin.y + L] : s === 'bottom' ? [pin.x, pin.y - L] : null;
    if (!end) { problems.push({ key, e: '不认识的引脚朝向 ' + pin.side }); continue; }
    const r = await eda.sch_SourcePrimitiveWire.add({ ...ctx, line: [pin.x, pin.y, end[0], end[1]], net });
    if (!r.ok) problems.push({ key, e: r.error }); else made.push({ key, net: r.value.net, id: r.value.primitiveId, from: [pin.x, pin.y], to: end });
  }
}
if (!partial) for (const key of Object.keys(nets)) if (!seen.has(key)) problems.push({ key, e: '网表里有、器件上没有这只脚' });
if (problems.length) throw new Error('连线有问题：' + JSON.stringify(problems));
const persisted = await eda.sch_SourceDocument.waitForPersistReady({ projectId: ctx.projectId, timeoutMs: 60000 });
return { wires: made.length, noConnect: nc, persisted, made };
