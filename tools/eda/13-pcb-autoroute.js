// 自动布线：启动作业后每秒查一次状态，直到完成/失败；完成后保存 PCB，统计走线、过孔数量和还没连上的飞线（按网络分开数）。
// --args 都是可选的：
//   optimization（默认 1 = 优先布通率；0 = 优先速度；2 = 极速引擎，这时布线配置写在 engineConfig 里，ignoreNets / RoutingNets 不起作用）
//   engineConfig：极速引擎的配置（跳过哪些网络写 skipNets，层怎么用写 layers），字段以 lceda-pro doc api --class-name IPCB_AutoRouteEngineConfig 为准
//   ignoreNets：这次不布的网络（比如 GND 留给铺铜）
//   RoutingNets：只布这些网络（比如铺铜后单独补布 GND）
//   existingPrimitiveMode：'keep' 保留已有走线 / 'remove' 推倒重布
//   rebuildPours：true 时布完重建一遍铜皮（补布 GND 之后要做）
//   countOnly：true 时不布线，只数现在的走线、过孔和飞线
const p = await eda.dmt_Project.getCurrentProjectInfo();
if (!p) throw new Error('没有当前工程');
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const A = __CLI__.args || {};
let out = { countOnly: true };
if (!A.countOnly) {
  const props = { optimization: A.optimization != null ? A.optimization : 1 };
  for (const k of ['ignoreNets', 'RoutingNets', 'existingPrimitiveMode', 'engineConfig', 'layers']) if (A[k] != null) props[k] = A[k];
  const { jobId } = await eda.pcb_Document.startAutoRouting(props);
  let status; const t0 = Date.now(); const trace = [];
  for (;;) {
    status = await eda.pcb_Document.getAutoJobStatus(jobId);
    if (!status) throw new Error('作业不存在 ' + jobId);
    if (trace.length < 40) trace.push([Math.round((Date.now() - t0) / 1000), status.state, status.progress]);
    if (['completed', 'failed', 'canceled'].includes(status.state)) break;
    await new Promise((res, rej) => { if (!eda.sys_Timer.setTimeoutTimer('poll-' + jobId + '-' + Date.now(), 1000, res)) rej(new Error('定时器没排上')); });
  }
  let log = await eda.pcb_Document.getAutoJobLog(jobId);
  if (log && Array.isArray(log.logs)) log = { n: log.logs.length, tail: log.logs.slice(-6).map(x => x.message) };   // 日志很长，只留最后几行
  out = { jobId, props, state: status.state, status, seconds: Math.round((Date.now() - t0) / 1000), trace, log };
  if (status.state === 'completed') {
    if (A.rebuildPours) { try { out.rebuild = await eda.pcb_PrimitivePour.rebuildAllCopperRegions(); } catch (e) { out.rebuildErr = String(e && e.message || e); } }
    out.saved = await eda.pcb_Document.save();
  }
}
out.lines = (await eda.pcb_PrimitiveLine.getAllPrimitiveId()).length;
out.vias = (await eda.pcb_PrimitiveVia.getAllPrimitiveId()).length;
// 飞线 = 还没连上的连接。分页读完，按网络数。
const byNet = {}; let total = 0; let cursor; let guard = 0;
do {
  const rl = await eda.pcb_Document.getRatlines(cursor ? { cursor, limit: 200 } : { limit: 200 });
  for (const it of (rl && rl.items) || []) { const n = it.net || it.netName || ''; byNet[n] = (byNet[n] || 0) + 1; total++; }
  cursor = rl && rl.hasMore ? rl.nextCursor : null;
} while (cursor && ++guard < 100);
out.ratlines = total; out.ratlinesByNet = byNet;
return out;
