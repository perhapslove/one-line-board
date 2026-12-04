// 探测：编辑器版本、是否客户端、是否半离线、可写目录、元件库是否就绪
// 每一项单独 try，这样能看出是哪一个接口在当前模式下不让调用
const out = {};
const tryIt = async (k, fn) => { try { out[k] = await fn(); } catch (e) { out[k + '_ERR'] = String(e && e.message || e); } };
await tryIt('version', () => eda.sys_Environment.getEditorCurrentVersion());
await tryIt('isClient', () => eda.sys_Environment.isClient());
await tryIt('isHalfOffline', () => eda.sys_Environment.isHalfOfflineMode());
await tryIt('projectsPaths', () => eda.sys_FileSystem.getProjectsPaths());
await tryIt('edaPath', () => eda.sys_FileSystem.getEdaPath());
await tryIt('librariesPaths', () => eda.sys_FileSystem.getLibrariesPaths());
await tryIt('systemLib', () => eda.lib_LibrariesList.getSystemLibraryUuid());
await tryIt('libsReady', () => eda.lib_LibrariesList.getLibrariesReadyState());
await tryIt('projectCount', async () => (await eda.dmt_Project.getAllProjectsUuid()).length);
return out;
