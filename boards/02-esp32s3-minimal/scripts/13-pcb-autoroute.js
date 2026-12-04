// 自动布线：启动作业后每秒查一次状态，直到完成/失败；完成后保存 PCB，统计走线、过孔数量和还没连上的飞线
const p = await eda.dmt_Project.getCurrentProjectInfo();
const b = p.data.find(d => d.itemType === 'Board');
const tab = await eda.dmt_EditorControl.openDocument(b.pcb.uuid);
await eda.dmt_EditorControl.waitForDocumentReady(tab, 60000);
const opt = (__CLI__.args && __CLI__.args.optimization != null) ? __CLI__.args.optimization : 1;
// 第 2 级加的三个可选参数：ignoreNets（这次不布的网络，比如 GND 留给铺铜）、RoutingNets（只布这些网络）、existingPrimitiveMode（'keep' 保留已有走线 / 'remove' 推倒重布）
const props = { optimization: opt };
for (const k of ['ignoreNets', 'RoutingNets', 'existingPrimitiveMode']) if (__CLI__.args && __CLI__.args[k] != null) props[k] = __CLI__.args[k];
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
const out = { jobId, props, status, seconds: Math.round((Date.now() - t0) / 1000), trace, log };
if (status.state === 'completed') {
  out.saved = await eda.pcb_Document.save();
  out.lines = (await eda.pcb_PrimitiveLine.getAllPrimitiveId()).length;
  out.vias = (await eda.pcb_PrimitiveVia.getAllPrimitiveId()).length;
  try { const rl = await eda.pcb_Document.getRatlines(); out.ratlines = Array.isArray(rl) ? rl.length : rl; } catch (e) { out.ratlinesErr = String(e && e.message || e); }
}
return out;
