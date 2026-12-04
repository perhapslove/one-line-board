// 连线：给每只要接的引脚画一小段引出线，并把网络名写在线上；同名的线在电气上就是连在一起的。
// 引脚坐标一律现读（getGeometry），不自己算。有意不接的脚（网络名写 NC）设成「非连接」。
// --args {"nets":{"U1.1":["VBUS","VIN"], …}, "stub":20, "refs":["U1", …]}
//   nets：位号.引脚号 → [网络名, 期望的引脚名]。期望的引脚名非空时会和元件库符号上的名字比，对不上就整步不做。
//   refs：这次要连的位号（一般是器件表里的全部位号）。按位号去图上找器件，不依赖上一步的返回。
// 先把全部引脚核一遍（第一遍只读不写），有任何问题就报错停下，一根线都不画；这样失败后可以直接改表重跑。
const p = await eda.dmt_Project.getCurrentProjectInfo();
if (!p) throw new Error('没有当前工程');
const b = p.data.find(d => d.itemType === 'Board');
const ctx = { projectId: p.uuid, schematicName: b.schematic.name, pageName: b.schematic.page[0].name };
const { nets, stub, refs } = __CLI__.args;
const L = stub || 20;
const seen = new Set(); const todo = []; const problems = [];
for (const ref of refs) {
  const c = await eda.sch_SourcePrimitiveComponent.get({ ...ctx, designator: ref });
  if (!c.ok || !c.value) { problems.push({ ref, e: '图上找不到这个位号' }); continue; }
  const id = c.value.primitiveId || c.value.id;
  const g = await eda.sch_SourcePin.getGeometry({ ...ctx, primitiveId: id });
  if (!g.ok) { problems.push({ ref, e: g.error }); continue; }
  for (const pin of g.value) {
    const key = ref + '.' + pin.pinNumber; seen.add(key);
    const want = nets[key];
    if (!want) { problems.push({ key, e: '连接表里没有这只脚（库符号上的名字是 ' + pin.pinName + '）' }); continue; }
    const [net, expectName] = want;
    if (expectName && expectName !== pin.pinName) { problems.push({ key, e: `引脚名对不上：连接表里写的是 ${expectName}，库符号上是 ${pin.pinName}` }); continue; }
    if (net === 'NC') { todo.push({ key, id, pinId: pin.pinId, nc: true }); continue; }
    const s = String(pin.side).toLowerCase();
    const end = s === 'left' ? [pin.x - L, pin.y] : s === 'right' ? [pin.x + L, pin.y] : s === 'top' ? [pin.x, pin.y + L] : s === 'bottom' ? [pin.x, pin.y - L] : null;
    if (!end) { problems.push({ key, e: '不认识的引脚朝向 ' + pin.side }); continue; }
    todo.push({ key, net, from: [pin.x, pin.y], to: end });
  }
}
for (const key of Object.keys(nets)) if (!seen.has(key)) problems.push({ key, e: '连接表里有这只脚，器件上没有' });
if (problems.length) throw new Error('连线前核对没过，一根线都没画：' + JSON.stringify(problems));
const made = []; const nc = []; const failed = [];
for (const t of todo) {
  if (t.nc) {
    const r = await eda.sch_SourcePin.setNoConnect({ ...ctx, primitiveId: t.id, pinId: t.pinId, noConnect: true });
    if (r.ok) nc.push(t.key); else failed.push({ key: t.key, e: r.error });
    continue;
  }
  const r = await eda.sch_SourcePrimitiveWire.add({ ...ctx, line: [t.from[0], t.from[1], t.to[0], t.to[1]], net: t.net });
  if (r.ok) made.push({ key: t.key, net: r.value.net, id: r.value.primitiveId }); else failed.push({ key: t.key, e: r.error });
}
const persisted = await eda.sch_SourceDocument.waitForPersistReady({ projectId: ctx.projectId, timeoutMs: 60000 });
return { pins: todo.length, wires: made.length, noConnect: nc, failed, persisted, made };
