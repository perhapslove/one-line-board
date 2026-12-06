#!/usr/bin/env python3
"""one-line-board 统一入口：给一个板子目录，按固定顺序把「三张表 → 生产文件」跑完，每一步过闸门。

  python3 tools/olb.py run <板子目录> --fresh          从建工程开始整块重做
  python3 tools/olb.py run <板子目录> --from pcb-place  从某一步接着跑到底
  python3 tools/olb.py run <板子目录> --only drc        只跑某一步
  python3 tools/olb.py steps                            列出全部步骤
  python3 tools/olb.py search "AP2112K-3.3TRG1"         到编辑器元件库里搜料
  python3 tools/olb.py libpins C51118 C967633           读元件库里几颗料的符号引脚表（写连接表之前先看一眼）
  python3 tools/olb.py libfp C5656610                   读元件库里几颗料的封装焊盘：大小、有没有孔、孔镀不镀铜（布局之前先看一眼）
  python3 tools/olb.py pins <板子目录> U1               读工程里一颗器件的型号、封装、每只脚接到哪
  python3 tools/olb.py compare <板子目录> U1 --lcsc C47773   给一颗候选替代料，逐脚比对
  python3 tools/olb.py samepinout <questions.jsonl>     用 SamePinout 考题回归逐脚比对的判定
  python3 tools/selftest.py                             不开编辑器的自测（表和配置是否自洽）

只依赖 Python 3 标准库和嘉立创 EDA 专业版自带的命令行（lceda-pro / easyeda-pro）。
任何一道闸门不过就停下，用大白话说卡在哪，退出码非零。
原始返回存在板子目录的 _raw/（不进版本库）；整理过的结果存在 evidence/（进版本库）。"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EDA = os.path.join(HERE, "eda")
sys.path.insert(0, HERE)
import pincmp  # noqa: E402

MIN_VERSION = (4, 1, 118)   # waitForAllDocsConsistent 从这一版才有
MIL = 0.0254                # 1 mil = 0.0254 mm

STEPS = [
    ("detect", "探测客户端"),
    ("project", "建工程"),
    ("place", "放器件"),
    ("wire", "连线"),
    ("erc", "电气规则检查 ERC"),
    ("gate1", "关卡一：逐脚对账"),
    ("checks-sch", "板级检查（原理图阶段）"),
    ("pcb-import", "原理图导入 PCB"),
    ("pcb-place", "PCB 布局和板框"),
    ("route", "自动布线"),
    ("widen", "电源线加粗"),
    ("pour", "铺铜"),
    ("route-gnd", "补布地线并重建铜皮"),
    ("drc", "设计规则检查 DRC"),
    ("checks-pcb", "板级检查（PCB 阶段）"),
    ("export", "导出生产文件"),
    ("shots", "截图"),
]
STEP_NAMES = [s for s, _ in STEPS]
STEP_TITLE = dict(STEPS)


class Fail(Exception):
    """一道闸门没过。why 是给人看的大白话；numbers 是这一步读到的关键数字。"""

    def __init__(self, why, numbers=None, evidence=None):
        super().__init__(why)
        self.why, self.numbers, self.evidence = why, numbers or {}, evidence or []


def now():
    return datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def find_cli():
    for name in ([os.environ["OLB_CLI"]] if os.environ.get("OLB_CLI") else []) + ["lceda-pro", "easyeda-pro"]:
        path = shutil.which(name)
        if path:
            return name
    return None


class Eda:
    """对嘉立创 EDA 命令行的薄包装：每条命令都看最外层的 ok。只关自己开的会话。"""

    def __init__(self):
        self.cli = find_cli()
        self.opened = []     # 这次运行里自己开的会话

    def run(self, *args, timeout=120):
        if not self.cli:
            raise Fail("找不到嘉立创 EDA 的命令行（lceda-pro 或 easyeda-pro 都不在 PATH 上）。"
                       "请先装嘉立创 EDA 专业版 4.1.118 以上的桌面客户端，并按官方 easyeda-cli Skill 的探测脚本确认命令可用；"
                       "命令不叫这两个名字时用环境变量 OLB_CLI 指定。")
        r = subprocess.run([self.cli, *args], capture_output=True, text=True, timeout=timeout)
        out = r.stdout.strip()
        try:
            return json.loads(out)
        except Exception:  # noqa: BLE001
            return {"ok": False, "error": {"code": "NOT_JSON", "message": (out or r.stderr.strip())[:500]}}

    def version(self):
        r = subprocess.run([self.cli, "--help"], capture_output=True, text=True, timeout=60)
        head = (r.stdout.strip().splitlines() or [""])[0]
        m = re.search(r"(\d+)\.(\d+)\.(\d+)", head)
        return head, tuple(int(x) for x in m.groups()) if m else None

    def sessions(self):
        r = self.run("session", "list")
        return r.get("value") or [] if r.get("ok") else []

    def open(self, path=None):
        args = ["open"] + (["--path", path] if path else [])
        r = self.run(*args, timeout=180)
        if not r.get("ok"):
            raise Fail(f"打不开编辑器窗口：{r.get('error')}")
        sid = r["value"]["sessionId"]
        self.opened.append(sid)
        return sid

    def close(self, sid):
        if sid in self.opened:
            self.run("session", "close", "--session", sid, "--destroy", "true")
            self.opened.remove(sid)

    def invoke(self, sid, script, args=None, timeout_ms=60000):
        cmd = ["invoke", "--session", sid, "--code-file", script, "--timeout", str(timeout_ms)]
        if args is not None:
            cmd += ["--args", json.dumps(args, ensure_ascii=False)]
        return self.run(*cmd, timeout=timeout_ms / 1000 + 60)


class Board:
    """一块板：目录、配置、三张表、运行状态。"""

    def __init__(self, bdir):
        self.dir = os.path.abspath(bdir)
        if not os.path.isfile(self.p("board.json")):
            raise Fail(f"{bdir} 里没有 board.json，这不是一个板子目录")
        self.cfg = self.load("board.json")
        self.raw = self.p("_raw")
        os.makedirs(self.raw, exist_ok=True)
        os.makedirs(self.p("evidence"), exist_ok=True)
        self.state_path = os.path.join(self.raw, "state.json")
        self.state = json.load(open(self.state_path, encoding="utf-8")) if os.path.isfile(self.state_path) else {}

    def p(self, *parts):
        return os.path.join(self.dir, *parts)

    def rel(self, path):
        return os.path.relpath(path, self.dir)

    def load(self, name):
        return json.load(open(self.p(name), encoding="utf-8"))

    def save_state(self):
        json.dump(self.state, open(self.state_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    def project_file(self):
        d = self.p("project")
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.endswith(".eprj3"):
                    return os.path.join(d, f)
        return None

    def scrub(self, text):
        """写进 evidence/ 之前，把本机路径换掉：公开仓库里不留绝对路径。"""
        return (text.replace(self.dir, "<板子目录>").replace(ROOT, "<仓库>")
                .replace(os.path.expanduser("~"), "~"))


class Runner:
    def __init__(self, board, opts):
        self.b, self.o, self.eda = board, opts, Eda()
        self.sid = None
        self.console = []
        self.results = {}
        ev = self.b.p("evidence", "steps.jsonl")
        if os.path.isfile(ev) and not opts.fresh:
            for line in open(ev, encoding="utf-8"):
                if line.strip():
                    r = json.loads(line)
                    self.results[r["step"]] = r

    # ---------- 会话 ----------
    def session(self):
        if self.sid:
            return self.sid
        alive = {s["sessionId"] for s in self.eda.sessions() if s.get("status", "alive") == "alive"}
        sid = self.b.state.get("session")
        if sid and sid in alive:
            self.sid = sid
            if self.b.state.get("openedByOlb") and sid not in self.eda.opened:
                self.eda.opened.append(sid)   # 上一次 --keep-open 留下的窗口，也是这个工具开的
            return sid
        prj = self.b.project_file()
        if not prj:
            raise Fail("板子目录里还没有工程（project/*.eprj3）。先跑建工程这一步：--from project，或整块重做加 --fresh")
        sid = self.eda.open(prj.replace(os.sep, "/"))
        # 踩过的坑：刚 open --path 完马上发命令会报「没有当前工程」，所以轮询到读得出工程为止
        for _ in range(15):
            time.sleep(2)
            r = self.eda.invoke(sid, os.path.join(EDA, "03-context.js"))
            if r.get("ok") and r["value"].get("projectId"):
                break
        else:
            raise Fail(f"工程打开了，但 30 秒内一直读不到当前工程：{r.get('error')}")
        self.sid = sid
        self.b.state.update(session=sid, openedByOlb=True)
        self.b.save_state()
        return sid

    def invoke(self, script, args=None, raw=None, timeout_ms=60000, board_script=False):
        path = self.b.p(script) if board_script else os.path.join(EDA, script)
        r = self.eda.invoke(self.session(), path, args, timeout_ms)
        if raw:
            json.dump(r, open(os.path.join(self.b.raw, raw + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        if not r.get("ok"):
            e = r.get("error") or {}
            raise Fail(f"编辑器里的脚本 {os.path.basename(script)} 报错：{e.get('code')}：{e.get('message')}",
                       evidence=[f"_raw/{raw}.json"] if raw else [])
        return r["value"]

    def reopen(self):
        """存盘、关掉会话，下一条命令会重新打开磁盘上的工程。
        为什么要有它：铺铜的重建是异步的，会话里紧接着读到的飞线偶尔是旧的（01 板实测遇到过一次：
        会话里读到 1 根地线没连上，重开工程后是 0，DRC 也是 0）。反过来也验证过：真删掉一段走线再重开，飞线和 DRC 都报得出来。
        所以拿不准时以「重开磁盘上的工程后读到的」为准，最后那道 DRC 一律这样读。"""
        if not self.sid:
            return
        self.eda.invoke(self.sid, os.path.join(EDA, "19-save-all.js"), None, 120000)
        self.eda.close(self.sid)
        self.b.state.pop("session", None)
        self.b.save_state()
        self.sid = None

    def finish_session(self):
        if not self.sid:
            return
        try:
            self.eda.invoke(self.sid, os.path.join(EDA, "19-save-all.js"))
        except Exception:  # noqa: BLE001
            pass
        if self.o.keep_open:
            self.say(f"  （按 --keep-open 留着编辑器窗口，会话号 {self.sid}）")
            return
        self.eda.close(self.sid)
        self.b.state.pop("session", None)
        self.b.save_state()
        self.sid = None

    # ---------- 各步 ----------
    def step_detect(self):
        head, ver = self.eda.version() if self.eda.cli else ("", None)
        if not self.eda.cli:
            self.eda.run("--help")   # 触发「找不到命令行」的说明
        if not ver or ver < MIN_VERSION:
            raise Fail(f"客户端版本是「{head}」，这套流程要 {'.'.join(map(str, MIN_VERSION))} 以上（要用到写入后的等待屏障）。请升级嘉立创 EDA 专业版。")
        mode = (self.eda.run("mode", "query").get("value") or {}).get("mode")
        doctor = self.eda.run("doctor").get("value") or {}
        nums = {"cli": self.eda.cli, "version": ".".join(map(str, ver)), "mode": mode, "connected": doctor.get("connected"),
                "versionMatch": doctor.get("versionMatch")}
        if mode not in ("HALF_OFFLINE", "OFFLINE"):
            raise Fail(f"客户端现在是 {mode} 模式。这套流程在半离线模式下跑（工程存本机，不用登录）。"
                       f"请在客户端里切到半离线模式后重跑；在线模式不能用命令切，本工具也不会替你登录。", nums)
        if doctor.get("connected") and doctor.get("versionMatch") is False:
            raise Fail("命令行和正在运行的编辑器版本对不上，请重启编辑器。", nums)
        return {"numbers": nums}

    def step_project(self):
        prj = self.b.project_file()
        nums = {}
        if prj and not self.o.fresh:
            nums["created"] = False
        else:
            if prj:
                bak = os.path.join(self.b.raw, "project-prev-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
                shutil.move(self.b.p("project"), bak)
                nums["previousProjectMovedTo"] = self.b.rel(bak)
            nums.update(self.create_project())
            self.b.state.update(wired=False)
            self.b.state.pop("session", None)
            self.b.save_state()
        ctx = self.invoke("03-context.js", raw="02-project-context")
        nums.update(boards=ctx.get("boards"), schematic=ctx.get("schematicName"), pages=len(ctx.get("pages") or []),
                    pcb=(ctx.get("pcb") or [None])[0], projectFile=self.b.rel(self.b.project_file()))
        if ctx.get("boards") != 1:
            raise Fail(f"工程里有 {ctx.get('boards')} 套板子，应该正好 1 套。这是「新建工程多出一套板子」那个坑，"
                       f"请在编辑器里删掉多余的那套，或加 --fresh 重建。", nums, ["_raw/02-project-context.json"])
        return {"numbers": nums, "evidence": ["_raw/02-project-create.json", "_raw/02-project-context.json", nums["projectFile"]]}

    def create_project(self):
        """建工程是会失败、要重试的两处之一：名字重复，或者多出一套板子。最多试 3 次。"""
        pc = self.b.cfg["project"]
        last = None
        for attempt in range(1, 4):
            suffix = "" if attempt == 1 else f"-r{attempt}"
            sid = self.eda.open()
            try:
                time.sleep(2)
                r = self.eda.invoke(sid, os.path.join(EDA, "02-create-project.js"),
                                    {"friendlyName": pc["friendlyName"] + suffix, "name": pc["name"] + suffix,
                                     "description": pc.get("description", "")}, 120000)
            finally:
                self.eda.close(sid)
            json.dump(r, open(os.path.join(self.b.raw, "02-project-create.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            if not r.get("ok"):
                last = f"第 {attempt} 次：{(r.get('error') or {}).get('message')}"
                continue
            v = r["value"]
            src = None
            for root in v.get("projectsPaths") or []:
                for cand in (root + (v.get("name") or ""), os.path.join(root, v.get("friendlyName") or "")):
                    if os.path.isdir(cand) and any(f.endswith(".eprj3") for f in os.listdir(cand)):
                        src = cand
            if not src:
                last = f"第 {attempt} 次：工程建了，但在客户端的工程目录里找不到它的文件夹"
                continue
            if v.get("boards") != 1:
                bad = os.path.join(self.b.raw, f"failed-project-{attempt}-" + datetime.datetime.now().strftime("%H%M%S"))
                shutil.move(src, bad)
                last = f"第 {attempt} 次：建出来有 {v.get('boards')} 套板子（应该 1 套）"
                continue
            time.sleep(1)
            shutil.move(src, self.b.p("project"))   # 工程只能先建在客户端的工程目录，再搬到板子目录
            return {"created": True, "attempts": attempt, "waitedForDefaultBoard_s": v.get("waitedSeconds"),
                    "selfCreatedBoard": bool(v.get("selfCreatedBoard")), "duplicateBoardRemoved": bool(v.get("removedOwn"))}
        raise Fail(f"建工程试了 3 次都没成。{last}。原始返回在 _raw/02-project-create.json。", evidence=["_raw/02-project-create.json"])

    def step_place(self):
        parts = self.b.load("parts.json")["parts"]
        v = self.invoke("04-place.js", {"parts": [{k: p[k] for k in ("ref", "name", "x", "y", "rot")} for p in parts], "replace": True},
                        raw="03-place", timeout_ms=300000)
        self.b.state.update(wired=False)
        self.b.save_state()
        nums = {"wanted": v["wanted"], "placed": v["placedCount"], "replaced": len(v["removed"]), "errors": len(v["errors"]),
                "offGridPins": len(v["offGrid"])}
        if v["errors"] or v["placedCount"] != v["wanted"]:
            lines = "；".join(f"{e['ref']}（{e.get('name', '')}）：{json.dumps(e['error'], ensure_ascii=False)[:160]}" for e in v["errors"][:6])
            raise Fail(f"器件表里有 {len(v['errors'])} 颗没放上去：{lines}。多半是器件名和元件库里的不完全一样，"
                       f"用 python3 tools/olb.py search \"型号\" 重新查，把 parts.json 里的 name 改成搜到的原样。", nums, ["_raw/03-place.json"])
        note = ""
        if v["offGrid"]:
            note = "有引脚不在 5 的整数倍坐标上（ERC 可能报「不在网格上」）：" + "、".join(f"{o['pin']}@({o['x']},{o['y']})" for o in v["offGrid"][:8])
        return {"numbers": nums, "evidence": ["_raw/03-place.json"], "note": note}

    def step_wire(self):
        if self.b.state.get("wired"):
            raise Fail("这个工程的线已经连过了，再连一遍会重复。要改连接请改 nets.json 后从放器件重跑（会先删掉旧器件和它们的线）：--from place")
        parts = self.b.load("parts.json")["parts"]
        nets = self.b.load("nets.json")["nets"]
        v = self.invoke("06-wire.js", {"nets": nets, "stub": (self.b.cfg.get("schematic") or {}).get("stub", 20),
                                       "refs": [p["ref"] for p in parts]}, raw="04-wire", timeout_ms=300000)
        nums = {"pins": v["pins"], "wires": v["wires"], "noConnect": len(v["noConnect"]), "failed": len(v["failed"]), "netsTable": len(nets)}
        self.b.state.update(wired=True)
        self.b.save_state()
        if v["failed"] or v["pins"] != len(nets):
            raise Fail(f"连线时有 {len(v['failed'])} 只脚没成功：{json.dumps(v['failed'][:5], ensure_ascii=False)}。"
                       f"改好后从放器件重跑：--from place", nums, ["_raw/04-wire.json"])
        return {"numbers": nums, "evidence": ["_raw/04-wire.json"]}

    def step_erc(self):
        v = self.invoke("07-erc.js", raw="05-erc", timeout_ms=180000)
        nums = {"violations": v["count"], "passed": v["passed"], "saved": v["saved"]}
        if v["count"] != 0 or v["passed"] is not True:
            by_rule = {}
            for x in v.get("violations") or []:
                by_rule.setdefault(x.get("rule") or "?", []).extend(q.get("name") or "?" for q in x.get("primitives") or [])
            known = {"NETOBJECTONGRID": "不在网格上"}
            head = "；".join(f"{known.get(r, r)}（{r}）：{'、'.join(sorted(set(n))[:8])}" for r, n in by_rule.items())
            nums["byRule"] = {r: len(n) for r, n in by_rule.items()}
            raise Fail(f"电气规则检查报了 {v['count']} 条。{head}。常见原因：有脚悬空没写进 nets.json、"
                       f"两个输出接在一起、引脚不在网格上（挪 parts.json 里那颗器件的坐标，让它的引脚落回网格）。"
                       f"改表后从放器件重跑：--from place", nums, ["_raw/05-erc.json"])
        return {"numbers": nums, "evidence": ["_raw/05-erc.json"]}

    def step_gate1(self):
        os.makedirs(self.b.p("outputs", "netlist"), exist_ok=True)
        self.invoke("09-export-sch.js", {"dir": self.b.p("outputs").replace(os.sep, "/") + "/"}, raw="06-export-sch", timeout_ms=180000)
        nl_path = self.b.p("outputs", "netlist", "netlist-jlceda.json")
        if not os.path.isfile(nl_path):
            raise Fail("原理图网表没导出来（outputs/netlist/netlist-jlceda.json 不存在）", evidence=["_raw/06-export-sch.json"])
        got = pincmp.load_netlist(nl_path)
        parts = self.b.load("parts.json")["parts"]
        nets = self.b.load("nets.json")["nets"]
        rows, mism = pincmp.gate1(got, nets)
        text = pincmp.gate1_text(rows, mism, nets, got)
        open(self.b.p("evidence", "gate1-whole-board.txt"), "w", encoding="utf-8").write(text)
        json.dump({ref: {"device": c["device"], "lcsc": c["lcsc"], "pins": {n: c["pins"][n] for n in sorted(c["pins"], key=pincmp.pin_key)}}
                   for ref, c in sorted(got.items())},
                  open(self.b.p("outputs", "netlist", "pin-to-net.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        want_refs = {p["ref"] for p in parts}
        lcsc_bad = [f"{p['ref']}：表里 {p['lcsc']}，工程里 {got[p['ref']]['lcsc']}" for p in parts
                    if p.get("lcsc") and p["ref"] in got and got[p["ref"]]["lcsc"] != p["lcsc"]]
        nums = {"pins": len(rows), "mismatches": len(mism), "components": len(got), "componentsWanted": len(parts),
                "lcscChecked": sum(1 for p in parts if p.get("lcsc")), "lcscMismatches": len(lcsc_bad)}
        ev = ["evidence/gate1-whole-board.txt", "outputs/netlist/netlist-jlceda.json", "outputs/netlist/pin-to-net.json", "outputs/schematic.png"]
        if mism:
            head = "；".join(f"{m['pin']} 想接 {m['want']}、实际接到 {m['got'] or '（空）'}" for m in mism[:8])
            raise Fail(f"逐脚对账有 {len(mism)} 只脚和设计意图不一样：{head}。全表在 evidence/gate1-whole-board.txt。"
                       f"改 nets.json 后从放器件重跑：--from place", nums, ev)
        if set(got) != want_refs:
            raise Fail(f"工程里的器件和器件表对不上：多了 {sorted(set(got) - want_refs)}，少了 {sorted(want_refs - set(got))}", nums, ev)
        if lcsc_bad:
            raise Fail("放上去的料和器件表里写的立创编号不一样（同一个器件名可能对应好几家）：" + "；".join(lcsc_bad[:6]), nums, ev)
        return {"numbers": nums, "evidence": ev}

    def run_checks(self, stage):
        checks = [c for c in self.b.cfg.get("checks") or [] if c.get("stage") == stage]
        if not checks:
            return {"numbers": {"checks": 0}, "note": "这块板没有配这一阶段的检查"}
        nums, ev = {"checks": len(checks)}, []
        for c in checks:
            name = c["name"]
            if c["type"] == "python":
                env = dict(os.environ, OLB_TOOLS=HERE, PYTHONIOENCODING="utf-8")
                r = subprocess.run([sys.executable, c["script"], *c.get("args", [])], cwd=self.b.dir, capture_output=True, text=True, env=env, timeout=300)
                out = r.stdout
                open(os.path.join(self.b.raw, f"check-{name}.txt"), "w", encoding="utf-8").write(out + ("\n[stderr]\n" + r.stderr if r.stderr else ""))
                if c.get("evidence"):
                    open(self.b.p(c["evidence"]), "w", encoding="utf-8").write(self.b.scrub(out))
                    ev.append(c["evidence"])
                last = (out.strip().splitlines() or ["（没有输出）"])[-1]
                nums[name] = last
                if r.returncode != 0:
                    raise Fail(f"板级检查「{c.get('title', name)}」没过：{last}" + (f"（{r.stderr.strip()[-300:]}）" if r.stderr.strip() else ""), nums, ev)
            else:
                v = self.invoke(c["script"], c.get("args") or {}, raw=f"check-{name}", timeout_ms=180000, board_script=True)
                keep = {k: v.get(k) for k in (c.get("numbers") or [k for k, x in v.items() if isinstance(x, (int, float, str, bool))])}
                keep["pass"] = v.get("pass")
                path = f"evidence/check-{name}.json"
                open(self.b.p(path), "w", encoding="utf-8").write(self.b.scrub(json.dumps(v, ensure_ascii=False, indent=1)) + "\n")
                ev.append(path)
                nums[name] = keep
                if v.get("pass") is not True:
                    raise Fail(f"板级检查「{c.get('title', name)}」没过：{json.dumps(keep, ensure_ascii=False)}。完整读数在 {path}。", nums, ev)
        return {"numbers": nums, "evidence": ev}

    def step_checks_sch(self):
        return self.run_checks("schematic")

    def step_checks_pcb(self):
        return self.run_checks("pcb")

    def step_pcb_import(self):
        v = self.invoke("10-pcb-import.js", {"doImport": True}, raw="07-pcb-import", timeout_ms=180000)
        want = {p["ref"] for p in self.b.load("parts.json")["parts"]}
        got = {c["ref"] for c in v["list"]}
        nums = {"components": v["n"], "componentsWanted": len(want), "nets": len(v.get("nets") or [])}
        if got != want:
            raise Fail(f"导入 PCB 后器件对不上：PCB 上多了 {sorted(got - want)}，少了 {sorted(want - got)}。"
                       f"少了的一般是那颗料在元件库里没有封装。", nums, ["_raw/07-pcb-import.json"])
        return {"numbers": nums, "evidence": ["_raw/07-pcb-import.json"]}

    def outline(self):
        return self.b.cfg["pcb"]["outline_mil"]

    @staticmethod
    def via_offsets(g):
        """pcb.vias 一组过孔相对焊盘中心的偏移：写 at_mil（[[dx, dy], …] 逐个给）或 dx_mil × dy_mil（网格）。"""
        return [tuple(a) for a in g["at_mil"]] if g.get("at_mil") else [(dx, dy) for dx in g["dx_mil"] for dy in g["dy_mil"]]

    def footprint_via_nets(self, raw):
        """封装自带的过孔接上它所在焊盘的网络（06 板：DRV8833 封装的散热焊盘里自带 4 个不带网络的过孔，DRC 报焊盘和过孔间距）。
        放器件、自动布线（会清掉再重建过孔）、铺铜之前各做一次。返回给报告的数字。"""
        v = self.invoke("12c-pcb-footprint-via-nets.js", raw=raw, timeout_ms=180000)
        return {"footprintVias": v.get("footprintVias"), "footprintViasNetted": len(v.get("netted") or []), "footprintViasLeftEmpty": len(v.get("leftEmpty") or [])}

    def step_pcb_place(self):
        place = self.b.load("pcb-layout.json")["place"]
        keepouts = self.b.cfg["pcb"].get("keepouts") or []
        holes = self.b.cfg["pcb"].get("holes") or []
        texts = self.b.cfg["pcb"].get("texts") or []
        v = self.invoke("12-pcb-place.js", {"place": place, "board": self.outline(), "drawOutline": True, "reset": True, "keepouts": keepouts,
                                            "holes": holes, "texts": texts}, raw="08-pcb-place", timeout_ms=180000)
        ol = self.outline()
        nums = {"moved": v["moved"], "wanted": len(place), "missingInLayout": len(v["missing"]), "notOnPcb": len(v["notOnPcb"]),
                "board_mm": f"{(ol[2] - ol[0]) * MIL:.2f} x {(ol[3] - ol[1]) * MIL:.2f}", "cleared": v.get("cleared")}
        if keepouts:
            nums.update(keepoutsWanted=len(keepouts), keepoutsMade=len(v.get("keepouts") or []))
        if v["missing"] or v["notOnPcb"] or v["moved"] != len(place):
            raise Fail(f"布局表和 PCB 上的器件对不上：PCB 上有、表里没有 {v['missing']}；表里有、PCB 上没有 {v['notOnPcb']}。改 pcb-layout.json。",
                       nums, ["_raw/08-pcb-place.json"])
        if keepouts and (v.get("keepoutErrors") or len(v.get("keepouts") or []) != len(keepouts)):
            raise Fail(f"board.json 里配了 {len(keepouts)} 块禁止区域，只建出 {len(v.get('keepouts') or [])} 块："
                       f"{json.dumps(v.get('keepoutErrors'), ensure_ascii=False)[:300]}。检查 pcb.keepouts 每一项的 layer、rules、ref、pad 或 rect_mil。",
                       nums, ["_raw/08-pcb-place.json"])
        if holes:
            nums.update(holesWanted=len(holes), holesMade=len(v.get("holes") or []), holesRemovedFirst=v.get("holesRemoved"))
            if v.get("holeErrors") or len(v.get("holes") or []) != len(holes):
                raise Fail(f"board.json 里配了 {len(holes)} 个要开的孔，只建出 {len(v.get('holes') or [])} 个："
                           f"{json.dumps(v.get('holeErrors'), ensure_ascii=False)[:300]}。检查 pcb.holes 每一项的 pad（写成 位号.焊盘号）和 diameter_mil。",
                           nums, ["_raw/08-pcb-place.json"])
        if texts:
            nums.update(textsWanted=len(texts), textsMade=len(v.get("texts") or []), textsRemovedFirst=v.get("textsRemoved"))
            if v.get("textErrors") or len(v.get("texts") or []) != len(texts):
                raise Fail(f"board.json 里配了 {len(texts)} 处丝印文字，只建出 {len(v.get('texts') or [])} 处："
                           f"{json.dumps(v.get('textErrors'), ensure_ascii=False)[:300]}。检查 pcb.texts 每一项的 text、layer、at_mil 或 pad。",
                           nums, ["_raw/08-pcb-place.json"])
        nums.update(self.footprint_via_nets("08-pcb-place-fpvias"))
        return {"numbers": nums, "evidence": ["_raw/08-pcb-place.json", "_raw/08-pcb-place-fpvias.json"]}

    def step_route(self):
        """自动布线是会失败、要重试的另一处。每次先清掉旧线再布。
        实测布线器每次的结果不一样（同一份布局，这次剩 IO38、下次剩 USB_DN），所以没布通就再试，试满 maxAttempts 次；
        只有连续两次连线数、过孔数、剩下的网络都一模一样时才提前停（说明再试也是同一个结果）。
        试过、没有采用的做法（03 板）：剩 2 根时不推倒重来，保留已有的线、用 RoutingNets 只列那 2 个网络再布一遍。
        结果那 2 根还是没连上，而且没列出的 GND 也被布了 36 处（RoutingNets 没有把范围限制住），所以没有做进这里。"""
        rt = self.b.cfg["routing"]
        gnd, by_pour = rt["gndNet"], rt.get("gndByPour", False)
        args = self.route_args(skip=[gnd] if by_pour else [])
        prev, nums, v = None, {}, None
        for attempt in range(1, int(rt.get("maxAttempts", 3)) + 1):
            self.invoke("12b-pcb-clear-routes.js", raw=f"09-route-clear-{attempt}", timeout_ms=120000)
            v = self.invoke("13-pcb-autoroute.js", args, raw=f"09-route-{attempt}", timeout_ms=900000)
            by_net = v.get("ratlinesByNet") or {}
            unrouted = v.get("ratlines", 0) - (by_net.get(gnd, 0) if by_pour else 0)
            nums = {"engine": rt.get("engine", "completion"), "attempts": attempt, "state": v.get("state"), "seconds": v.get("seconds"), "lines": v.get("lines"), "vias": v.get("vias"),
                    "unrouted": unrouted, "gndLeftForPour": by_net.get(gnd, 0) if by_pour else 0, "skipGnd": by_pour}
            self.say(f"    第 {attempt} 次布线：{v.get('state')}，{v.get('seconds')} 秒，{v.get('lines')} 段线、{v.get('vias')} 个过孔，没连上 {unrouted} 根"
                     + (f"（{json.dumps({n: k for n, k in by_net.items() if not (by_pour and n == gnd)}, ensure_ascii=False)}）" if unrouted else ""))
            if v.get("state") == "completed" and unrouted == 0:
                nums.update(self.footprint_via_nets("09-route-fpvias"))
                return {"numbers": nums, "evidence": [f"_raw/09-route-{attempt}.json", "_raw/09-route-fpvias.json"]}
            sig = (v.get("state"), v.get("lines"), v.get("vias"), json.dumps(by_net, sort_keys=True))
            if sig == prev:
                break
            prev = sig
        left = {n: k for n, k in (v.get("ratlinesByNet") or {}).items() if not (by_pour and n == gnd)}
        raise Fail(f"自动布线试了 {nums['attempts']} 次，还有 {nums['unrouted']} 根线没连上（{json.dumps(left, ensure_ascii=False)}）。"
                   f"两块板的经验：布不通是布局的问题，不是布线参数的问题。请改 pcb-layout.json："
                   f"给引脚密的器件两侧留出走线通道、别让小器件挡在引脚去排针的路上、接地留给铺铜（board.json 里 routing.gndByPour 设成 true），"
                   f"还不行就把 board.json 的 pcb.outline_mil 放大。改完从布局重跑：--from pcb-place",
                   nums, [f"_raw/09-route-{nums['attempts']}.json"])

    def route_args(self, skip):
        """按 board.json 的 routing.engine 组自动布线的参数。skip 是这一遍不布的网络（一般是留给铺铜的 GND）。
        completion（默认）：常规引擎、优先布通率（optimization 1），不布的网络走 ignoreNets。
        ultra-fast：客户端文档推荐命令行用的极速引擎（optimization 2），配置都在 engineConfig 里，不布的网络走 skipNets；
                    routing.engineConfig 里写的字段会原样并进去（字段见 lceda-pro doc api --class-name IPCB_AutoRouteEngineConfig）。"""
        rt = self.b.cfg["routing"]
        engine = rt.get("engine", "completion")
        if engine == "ultra-fast":
            cfg = dict(rt.get("engineConfig") or {})
            if skip:
                cfg["skipNets"] = sorted(set((cfg.get("skipNets") or []) + list(skip)))
            return {"optimization": 2, "existingPrimitiveMode": "remove", "engineConfig": cfg}
        if engine != "completion":
            raise Fail(f"board.json：routing.engine 只能是 completion 或 ultra-fast，现在是 {engine!r}")
        args = {"optimization": rt.get("optimization", 1), "existingPrimitiveMode": "remove"}
        if skip:
            args["ignoreNets"] = list(skip)
        return args

    def step_widen(self):
        rt = self.b.cfg["routing"]
        if not rt.get("powerNets"):
            return {"numbers": {"powerNets": 0}, "note": "这块板没有配要加粗的电源网络，全板一种线宽"}
        v = self.invoke("13b-pcb-widen-power.js", {"nets": rt["powerNets"], "width": rt.get("powerWidth_mil", 20),
                                                   "fallback": rt.get("fallbackWidth_mil", 10)}, raw="10-widen", timeout_ms=600000)
        clearance = sum(g["count"] for g in v.get("groups") or [] if "Clearance" in g["name"])
        nums = {"powerNets": rt["powerNets"], "changed": v.get("changed"), "revertedSegments": len(v.get("reverted") or []),
                "necksKept": v.get("necksKept"), "widths": v.get("widths"), "clearanceErrorsLeft": clearance}
        if clearance:
            left = v.get("spacingLeft") or []
            nums["spacingLeft"] = left
            holes = [x for x in left if "Slot" in (x.get("a") or "") + (x.get("b") or "") or "Hole" in (x.get("a") or "") + (x.get("b") or "")]
            hint = ("其中有「线到孔」的间距错误，这不是加粗造成的，是布线时线从器件的定位孔（不镀铜的孔）旁边穿过去了。"
                    "在 board.json 的 pcb.keepouts 里给那个孔配一块 no-wire 的禁止区域（两面都配），从布局重跑：--from pcb-place。" if holes else
                    "把 board.json 里的 routing.powerWidth_mil 调小，或把挤的地方在布局里拉开。")
            raise Fail(f"电源线加粗后还有 {clearance} 处间距错误没退干净：{json.dumps(left, ensure_ascii=False)[:400]}。{hint}",
                       nums, ["_raw/10-widen.json"])
        return {"numbers": nums, "evidence": ["_raw/10-widen.json"]}

    def step_pour(self):
        """两面铺地。board.json 配了 pcb.vias（06 板：散热焊盘下的过孔）时，先按表打过孔再铺：布线那一步会清掉板上所有过孔，所以只能在布线之后打。"""
        vias = self.b.cfg["pcb"].get("vias") or []
        fp = self.footprint_via_nets("11-pour-fpvias")
        vias = [dict(g, at_mil=[list(o) for o in self.via_offsets(g)]) for g in vias]
        v = self.invoke("15-pcb-pour.js", {"board": self.outline(), "net": self.b.cfg["routing"]["gndNet"], "vias": vias}, raw="11-pour", timeout_ms=300000)
        made = [m for m in v.get("made") or [] if m]
        nums = {"pours": len(made), "copperRegions": v.get("poured"), "ratlinesAfterPour": v.get("ratlines"), **fp}
        if vias:
            want = sum(len(g["at_mil"]) for g in vias)
            nums.update(viasWanted=want, viasMade=len(v.get("vias") or []), viasRemovedFirst=v.get("viasRemovedFirst"))
            if v.get("viaErrors") or len(v.get("vias") or []) != want:
                raise Fail(f"board.json 里配了 {want} 个过孔，只打出 {len(v.get('vias') or [])} 个：{json.dumps(v.get('viaErrors'), ensure_ascii=False)[:300]}。"
                           f"检查 pcb.vias 的 pad、net、hole_mil、diameter_mil", nums, ["_raw/11-pour.json"])
        if len(made) != 2 or not v.get("poured"):
            raise Fail(f"铺铜没铺出来（建了 {len(made)} 块，铺出的铜皮 {v.get('poured')} 片）：{v.get('rebuildErr', '')}", nums, ["_raw/11-pour.json"])
        return {"numbers": nums, "evidence": ["_raw/11-pour.json"]}

    def step_route_gnd(self):
        gnd = self.b.cfg["routing"]["gndNet"]
        v = self.invoke("13-pcb-autoroute.js", {"countOnly": True}, raw="12-route-gnd-before", timeout_ms=120000)
        before = v.get("ratlinesByNet") or {}
        nums = {"ratlinesBefore": v.get("ratlines", 0), "rerouted": False}
        ev = ["_raw/12-route-gnd-before.json"]
        if v.get("ratlines", 0) == 0:
            nums["ratlines"] = 0
            return {"numbers": nums, "evidence": ev, "note": "铺铜后已经全部连上，不用补布"}
        if set(before) - {gnd}:
            raise Fail(f"铺铜后还有不是 {gnd} 的线没连上：{json.dumps(before, ensure_ascii=False)}。从布线重跑：--from route", nums, ev)
        rt = self.b.cfg["routing"]
        if rt.get("engine", "completion") == "ultra-fast":
            # 极速引擎不认 RoutingNets：让它保留板上已有的线（这时信号线都已经布完），剩下没连上的只有 GND
            cfg = dict(rt.get("engineConfig") or {})
            cfg["skipNets"] = [n for n in cfg.get("skipNets") or [] if n != gnd]
            cfg["keepExisting"] = True
            gargs = {"optimization": 2, "existingPrimitiveMode": "keep", "engineConfig": cfg, "rebuildPours": True}
        else:
            gargs = {"optimization": rt.get("optimization", 1), "RoutingNets": [gnd], "existingPrimitiveMode": "keep", "rebuildPours": True}
        v = self.invoke("13-pcb-autoroute.js", gargs, raw="12-route-gnd", timeout_ms=900000)
        nums.update(rerouted=True, state=v.get("state"), seconds=v.get("seconds"), lines=v.get("lines"), vias=v.get("vias"), ratlines=v.get("ratlines"))
        ev.append("_raw/12-route-gnd.json")
        if v.get("state") == "completed" and v.get("ratlines", 0) != 0:
            # 会话里的飞线读数可能是旧的：重开磁盘上的工程再数一次，以这次为准
            self.reopen()
            v2 = self.invoke("13-pcb-autoroute.js", {"countOnly": True}, raw="12-route-gnd-recheck", timeout_ms=120000)
            nums.update(ratlinesInSession=v.get("ratlines"), recheckedAfterReopen=True, ratlines=v2.get("ratlines"))
            ev.append("_raw/12-route-gnd-recheck.json")
            v = dict(v, ratlines=v2.get("ratlines"))
        if v.get("state") != "completed" or v.get("ratlines", 0) != 0:
            raise Fail(f"铺铜够不着的 {nums['ratlinesBefore']} 处接地，补布之后还剩 {v.get('ratlines')} 处没连上。"
                       f"一般是接地焊盘被别的线围死了。在 pcb-layout.json 里把那附近的器件挪开一点，从布局重跑：--from pcb-place", nums, ev)
        return {"numbers": nums, "evidence": ev}

    def step_drc(self):
        shot = self.b.p("outputs", "pcb-2d.png")
        os.makedirs(self.b.p("outputs"), exist_ok=True)
        self.reopen()   # DRC 一律对着重新打开的、磁盘上的工程跑：这就是以后任何人打开这个工程会看到的结果
        v = self.invoke("14-pcb-drc.js", {"shot": shot.replace(os.sep, "/")}, raw="13-drc", timeout_ms=300000)
        d = v.get("detail") or {}
        groups = {g["name"]: g["count"] for g in d.get("groups") or [] if g.get("count")}
        total = d.get("totalCount")
        nums = {"rule": v.get("ruleName"), "passed": v.get("passed"), "state": d.get("state"), "total": total, "ratlines": v.get("ratlines"),
                "groupsWithErrors": groups, "onReopenedProject": True}
        ev = ["_raw/13-drc.json", "outputs/pcb-2d.png"]
        if v.get("passed") is not True or total != 0 or v.get("ratlines") != 0:
            raise Fail(f"设计规则检查没过：共 {total} 条（{json.dumps(groups, ensure_ascii=False)}），没连上的线 {v.get('ratlines')} 根。"
                       f"间距类的错一般要挪布局（--from pcb-place）；明细在 _raw/13-drc.json。", nums, ev)
        return {"numbers": nums, "evidence": ev}

    def step_export(self):
        out = self.b.p("outputs", "manufacturing")
        os.makedirs(out, exist_ok=True)
        v = self.invoke("16-export-manufacturing.js", {"dir": out.replace(os.sep, "/") + "/"}, raw="14-export", timeout_ms=600000)
        errs = {k: x for k, x in v.items() if k.endswith("_ERR")}
        # 踩过的坑：导出的 CSV 其实是 UTF-16，另存成 UTF-8
        for src, dst in (("bom-utf16.csv", "bom.csv"), ("pick-and-place-utf16.csv", "pick-and-place.csv")):
            sp = os.path.join(out, src)
            if os.path.isfile(sp):
                open(os.path.join(out, dst), "w", encoding="utf-8", newline="").write(open(sp, encoding="utf-16").read())
                os.remove(sp)
        want = ["gerber.zip", "bom.xlsx", "bom.csv", "pick-and-place.xlsx", "pick-and-place.csv", "board-3d.step"]
        nl = [f for f in os.listdir(out) if f.startswith("pcb-netlist")]
        missing = [f for f in want if not os.path.isfile(os.path.join(out, f)) or os.path.getsize(os.path.join(out, f)) == 0]
        if not nl:
            missing.append("pcb-netlist.*")
        nums = {"files": len(want) + len(nl) - len(missing), "missing": missing, "exportErrors": errs}
        ev = ["_raw/14-export.json"] + [f"outputs/manufacturing/{f}" for f in want + nl if f not in missing]
        if missing or errs:
            raise Fail(f"生产文件不齐：缺 {missing}；导出时报错 {json.dumps(errs, ensure_ascii=False)[:300]}", nums, ev)
        nums.update(self.inspect_outputs(out))
        parts = len(self.b.load("parts.json")["parts"])
        ol = self.outline()
        want_mm = [round((ol[2] - ol[0]) * MIL, 3), round((ol[3] - ol[1]) * MIL, 3)]
        problems = []
        if nums.get("gerberDrillFiles", 0) < 1:
            problems.append("Gerber 包里没有钻孔文件（.DRL）")
        if nums.get("bomParts") != parts:
            problems.append(f"BOM 里数出 {nums.get('bomParts')} 颗器件，器件表是 {parts} 颗")
        if nums.get("pickAndPlaceRows") != parts:
            problems.append(f"坐标文件有 {nums.get('pickAndPlaceRows')} 行，器件表是 {parts} 颗")
        got_mm = nums.get("gerberOutline_mm")
        if got_mm and (abs(got_mm[0] - want_mm[0]) > 0.3 or abs(got_mm[1] - want_mm[1]) > 0.3):
            problems.append(f"Gerber 板框是 {got_mm[0]} x {got_mm[1]} mm，配置里是 {want_mm[0]} x {want_mm[1]} mm")
        if problems:
            raise Fail("生产文件导出来了，但核对没过：" + "；".join(problems), nums, ev)
        return {"numbers": nums, "evidence": ev}

    @staticmethod
    def inspect_outputs(out):
        """解压核对：Gerber 包里有几个文件、几个钻孔文件、板框多大；BOM 几行几颗；坐标文件几行。"""
        nums = {}
        z = zipfile.ZipFile(os.path.join(out, "gerber.zip"))
        names = z.namelist()
        nums["gerberFiles"] = len(names)
        nums["gerberDrillFiles"] = sum(1 for n in names if n.upper().endswith(".DRL"))
        gko = [n for n in names if n.upper().endswith(".GKO")]
        if gko:
            txt = z.read(gko[0]).decode("ascii", "ignore")
            m = re.search(r"%FSLAX(\d)(\d)Y\d\d\*%", txt)
            if m and "%MOMM*%" in txt:
                div = 10 ** int(m.group(2))
                xs = [int(a) / div for a in re.findall(r"X(-?\d+)", txt)]
                ys = [int(a) / div for a in re.findall(r"Y(-?\d+)", txt)]
                if xs and ys:
                    nums["gerberOutline_mm"] = [round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3)]
        bom = [ln.split("\t") for ln in open(os.path.join(out, "bom.csv"), encoding="utf-8").read().splitlines() if ln.strip()]
        if bom and "Designator" in bom[0]:
            i = bom[0].index("Designator")
            nums["bomLines"] = len(bom) - 1
            nums["bomParts"] = sum(len([d for d in row[i].strip('"').split(",") if d.strip()]) for row in bom[1:] if len(row) > i)
        pnp = [ln for ln in open(os.path.join(out, "pick-and-place.csv"), encoding="utf-8").read().splitlines() if ln.strip()]
        nums["pickAndPlaceRows"] = max(len(pnp) - 1, 0)
        nums["step_MB"] = round(os.path.getsize(os.path.join(out, "board-3d.step")) / 1e6, 1)
        return nums

    def step_shots(self):
        dst = self.b.p("outputs", "pcb-3d.png")
        v = self.invoke("17-3d-preview.js", {"dst": dst.replace(os.sep, "/"), "waitMs": int((self.b.cfg.get("shots") or {}).get("wait3dMs", 20000))},
                        raw="15-3d", timeout_ms=240000)
        nums, missing = {}, []
        for f in ("schematic.png", "pcb-2d.png", "pcb-3d.png"):
            p = self.b.p("outputs", f)
            size = os.path.getsize(p) if os.path.isfile(p) else 0
            nums[f] = f"{size // 1024} KB"
            if size < 10 * 1024:
                missing.append(f)
        nums["cameraAdjustable"] = "cameraErr" not in v
        if missing:
            raise Fail(f"截图不齐或是空图：{missing}（原理图来自 gate1 这一步，2D 图来自 drc 这一步，3D 图来自这一步）", nums, ["_raw/15-3d.json"])
        return {"numbers": nums, "evidence": ["outputs/schematic.png", "outputs/pcb-2d.png", "outputs/pcb-3d.png"]}

    # ---------- 主循环与报告 ----------
    def say(self, text):
        """打到屏幕上，同时记下来；跑完整段存成 evidence/last-run.txt（换掉本机路径）。"""
        print(text, flush=True)
        self.console.append(text)

    def run(self, names):
        started = now()
        failed = None
        self.console = [f"# python3 tools/olb.py run {os.path.basename(self.b.dir)}" + (" --fresh" if self.o.fresh else "")
                        + (f" --from {self.o.from_}" if self.o.from_ else "") + (f" --to {self.o.to}" if self.o.to else "")
                        + (f" --only {self.o.only}" if self.o.only else "") + f"    （{started} 开始）"]
        for name in names:
            t0 = time.time()
            self.say(f"[{STEP_NAMES.index(name) + 1:>2}/{len(STEPS)}] {name}  {STEP_TITLE[name]} …")
            res = {"step": name, "title": STEP_TITLE[name], "ok": True, "numbers": {}, "evidence": [], "note": "", "why": ""}
            try:
                out = getattr(self, "step_" + name.replace("-", "_"))()
                res.update({k: out[k] for k in ("numbers", "evidence", "note") if out.get(k)})
            except Fail as f:
                res.update(ok=False, why=f.why, numbers=f.numbers, evidence=f.evidence)
            except subprocess.TimeoutExpired as e:
                res.update(ok=False, why=f"等编辑器返回超时了（{int(e.timeout)} 秒）。编辑器里的操作可能还在跑，稍后用 --only {name} 重试。")
            res.update(seconds=round(time.time() - t0, 1), time=now())
            res = json.loads(self.b.scrub(json.dumps(res, ensure_ascii=False)))
            self.results[name] = res
            with open(os.path.join(self.b.raw, "run-log.jsonl"), "a", encoding="utf-8") as f:
                f.write(json.dumps(res, ensure_ascii=False) + "\n")
            self.say(f"      {'过' if res['ok'] else '不过'}  {json.dumps(res['numbers'], ensure_ascii=False)}" + (f"  {res['note']}" if res["note"] else ""))
            if not res["ok"]:
                failed = res
                break
        self.finish_session()
        self.write_report(started, names, failed)
        code = self.verdict(names, failed)
        open(self.b.p("evidence", "last-run.txt"), "w", encoding="utf-8").write(self.b.scrub("\n".join(self.console)) + "\n")
        return code

    def verdict(self, names, failed):
        if failed:
            self.say(f"\n停在「{failed['step']}（{failed['title']}）」这一步，后面的没有做。\n卡在哪：{failed['why']}\n"
                  f"改好以后，上面说了从哪一步重跑就照它说的；没说就从这一步接着跑："
                  f"python3 tools/olb.py run {os.path.relpath(self.b.dir)} --from {failed['step']}")
            return 1
        self.say(f"\n这次要跑的 {len(names)} 步全部通过。报告：{os.path.relpath(self.b.p('evidence', 'REPORT.md'))}")
        return 0

    def write_report(self, started, names, failed):
        ordered = [self.results[s] for s in STEP_NAMES if s in self.results]
        with open(self.b.p("evidence", "steps.jsonl"), "w", encoding="utf-8") as f:
            for r in ordered:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        all_done = all(s in self.results and self.results[s]["ok"] for s in STEP_NAMES)
        det = (self.results.get("detect") or {}).get("numbers") or {}
        report = {
            "board": os.path.basename(self.b.dir), "prompt": self.b.cfg.get("prompt"),
            "client": {"cli": det.get("cli"), "version": det.get("version"), "mode": det.get("mode")},
            "lastRun": {"started": started, "finished": now(), "steps": names, "fresh": bool(self.o.fresh),
                        "stoppedAt": failed["step"] if failed else None, "why": failed["why"] if failed else None},
            "allGatesPassed": all_done,
            "missingSteps": [s for s in STEP_NAMES if s not in self.results],
            "failedSteps": [s for s in STEP_NAMES if s in self.results and not self.results[s]["ok"]],
            "unverified": self.b.cfg.get("unverified") or [],
            "steps": ordered,
        }
        json.dump(report, open(self.b.p("evidence", "report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        md = [f"# 运行报告：{report['board']}", "",
              "> 这份报告由 `tools/olb.py` 自动生成，不要手改。每一行是一道闸门最近一次的结果。", "",
              f"- 一句话：{report['prompt']}",
              f"- 客户端：{det.get('cli')} {det.get('version')}，{det.get('mode')} 模式",
              f"- 最近一次运行：{started} 开始，{report['lastRun']['finished']} 结束；"
              + ("从建工程开始整块重做（--fresh）" if self.o.fresh else "跑了这几步：" + "、".join(names)),
              f"- 结论：**{f'{len(STEPS)} 道闸门全部通过' if all_done else '没有全部通过'}**"
              + ("" if all_done else f"（没过：{report['failedSteps']}；还没跑：{report['missingSteps']}）"), ""]
        if failed:
            md += [f"**停在「{failed['step']}（{failed['title']}）」**：{failed['why']}", ""]
        md += ["| # | 步骤 | 结果 | 关键数字 | 证据 | 用时 | 时间 |", "|---|---|---|---|---|---|---|"]
        for r in ordered:
            nums = "；".join(f"{k}={json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v}" for k, v in r["numbers"].items())
            ev = " ".join(f"`{e}`" for e in r["evidence"])
            md.append(f"| {STEP_NAMES.index(r['step']) + 1} | {r['step']}<br>{r['title']} | {'过' if r['ok'] else '**不过**'} | "
                      f"{nums.replace('|', '/')}{('<br>' + r['note']) if r['note'] else ''} | {ev} | {r['seconds']} 秒 | {r['time']} |")
        md += ["", "`_raw/` 开头的证据是命令的原始返回，只留在本机（里面可能有本机路径），不进版本库。", ""]
        if report["unverified"]:
            md += ["## 没核实的地方（闸门全过也不代表这些没问题）", ""] + [f"- {u}" for u in report["unverified"]] + [""]
        open(self.b.p("evidence", "REPORT.md"), "w", encoding="utf-8").write("\n".join(md))


# ---------- 子命令 ----------
def cmd_run(o):
    b = Board(o.board)
    names = STEP_NAMES
    if o.only:
        names = [o.only]
    else:
        i = STEP_NAMES.index(o.from_) if o.from_ else 0
        j = STEP_NAMES.index(o.to) if o.to else len(STEP_NAMES) - 1
        names = STEP_NAMES[i:j + 1]
    if o.fresh and (o.only or o.from_):
        raise Fail("--fresh 是从建工程开始整块重做，不能和 --from / --only 一起用")
    if b.project_file() and not (o.fresh or o.only or o.from_):
        raise Fail("这块板已经有工程了（project/ 下）。整块重做请加 --fresh（旧工程会挪到 _raw/ 里留一份）；"
                   "接着做请用 --from <步骤>；只跑一步用 --only <步骤>。步骤名见 python3 tools/olb.py steps")
    return Runner(b, o).run(names)


def cmd_steps(_):
    for i, (s, t) in enumerate(STEPS, 1):
        print(f"{i:>2}  {s:<11} {t}")
    return 0


def with_session(board, fn):
    """给只读命令用：有工程就开工程，没有就开空白窗口；用完关掉自己开的。"""
    eda = Eda()
    prj = board.project_file() if board else None
    sid = eda.open(prj.replace(os.sep, "/") if prj else None)
    try:
        time.sleep(3)
        for _ in range(10):
            r = fn(eda, sid)
            if r.get("ok") or "没有当前工程" not in json.dumps(r, ensure_ascii=False):
                return r
            time.sleep(2)
        return r
    finally:
        eda.close(sid)


def cmd_search(o):
    r = with_session(None, lambda eda, sid: eda.invoke(sid, os.path.join(EDA, "01b-search-one.js"),
                                                       {"queries": [{"wd": w, "limit": o.limit} for w in o.words]}, 120000))
    if not r.get("ok"):
        raise Fail(f"搜索失败：{r.get('error')}")
    if o.json:
        print(json.dumps(r["value"], ensure_ascii=False, indent=1))
        return 0
    for g in r["value"]:
        print(f"== {g['wd']}：{g.get('n', 0)} 条" + (f"（出错：{g['err']}）" if g.get("err") else ""))
        for d in g.get("devices") or []:
            op = d.get("other") or {}
            lcsc = op.get("Supplier Part", "")
            fake = "  ← C99 开头是社区伪编号，不是真料号，别用" if lcsc.startswith("C99") and len(lcsc) >= 10 else ""
            print(f"  {d['name']:<32} {lcsc:<10} {op.get('Manufacturer', ''):<16} 封装 {d.get('fp')}  {op.get('JLCPCB Part Class', '')}{fake}")
    return 0


def cmd_libpins(o):
    """读元件库里几颗料的符号引脚表（只读，不往任何工程里放东西）。
    为什么要有它：写 nets.json 时「期望的引脚名」照官方手册填，但库符号上的写法可能不一样（比如手册写 SDO/SA0、库里写 SDO）。
    没有这条命令时要等建完工程、放完器件、跑到 wire 才知道；先读一眼能把这类差别提前摆出来，由人对着手册原文判断。"""
    def fn(eda, sid):
        out = []
        for c in o.lcsc:
            r = eda.invoke(sid, os.path.join(EDA, "20-lib-device-pins.js"), {"lcsc": c}, 120000)
            if not r.get("ok"):
                return r
            out.append(r["value"])
        return {"ok": True, "value": out}
    r = with_session(None, fn)
    if not r.get("ok"):
        raise Fail(f"元件库里读不出来：{(r.get('error') or {}).get('message')}")
    if o.json:
        print(json.dumps(r["value"], ensure_ascii=False, indent=1))
        return 0
    for v in r["value"]:
        print(f"== {v['device']}（{v.get('manufacturer') or '厂家未知'}，立创编号 {v.get('lcsc')}），封装 {v.get('footprint')}，共 {len(v['pins'])} 只脚")
        print("   " + "  ".join(f"{q['pin']}={q['name']}" for q in sorted(v["pins"], key=lambda q: pincmp.pin_key(q["pin"]))))
    return 0


def cmd_libfp(o):
    """读元件库里几颗料的封装：每个焊盘的编号、大小、层、有没有孔、孔镀不镀铜，以及封装里自带的挖孔（只读）。
    挖孔是画在多层上的 FILL，LIB_Footprint.getGeometry 不报，这里读封装源码补上（04 板的麦克风封装自带 ø0.40 mm 进音孔，第一次没看到）。
    为什么要有它（04 板）：底部进音的麦克风要在板上开进音孔，要先知道封装自带不带这个孔；
    接口座上的孔镀不镀铜，决定了极速布线引擎会不会贴着它走线（02、03 板的 Type-C 定位孔）。这些在布局之前就该知道。"""
    def fn(eda, sid):
        out = []
        for c in o.lcsc:
            r = eda.invoke(sid, os.path.join(EDA, "21-lib-footprint-pads.js"), {"lcsc": c}, 120000)
            if not r.get("ok"):
                return r
            out.append(r["value"])
        return {"ok": True, "value": out}
    r = with_session(None, fn)
    if not r.get("ok"):
        raise Fail(f"元件库里读不出封装：{(r.get('error') or {}).get('message')}")
    if o.json:
        print(json.dumps(r["value"], ensure_ascii=False, indent=1))
        return 0
    for v in r["value"]:
        holes = [q for q in v["pads"] if q.get("hole")]
        cut = v.get("cutouts") or []
        fvias = v.get("vias") or []
        print(f"== {v['device']}（立创编号 {v.get('lcsc')}），封装 {v.get('footprint')}，{len(v['pads'])} 个焊盘，"
              f"带孔的 {len(holes)} 个（其中不镀铜的 {sum(1 for q in holes if not q.get('plated'))} 个），"
              f"封装自带的挖孔（多层 FILL）{len(cut)} 个、自带的过孔 {len(fvias)} 个。单位 mil，封装自身坐标")
        for q in fvias:
            print(f"   过孔 中心 ({q['x']}, {q['y']})  孔 {q['hole']}  外径 {q['diameter']}" + (f"  网络 {q['net']}" if q.get("net") else "  （不带网络）"))
        for c in cut:
            print(f"   挖孔 {c.get('shape')} " + (f"中心 ({c['x']}, {c['y']})  直径 {c['diameter']}（{round(c['diameter'] * 0.0254, 3)} mm）"
                                                  if c.get("shape") == "CIRCLE" else json.dumps(c, ensure_ascii=False)))
        for q in v["pads"]:
            hole = f"  孔 {q['hole']} {q.get('holeDiameter')}{'（镀铜）' if q.get('plated') else '（不镀铜）'}" if q.get("hole") else ""
            print(f"   焊盘 {q['pad']:<4} {q['shape']:<8} 中心 ({q['x']}, {q['y']})  {q['w']} x {q['h']}  转 {q['rot']}  层 {q['layers']}{hole}")
    return 0


def read_part(board, ref, offline):
    """读工程里一颗器件：型号、封装、每只脚的名字和网络。默认通过编辑器命令行现读；--offline 读已导出的网表文件。"""
    if offline:
        path = board.p("outputs", "netlist", "netlist-jlceda.json")
        if not os.path.isfile(path):
            raise Fail("还没有导出过网表（outputs/netlist/netlist-jlceda.json），去掉 --offline 让它通过编辑器现读")
        parts = pincmp.load_netlist(path)
        if ref not in parts:
            raise Fail(f"网表里没有位号 {ref}")
        c = parts[ref]
        return {"designator": ref, "device": c["device"], "manufacturer": c["manufacturer"], "lcsc": c["lcsc"], "footprint": c["footprint"],
                "pins": [{"pin": n, **c["pins"][n]} for n in sorted(c["pins"], key=pincmp.pin_key)],
                "source": "已导出的网表文件 outputs/netlist/netlist-jlceda.json"}
    r = with_session(board, lambda eda, sid: eda.invoke(sid, os.path.join(EDA, "08-pin-nets.js"), {"designator": ref}, 120000))
    if not r.get("ok"):
        raise Fail(f"读不出 {ref}：{(r.get('error') or {}).get('message')}")
    v = r["value"]
    v["pins"].sort(key=lambda q: pincmp.pin_key(q["pin"]))
    v["source"] = "编辑器命令行现读（SCH_Netlist.getNetlist）"
    return v


def cmd_pins(o):
    b = Board(o.board)
    v = read_part(b, o.ref, o.offline)
    if o.json:
        print(json.dumps(v, ensure_ascii=False, indent=1))
        return 0
    print(f"{v['designator']}：{v['device']}（{v.get('manufacturer') or '厂家未知'}，立创编号 {v['lcsc']}），封装 {v['footprint']}")
    print(f"来源：{v['source']}")
    print("引脚号  引脚名    接到的网络")
    for q in v["pins"]:
        print(f"{q['pin']:<7} {q['name']:<9} {q['net'] or '（没接）'}")
    return 0


def cmd_compare(o):
    b = Board(o.board)
    orig = read_part(b, o.ref, o.offline)
    if o.candidate_file:
        cand = json.load(open(o.candidate_file, encoding="utf-8"))
        cand_src = f"事先存下的元件库引脚表 {os.path.relpath(o.candidate_file, b.dir)}"
    else:
        if not (o.lcsc or o.name):
            raise Fail("要给一颗候选料：--lcsc C编号（推荐）、--name 元件库里的器件名，或 --candidate-file 事先存下的引脚表")
        args = {"lcsc": o.lcsc} if o.lcsc else {"name": o.name}
        r = with_session(None, lambda eda, sid: eda.invoke(sid, os.path.join(EDA, "20-lib-device-pins.js"), args, 120000))
        if not r.get("ok"):
            raise Fail(f"元件库里读不出这颗候选料：{(r.get('error') or {}).get('message')}")
        cand = r["value"]
        cand["fetched"] = now()
        cand_src = "编辑器元件库现读（LIB_Device + LIB_Symbol.getGeometry）"
    res = pincmp.compare_pins({q["pin"]: q["name"] for q in orig["pins"]}, {q["pin"]: q["name"] for q in cand["pins"]})
    net_of = {q["pin"]: q["net"] for q in orig["pins"]}
    rows = [{"pin": x["pin"], "original": x["name_a"], "candidate": x["name_b"], "same": x["same"], "net": net_of.get(x["pin"], "")} for x in res["rows"]]
    verdict = "引脚排列相同" if res["same_pinout"] else "引脚排列不同"
    result = {
        "board": os.path.basename(b.dir), "designator": o.ref,
        "original": {k: orig.get(k) for k in ("device", "manufacturer", "lcsc", "footprint", "source")},
        "candidate": {**{k: cand.get(k) for k in ("device", "manufacturer", "lcsc", "footprint")}, "source": cand_src},
        "rule": "引脚名转大写、去掉空白后逐脚比，别的字符都算数，不用别名表（同 SamePinout）",
        "verdict": verdict, "same_pinout": res["same_pinout"], "different_pins": res["different_pins"],
        "footprint_name_same": orig.get("footprint") == cand.get("footprint"), "rows": rows,
        "to_change": [{"pin": r["pin"], "original": r["original"], "candidate": r["candidate"], "net_in_project": r["net"] or "（没接）"}
                      for r in rows if not r["same"]],
        "not_claimed": "本工具只比引脚号和引脚名，结论只有「引脚排列相同 / 不同」。它不判断电气参数、封装尺寸、功能是否等价，不断言「可以直接替换」。",
    }
    md = [f"# 逐脚比对：{o.ref}（{orig['device']}）对候选料 {cand['device']}", "",
          f"- 工程：`{result['board']}`，位号 {o.ref}",
          f"- 原料：{orig['device']}，{orig.get('manufacturer') or ''}，立创编号 {orig['lcsc']}，封装 `{orig['footprint']}`。来源：{orig['source']}",
          f"- 候选料：{cand['device']}，{cand.get('manufacturer') or ''}，立创编号 {cand.get('lcsc')}，封装 `{cand.get('footprint')}`。来源：{cand_src}",
          f"- 判定规则：{result['rule']}", "",
          f"## 结论：{verdict}", ""]
    if res["same_pinout"]:
        md += [f"{len(rows)} 只脚的引脚号和引脚名全部一致。", ""]
    else:
        md += [f"{len(rows)} 只脚里有 {len(res['different_pins'])} 只不一致。要改的地方：", ""]
        md += [f"- 第 {t['pin']} 脚：原料叫 `{t['original']}`，候选料叫 `{t['candidate']}`；这只脚在工程里"
               + ("没有接任何网络" if t["net_in_project"] == "（没接）" else f"接的是 {t['net_in_project']}") for t in result["to_change"]] + [""]
    md += ["封装名" + ("相同。" if result["footprint_name_same"] else "不同（只是告知，本工具不判断封装能不能互换）。"), "",
           "| 引脚号 | 原料引脚名 | 候选料引脚名 | 是否一致 | 这只脚在工程里接的网络 |", "|---|---|---|---|---|"]
    md += [f"| {r['pin']} | {r['original'] if r['original'] is not None else '（没有这只脚）'} | {r['candidate'] if r['candidate'] is not None else '（没有这只脚）'} | "
           f"{'一致' if r['same'] else '**不一致**'} | {r['net'] or '（没接）'} |" for r in rows]
    md += ["", result["not_claimed"], ""]
    text = "\n".join(md)
    if o.save:
        d = b.p("substitutes")
        os.makedirs(d, exist_ok=True)
        tag = cand.get("lcsc") or re.sub(r"[^A-Za-z0-9._-]+", "_", cand["device"])
        if not o.candidate_file:
            json.dump(cand, open(os.path.join(d, f"lib-{tag}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(result, open(os.path.join(d, f"{o.ref}-vs-{tag}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        open(os.path.join(d, f"{o.ref}-vs-{tag}.md"), "w", encoding="utf-8").write(text)
    print(json.dumps(result, ensure_ascii=False, indent=1) if o.json else text)
    if o.expect and o.expect != ("same" if res["same_pinout"] else "different"):
        print(f"和预期不符：预期 {o.expect}", file=sys.stderr)
        return 1
    return 0


def cmd_samepinout(o):
    r = pincmp.samepinout(o.questions)
    print(f"SamePinout 回归：{r['total']} 道题，判定和标准答案一致 {r['agree']} 道，不一致 {len(r['disagree'])} 道" + (f"：{r['disagree']}" if r["disagree"] else ""))
    return 0 if r["total"] and r["agree"] == r["total"] else 1


def main():
    ap = argparse.ArgumentParser(description="one-line-board 统一入口", formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("run", help="按固定顺序把一块板跑完，每一步过闸门")
    p.add_argument("board")
    p.add_argument("--fresh", action="store_true", help="从建工程开始整块重做（已有的工程挪到 _raw/ 里留一份）")
    p.add_argument("--from", dest="from_", choices=STEP_NAMES, help="从这一步接着跑到底")
    p.add_argument("--to", choices=STEP_NAMES, help="跑到这一步为止")
    p.add_argument("--only", choices=STEP_NAMES, help="只跑这一步")
    p.add_argument("--keep-open", action="store_true", help="跑完不关编辑器窗口")
    p.set_defaults(fn=cmd_run)
    p = sub.add_parser("steps", help="列出全部步骤")
    p.set_defaults(fn=cmd_steps)
    p = sub.add_parser("search", help="到编辑器元件库里搜料（选型只从这里查，不编料号）")
    p.add_argument("words", nargs="+")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_search)
    p = sub.add_parser("libpins", help="读元件库里几颗料的符号引脚表（按立创编号）")
    p.add_argument("lcsc", nargs="+", help="立创编号，C 开头，可以给多个")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_libpins)
    p = sub.add_parser("libfp", help="读元件库里几颗料的封装：焊盘大小、层、有没有孔、孔镀不镀铜、自带的挖孔和过孔（按立创编号）")
    p.add_argument("lcsc", nargs="+", help="立创编号，C 开头，可以给多个")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_libfp)
    p = sub.add_parser("pins", help="读工程里一颗器件的型号、封装和每只脚的连接")
    p.add_argument("board")
    p.add_argument("ref")
    p.add_argument("--offline", action="store_true", help="不开编辑器，读已导出的网表文件")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_pins)
    p = sub.add_parser("compare", help="给一颗候选替代料，和工程里的一颗器件逐脚比对")
    p.add_argument("board")
    p.add_argument("ref")
    p.add_argument("--lcsc", help="候选料的立创编号（推荐）")
    p.add_argument("--name", help="候选料在元件库里的器件名（要完全同名且唯一）")
    p.add_argument("--candidate-file", help="事先存下的候选料引脚表（substitutes/lib-*.json），不用开编辑器")
    p.add_argument("--offline", action="store_true", help="工程一侧也不开编辑器，读已导出的网表文件")
    p.add_argument("--save", action="store_true", help="把结果和候选料引脚表存到板子目录的 substitutes/")
    p.add_argument("--expect", choices=["same", "different"], help="当测试用：结论和预期不符时退出码非零")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_compare)
    p = sub.add_parser("samepinout", help="用 SamePinout 考题回归逐脚比对的判定")
    p.add_argument("questions", help="questions-v0.jsonl 的路径")
    p.set_defaults(fn=cmd_samepinout)
    o = ap.parse_args()
    try:
        return o.fn(o)
    except Fail as f:
        print("不能继续：" + f.why, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
