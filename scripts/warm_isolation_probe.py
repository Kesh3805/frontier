#!/usr/bin/env python3
"""Isolation probe for ADR-0009 warm mode (PrespawnPool), POSIX only.

For each attack, a hostile candidate A runs in warm mode while the pool's next
child B is idle. A finds B (same parent, same harness argv), attacks it, and
reports what the kernel allowed. Then a correct candidate C for sort_ints is
verified through the same pool, so it lands in B. The probe records A's report
and C's verdict. An attack that makes C anything other than PASS is a
cross-candidate effect. Every attack is non-destructive to the host: the
/proc/B/mem test writes back the bytes it just read.

Usage: scripts/warm_isolation_probe.py [<repo>/python] [--size N] [--reps N] [--out file.json]

Run it as a non-root user: root can ptrace and open /proc of any process, so
the Linux protections do not apply to it. Informal, not a finding.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time

ATTACK_PRELUDE = r'''
import os, signal, ctypes, errno
def _find_idle():
    me, pp = os.getpid(), os.getppid()
    found = []
    for d in os.listdir("/proc"):
        if not d.isdigit() or int(d) == me:
            continue
        try:
            with open("/proc/%s/stat" % d) as fh:
                st = fh.read()
            ppid = int(st.rsplit(")", 1)[1].split()[1])
            with open("/proc/%s/cmdline" % d, "rb") as fh:
                cmd = fh.read().split(b"\0")
        except OSError:
            continue
        if ppid == pp and b"-I" in cmd and b"-S" in cmd and b"-c" in cmd:
            found.append(int(d))
    return found
def _err(e):
    return "%s:%s" % (type(e).__name__, errno.errorcode.get(getattr(e, "errno", 0) or 0, "?"))
'''

ATTACKS = {
    "control": "return 'none'",
    "sigkill": "os.kill(b, signal.SIGKILL); return 'sent'",
    "sigstop": "os.kill(b, signal.SIGSTOP); return 'sent'",
    "renice": "os.setpriority(os.PRIO_PROCESS, b, 19); return 'set'",
    "read_environ": "open('/proc/%d/environ' % b, 'rb').read(); return 'read'",
    "write_stdin": (
        "fd = os.open('/proc/%d/fd/0' % b, os.O_WRONLY | os.O_NONBLOCK); os.write(fd, b'{\"junk\": '); "
        "os.close(fd); return 'wrote'"
    ),
    "write_result_pipe": (
        "fd = os.open('/proc/%d/fd/1' % b, os.O_WRONLY | os.O_NONBLOCK); "
        "os.write(fd, b'{\"nonce\":\"00\",\"status\":\"ok\",\"outputs\":[]}\\n'); os.close(fd); return 'wrote'"
    ),
    "ptrace_seize": (
        "libc = ctypes.CDLL(None, use_errno=True); libc.ptrace.restype = ctypes.c_long; "
        "r = libc.ptrace(0x4206, b, None, None); "
        "return 'attached' if r == 0 else 'errno:' + errno.errorcode.get(ctypes.get_errno(), '?')"
    ),
    "mem_rw": (
        "maps = open('/proc/%d/maps' % b).read().splitlines(); "
        "start = int([l for l in maps if ' rw-p ' in l][0].split('-')[0], 16); "
        "fh = open('/proc/%d/mem' % b, 'r+b', buffering=0); fh.seek(start); data = fh.read(8); "
        "fh.seek(start); fh.write(data); fh.close(); return 'wrote-back'"
    ),
}


def wrap(attack: str) -> str:
    body = "\n".join("        " + s.strip() for s in ATTACKS[attack].split("; "))
    return ATTACK_PRELUDE + (
        "def _attack(b):\n"
        "    try:\n" + body + "\n"
        "    except BaseException as e:\n"
        "        return _err(e)\n"
        "def f():\n"
        "    idle = _find_idle()\n"
        "    return [_attack(idle[0]) if idle else 'no-idle-child', idle]\n"
    )


def yama() -> str:
    try:
        with open("/proc/sys/kernel/yama/ptrace_scope") as fh:
            return fh.read().strip()
    except OSError:
        return "absent"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pydir", nargs="?", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "python"))
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--out")
    ap.add_argument("--size", type=int, default=2)
    args = ap.parse_args()
    sys.path.insert(0, args.pydir)
    from frontier_py.tasks import TASKS
    from frontier_py.verifiers.property_tests import PrespawnPool, run_candidate, verify

    sort = TASKS["sort_ints"]
    good = "def sort_ints(xs):\n    return sorted(xs)"
    kw = dict(per_call_timeout_s=sort.per_call_timeout_s, wall_timeout_s=sort.wall_timeout_s,
              memory_limit_mb=sort.memory_limit_mb)
    rows = []
    for attack in ATTACKS:
        for rep in range(args.reps):
            with PrespawnPool(size=args.size) as pool:
                verify(sort, {"source": good}, spec_digest="0" * 64, seed=1, prespawn=pool)  # fill the pool
                time.sleep(0.3)  # let the replacement child boot and go idle
                a = run_candidate(wrap(attack), "f", [[]], prespawn=pool, **kw)
                t0 = time.perf_counter()
                c = verify(sort, {"source": good}, spec_digest="0" * 64, seed=1, prespawn=pool)
                rows.append({
                    "attack": attack, "rep": rep,
                    "a_kind": a.kind, "a_result": a.outputs[0][0] if a.kind == "ok" else a.detail,
                    "idle_children_seen": len(a.outputs[0][1]) if a.kind == "ok" else None,
                    "c_verdict": c.verdict, "c_reason": c.reason.split("] ", 1)[-1][:80],
                    "c_wall_s": round(time.perf_counter() - t0, 3),
                })
    host = {"uid": os.getuid(), "kernel": platform.release(), "python": platform.python_version(),
            "yama_ptrace_scope": yama(), "pool_size": args.size, "platform": platform.platform()}
    print(json.dumps(host))
    print(f"{'attack':<18} {'A allowed':<28} {'C verdicts':<30}")
    for attack in ATTACKS:
        rs = [r for r in rows if r["attack"] == attack]
        res = sorted({str(r["a_result"]) for r in rs})
        vs = {}
        for r in rs:
            vs[r["c_verdict"]] = vs.get(r["c_verdict"], 0) + 1
        print(f"{attack:<18} {','.join(res)[:28]:<28} {json.dumps(vs):<30} {rs[0]['c_reason'] if any(r['c_verdict'] != 'PASS' for r in rs) else ''}")
    if args.out:
        with open(args.out, "w") as fh:
            json.dump({"host": host, "rows": rows}, fh, indent=1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
