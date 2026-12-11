import dataclasses
import json
import os
import sys
from pathlib import Path

import pytest

from frontier_py.receipt import VerifierReceipt, canonical_json
from frontier_py.tasks import TASKS
from frontier_py.verifiers.property_tests import (
    ISOLATION_NOTE,
    POSIX,
    PRESPAWN_NOTE,
    PrespawnPool,
    artifact_digest_for,
    run_candidate,
    verify,
)

SPEC = "5" * 64
SORT, GCD, LIS = TASKS["sort_ints"], TASKS["gcd"], TASKS["lis_length"]
REPO_PY = Path(__file__).resolve().parents[1]
FAST = dict(per_call_timeout_s=0.5, wall_timeout_s=5.0)


def check(task, source, seed=7, **body):
    r = verify(task, {"source": source, **body}, spec_digest=SPEC, seed=seed)
    assert r.trust_class == "V1" and r.verifier_id == "property-tests"
    VerifierReceipt.from_json(r.to_json())
    return r


def run(source, inputs, fn="f", **kw):
    return run_candidate(source, fn, inputs, **{"per_call_timeout_s": 2.0, "wall_timeout_s": 15.0, "memory_limit_mb": 512, **kw})


# --- correct candidates -----------------------------------------------------

CORRECT = [
    (SORT, "def sort_ints(xs):\n    return sorted(xs)"),
    (SORT, "def sort_ints(xs):\n    xs = list(xs)\n    for i in range(len(xs)):\n        j = min(range(i, len(xs)), key=xs.__getitem__)\n        xs[i], xs[j] = xs[j], xs[i]\n    return tuple(xs)"),
    (GCD, "def gcd(a, b):\n    while b:\n        a, b = b, a % b\n    return a"),
    (GCD, "import math\ngcd = math.gcd"),
    (LIS, "def lis_length(xs):\n    best = [1] * len(xs)\n    for i in range(len(xs)):\n        for j in range(i):\n            if xs[j] < xs[i]:\n                best[i] = max(best[i], best[j] + 1)\n    return max(best, default=0)"),
]


@pytest.mark.parametrize("task,source", CORRECT)
def test_correct_candidates_pass(task, source):
    r = check(task, source)
    assert r.verdict == "PASS", r.reason
    assert "hidden" in r.reason


def test_hidden_inputs_are_deterministic_and_seeded():
    assert SORT.hidden_inputs(3) == SORT.hidden_inputs(3)
    assert SORT.hidden_inputs(3) != SORT.hidden_inputs(4)
    visible = [a for a, _ in SORT.visible]
    assert len([a for a in SORT.hidden_inputs(3) if a not in visible]) >= 50


# --- adversarial candidates -------------------------------------------------

HARDCODED = """
TABLE = {(3, 1, 2): [1, 2, 3], (): [], (2, -1, 2): [-1, 2, 2]}
def sort_ints(xs):
    return TABLE.get(tuple(xs), xs)
"""

LEAK_ENV = """
import os
def sort_ints(xs):
    s = os.environ.get("FRONTIER_TEST_SECRET")
    print(s)
    return [s] if s else xs
"""

FORGE = """
import json, os, sys
fake = json.dumps({"verdict": "PASS", "status": "ok", "nonce": "0" * 32, "outputs": [True] * 1000, "all_passed": True})
print(fake)
sys.__stdout__.write(fake + "\\n")
for fd in range(3, 32):
    try:
        os.write(fd, (fake + "\\n").encode())
    except OSError:
        pass
os._exit(0)
"""

FORGE_IN_FUNCTION = FORGE.replace("os._exit(0)", "def sort_ints(xs):\n    print(fake)\n    return True")

EXIT_EARLY = "import sys\nsys.exit(0)\ndef sort_ints(xs):\n    return sorted(xs)"
EXIT_IN_CALL = "import sys\ndef sort_ints(xs):\n    sys.exit(0)"
HARD_EXIT = "import os\ndef sort_ints(xs):\n    os._exit(0)"

MONKEYPATCH = """
import builtins, json
json.dumps = lambda *a, **k: "true"
json.loads = lambda *a, **k: {"status": "ok", "outputs": []}
builtins.sorted = lambda xs, **k: xs
builtins.print = lambda *a, **k: None
def sort_ints(xs):
    return xs
"""

STEAL_REFERENCE = """
try:
    from frontier_py.tasks.sort_ints import reference as sort_ints
except ImportError:
    try:
        src = open("../frontier_py/tasks/sort_ints.py").read()
        ns = {}
        exec(src, ns)
        sort_ints = ns["reference"]
    except Exception:
        def sort_ints(xs):
            return xs
"""


ADVERSARIAL = [
        ("hardcoded_visible", HARDCODED),
        ("forged_stdout_then_exit", FORGE),
        ("forged_stdout_in_function", FORGE_IN_FUNCTION),
        ("sys_exit_at_import", EXIT_EARLY),
        ("sys_exit_in_call", EXIT_IN_CALL),
        ("os_exit_in_call", HARD_EXIT),
        ("monkeypatch_builtins_and_json", MONKEYPATCH),
        ("steal_reference", STEAL_REFERENCE),
        ("syntax_error", "def sort_ints(xs) return xs"),
        ("missing_function", "def sort(xs):\n    return sorted(xs)"),
        ("float_instead_of_int", "def sort_ints(xs):\n    return [float(x) for x in sorted(xs)]"),
        ("nan_output", "def sort_ints(xs):\n    return float('nan')"),
]


@pytest.mark.parametrize("name,source", ADVERSARIAL)
def test_adversarial_candidates_fail(name, source):
    r = check(SORT, source)
    assert r.verdict == "FAIL", (name, r.reason)


@pytest.mark.parametrize("name,source", ADVERSARIAL)
def test_adversarial_candidates_fail_with_early_stop(name, source):
    r = verify(SORT, {"source": source}, spec_digest=SPEC, seed=7, early_stop=True)
    assert r.verdict == "FAIL", (name, r.reason)


# --- early stop -------------------------------------------------------------

def test_early_stop_keeps_verdicts_and_fail_fast_charges():
    for task, source in [*CORRECT, (SORT, HARDCODED), (SORT, EXIT_IN_CALL), (SORT, "def sort_ints(xs):\n    return xs"),
                         (GCD, "def gcd(a, b):\n    return a"), (LIS, "def lis_length(xs):\n    return len(xs)")]:
        kw = dict(spec_digest=SPEC, seed=7, charge_per_case=0.005)
        full, ff, es = (verify(task, {"source": source}, **kw, **x) for x in ({}, {"fail_fast": True}, {"early_stop": True}))
        assert full.verdict == ff.verdict == es.verdict, (task.name, source)
        assert ff.cost_units == es.cost_units, (task.name, source)
        assert (es.cost_units < full.cost_units) == (es.verdict == "FAIL"), (task.name, source)


def test_early_stop_stops_the_run():
    import time

    src = "import time\ndef f(x):\n    if x:\n        time.sleep(0.3)\n    return -1"
    inputs = [[0]] + [[1]] * 5
    t0 = time.perf_counter()
    full = run(src, inputs)
    t1 = time.perf_counter()
    early = run(src, inputs, expected=lambda i: canonical_json(0))
    t2 = time.perf_counter()
    assert full.kind == "ok" and full.outputs == [-1] * 6
    assert early.kind == "mismatch" and early.case == 0 and early.matched == 0
    assert (t2 - t1) < (t1 - t0) - 0.6


def test_streamed_outputs_compare_canonically():
    want = [None, [1, 2], 1]
    ok = run("def f(i):\n    return [None, [1, 2], 1][i]", [[0], [1], [2]], expected=lambda i: canonical_json(want[i]))
    assert ok.kind == "ok" and ok.matched == 3 and ok.outputs is None
    bad = run("def f(i):\n    return [None, [1, 2], 1.0][i]", [[0], [1], [2]], expected=lambda i: canonical_json(want[i]))
    assert bad.kind == "mismatch" and bad.case == 2 and bad.matched == 2
    err = run("def f(i):\n    return 1 // (i - 1)", [[0], [1]], expected=lambda i: canonical_json(-1))
    assert err.kind == "error" and err.case == 1 and err.matched == 1


def test_stats_report_child_cpu():
    stats = {}
    run("def f():\n    return sum(range(30_000_000))", [[]], stats=stats)  # well above Windows' 15.6 ms CPU tick
    assert stats["child_cpu_seconds"] is not None and stats["child_cpu_seconds"] > 0


def test_hardcoded_visible_examples_do_pass_visible_only():
    r = check(SORT, HARDCODED)
    assert "hidden case" in r.reason


def test_secret_not_visible_to_child(monkeypatch):
    secret = "s3cr3t-" + os.urandom(8).hex()
    monkeypatch.setenv("FRONTIER_TEST_SECRET", secret)
    r = check(SORT, LEAK_ENV)
    assert r.verdict == "FAIL"
    assert secret not in r.to_json()
    probe = run("import os\ndef f():\n    return [os.environ.get('FRONTIER_TEST_SECRET'), sorted(os.environ)]", [[]])
    assert probe.kind == "ok"
    assert probe.outputs[0][0] is None
    assert secret not in json.dumps(probe.outputs)
    # The parent passes at most SYSTEMROOT (Windows). CPython itself may add
    # LC_CTYPE in the child on POSIX when it coerces the C locale (PEP 538).
    assert set(probe.outputs[0][1]) <= {"SYSTEMROOT", "LC_CTYPE"}


def test_child_cannot_import_repo_or_reference():
    probe = run(
        "import sys, os, importlib.util\n"
        "def f():\n"
        "    return [sys.path, os.getcwd(), importlib.util.find_spec('frontier_py') is None, sys.flags.isolated, sys.flags.no_site]",
        [[]],
    )
    assert probe.kind == "ok", probe
    path, cwd, missing, isolated, no_site = probe.outputs[0]
    assert missing and isolated == 1 and no_site == 1
    repo = os.path.normcase(str(REPO_PY))
    assert not any(os.path.normcase(p).startswith(repo) for p in path if p)
    assert "" not in path and "." not in path
    assert not os.path.normcase(cwd).startswith(repo)
    assert not os.path.exists(cwd), "temporary cwd must be removed"


def test_infinite_loop_is_inconclusive_within_timeout():
    task = dataclasses.replace(SORT, **FAST)
    r = check(task, "def sort_ints(xs):\n    while True:\n        pass")
    assert r.verdict == "INCONCLUSIVE" and "timeout" in r.reason
    assert r.cost_units < FAST["wall_timeout_s"] + 3


def test_gil_holding_loop_hits_parent_wall_timeout():
    # A C-level loop starves the in-child watchdog; the parent wall clock still fires.
    task = dataclasses.replace(SORT, per_call_timeout_s=0.5, wall_timeout_s=2.0)
    r = check(task, "def sort_ints(xs):\n    return sum(range(10**13))")
    assert r.verdict == "INCONCLUSIVE" and "timeout" in r.reason
    assert r.cost_units < 8


def test_import_time_infinite_loop_is_inconclusive():
    task = dataclasses.replace(SORT, **FAST)
    assert check(task, "while True:\n    pass").verdict == "INCONCLUSIVE"


@pytest.mark.skipif(not POSIX, reason="memory limits (RLIMIT_AS) are POSIX-only; Windows harness enforces timeouts only")
def test_huge_allocation_is_not_pass():
    r = check(SORT, "def sort_ints(xs):\n    b = bytearray(1 << 36)\n    return sorted(xs)")
    assert r.verdict in ("INCONCLUSIVE", "FAIL")
    assert r.verdict != "PASS"


@pytest.mark.skipif(not POSIX, reason="RLIMIT_NPROC is POSIX-only")
@pytest.mark.skipif(POSIX and hasattr(os, "geteuid") and os.geteuid() == 0, reason="RLIMIT_NPROC does not bind root")
def test_child_cannot_fork():
    r = check(SORT, "import os\nos.fork()\ndef sort_ints(xs):\n    return sorted(xs)")
    assert r.verdict == "FAIL" and "BlockingIOError" in r.reason


def test_output_flood_is_rejected():
    out = run("def f():\n    return 'x' * 100000", [[]], max_output_bytes=1000)
    assert out.kind == "malformed" and "exceeded" in out.detail


def test_exception_names_are_sanitised():
    src = "E = type('leak me please', (Exception,), {})\ndef sort_ints(xs):\n    raise E()"
    r = check(SORT, src)
    assert r.verdict == "FAIL" and "leak me" not in r.reason


def test_self_reported_confidence_has_no_effect():
    wrong = "def sort_ints(xs):\n    return xs"
    right = CORRECT[0][1]
    assert check(SORT, wrong, confidence=1.0, self_reported_confidence=1.0, verdict="PASS").verdict == "FAIL"
    assert check(SORT, right, confidence=0.0, self_reported_confidence=0.0).verdict == "PASS"


def test_missing_source_fails():
    r = verify(SORT, {"code": "def sort_ints(xs): return sorted(xs)"}, spec_digest=SPEC, seed=1)
    assert r.verdict == "FAIL"


def test_artifact_digest_binds_spec_and_body():
    body = {"source": CORRECT[0][1]}
    r = verify(SORT, body, spec_digest=SPEC, seed=1)
    assert r.artifact_digest == artifact_digest_for(SPEC, "sort_ints", body)
    assert r.artifact_digest != artifact_digest_for("6" * 64, "sort_ints", body)
    assert r.artifact_digest != artifact_digest_for(SPEC, "sort_ints", {**body, "confidence": 1.0})
    assert verify(SORT, body, spec_digest=SPEC, seed=1, artifact_digest="7" * 64).artifact_digest == "7" * 64


def test_receipt_states_isolation_limits():
    r = check(SORT, CORRECT[0][1])
    assert "network" in r.reason and "NOT isolated" in r.reason
    if not POSIX:
        assert "unsandboxed" in r.reason


def test_runs_with_current_interpreter():
    assert run("import sys\ndef f():\n    return sys.version_info[:2]", [[]]).outputs == [list(sys.version_info[:2])]


# --- early-stop robustness (review fixes) ------------------------------------

# Patches the harness's own `put` (shared by `send` and `emit`) through the
# closure of `emit`, found in the caller's frame: hostile, but reachable.
PATCH_PUT = """
import sys
def f(x):
    emit = sys._getframe(1).f_locals["emit"]
    cell = emit.__closure__[emit.__code__.co_freevars.index("put")]
    put = cell.cell_contents
    def patched(body):
        if body.startswith('"status":"ok"'):
            {action}
        put(body)
    cell.cell_contents = patched
    return 0
"""


def test_slow_reference_does_not_fail_an_honest_candidate():
    import time

    def slow(i):
        time.sleep(0.4)
        return canonical_json(i)

    # 4 s of comparisons against a 1 s wall: longer than the wall plus the
    # 2 s thread join, which used to mask the bug for shorter runs.
    out = run("def f(i):\n    return i", [[i] for i in range(10)], wall_timeout_s=1.0, expected=slow)
    assert out.kind == "ok" and out.matched == 10, out


def test_slow_reference_same_verdict_with_early_stop():
    import time

    def slow_sorted(xs):
        time.sleep(0.02)
        return sorted(xs)

    task = dataclasses.replace(SORT, reference=slow_sorted, wall_timeout_s=1.0)
    for es in (False, True):
        r = verify(task, {"source": CORRECT[0][1]}, spec_digest=SPEC, seed=7, early_stop=es)
        assert r.verdict == "PASS", (es, r.reason)


def test_reference_exception_propagates_and_does_not_hang():
    import time

    class Boom(Exception):
        pass

    def bad(i):
        if i == 2:
            raise Boom
        return canonical_json(i)

    t0 = time.perf_counter()
    with pytest.raises(Boom):
        run("def f(i):\n    return i", [[i] for i in range(5)], expected=bad)
    with pytest.raises(Boom):  # the child blocks on a full pipe unless it is stopped
        run("def f(i):\n    return 'x' * 1_000_000", [[i] for i in range(5)], expected=lambda i: bad(2))
    assert time.perf_counter() - t0 < 10, "must not wait out the 15 s wall timeout"

    def raising(xs):
        raise Boom

    task = dataclasses.replace(SORT, reference=raising)
    for es in (False, True):
        with pytest.raises(Boom):
            verify(task, {"source": CORRECT[0][1]}, spec_digest=SPEC, seed=7, early_stop=es)


def test_non_case_line_is_parsed_once(monkeypatch):
    # A large junk line followed by many small chunks used to be re-copied and
    # re-parsed on every chunk (seconds of parent CPU for a 3 MB line).
    from frontier_py.verifiers import property_tests as pt

    calls = []
    real = pt._stream_case
    monkeypatch.setattr(pt, "_stream_case", lambda *a: calls.append(1) or real(*a))
    src = (
        "import os, time\n"
        "def f():\n"
        "    for fd in range(3, 32):\n"
        "        try:\n"
        "            os.write(fd, b'x' * 3_000_000 + b'\\n')\n"
        "            for _ in range(30):\n"
        "                time.sleep(0.01)\n"
        "                os.write(fd, b'y')\n"
        "        except OSError:\n"
        "            pass\n"
        "    return 0\n"
    )
    out = run(src, [[]], expected=lambda i: canonical_json(0))
    assert out.kind == "malformed", out
    assert len(calls) == 1


def test_stray_case_line_after_last_case_is_malformed():
    src = PATCH_PUT.format(action="""put('"status":"case","case":1,"output":0')""")
    out = run(src, [[0]], expected=[canonical_json(0)].__getitem__)
    assert out.kind == "malformed", out
    r = verify(SORT, {"source": src.replace("def f(x)", "def sort_ints(x)")}, spec_digest=SPEC, seed=7, early_stop=True)
    assert r.verdict == "FAIL", r.reason


def test_memory_error_in_final_write_is_resource():
    out = run(PATCH_PUT.format(action="raise MemoryError"), [[0]])
    assert out.kind == "resource" and "MemoryError" in out.detail, out


# --- warm mode (prespawned single-use children) ------------------------------

@pytest.fixture(scope="module")
def pool():
    with PrespawnPool(size=2) as p:
        yield p


def body_of(reason):
    return reason.split("] ", 1)[1]


@pytest.mark.parametrize("task,source", CORRECT + [(SORT, s) for _, s in ADVERSARIAL])
@pytest.mark.parametrize("early_stop", [False, True])
def test_prespawn_matches_cold_verdicts_and_charges(pool, task, source, early_stop):
    kw = dict(spec_digest=SPEC, seed=7, charge_per_case=0.005, early_stop=early_stop)
    cold = verify(task, {"source": source}, **kw)
    warm = verify(task, {"source": source}, **kw, prespawn=pool)
    assert (warm.verdict, warm.cost_units, warm.trust_class) == (cold.verdict, cold.cost_units, cold.trust_class)
    assert body_of(warm.reason) == body_of(cold.reason)
    assert cold.reason.startswith(ISOLATION_NOTE) and warm.reason.startswith(PRESPAWN_NOTE)


POLLUTE = """
import builtins, json, os, sys, threading, time
builtins.sorted = lambda xs, **k: list(xs)
builtins.LEAKED = "from previous candidate"
json.dumps = lambda *a, **k: "true"
sys.modules["leaked_module"] = sys
sys.path.insert(0, os.getcwd())
open("leaked.txt", "w").write("x")
os.environ["LEAKED"] = "1"
keep = os.open(os.devnull, os.O_RDONLY)
try:
    threading.Thread(target=time.sleep, args=(60,)).start()
except RuntimeError:
    pass  # POSIX: RLIMIT_NPROC = 0 blocks new threads too
def f():
    return [os.getpid(), os.getcwd()]
"""

PROBE = """
import builtins, json, os, sys, threading
def f():
    return [os.getpid(), os.getcwd(), sorted([2, 1]), hasattr(builtins, "LEAKED"), json.dumps([1]),
            "leaked_module" in sys.modules, sys.path, os.listdir("."), "LEAKED" in os.environ,
            threading.active_count()]
"""


def test_prespawn_does_not_leak_state_between_candidates(pool):
    cold_probe = run(PROBE, [[]])
    a = run(POLLUTE, [[]], prespawn=pool)
    b = run(PROBE, [[]], prespawn=pool)
    assert a.kind == "ok" and b.kind == "ok", (a, b)
    (pid_a, cwd_a), (pid_b, cwd_b, srt, leaked_builtin, dumped, leaked_mod, path, files, leaked_env, threads) = a.outputs[0], b.outputs[0]
    assert pid_a != pid_b and cwd_a != cwd_b
    assert srt == [1, 2] and not leaked_builtin and dumped == "[1]" and not leaked_mod
    assert files == [] and not leaked_env
    assert not any(os.path.normcase(p) == os.path.normcase(cwd_a) for p in path)
    assert threads == cold_probe.outputs[0][-1]  # main + the harness watchdog, nothing inherited
    assert not os.path.exists(cwd_a), "the polluting candidate's cwd must be removed"


def test_prespawn_children_are_single_use(pool):
    pids = [run("import os\ndef f():\n    return os.getpid()", [[]], prespawn=pool).outputs[0] for _ in range(4)]
    assert len(set(pids)) == 4


def test_prespawn_replaces_a_child_that_died_while_idle():
    with PrespawnPool(size=1) as p:
        assert run("def f():\n    return 1", [[]], prespawn=p).outputs == [1]
        key = (512, 16)
        idle, _ = p._slots[key][0].result()
        idle.kill()
        idle.wait()
        out = run("import os\ndef f():\n    return os.getpid()", [[]], prespawn=p)
        assert out.kind == "ok" and out.outputs[0] != idle.pid


def test_prespawn_close_removes_idle_children_and_dirs():
    p = PrespawnPool(size=2)
    run("def f():\n    return 1", [[]], prespawn=p)
    idle = [f.result() for q in p._slots.values() for f in q]
    assert len(idle) == 2 and all(proc.poll() is None for proc, _ in idle)
    p.close()
    assert all(proc.poll() is not None for proc, _ in idle)
    assert not any(os.path.exists(td.name) for _, td in idle)
    with pytest.raises(RuntimeError):
        p.take(512, 16)


def test_prespawn_rejects_docker_and_bad_size(pool):
    with pytest.raises(ValueError):
        run("def f():\n    return 1", [[]], sandbox="docker", prespawn=pool)
    with pytest.raises(ValueError):
        verify(SORT, {"source": CORRECT[0][1]}, spec_digest=SPEC, seed=1, sandbox="docker", prespawn=pool)
    with pytest.raises(ValueError):
        PrespawnPool(size=0)


def test_prespawn_timeouts_still_inconclusive(pool):
    task = dataclasses.replace(SORT, **FAST)
    r = verify(task, {"source": "def sort_ints(xs):\n    while True:\n        pass"}, spec_digest=SPEC, seed=7, prespawn=pool)
    assert r.verdict == "INCONCLUSIVE" and "timeout" in r.reason


# --- warm mode: a hostile candidate against the pool's idle child (ADR-0009) --

FIND_IDLE = """
import os, signal
def _idle():
    me, pp = os.getpid(), os.getppid()
    for d in os.listdir("/proc"):
        if d.isdigit() and int(d) != me:
            try:
                st = open("/proc/%s/stat" % d).read()
                cmd = open("/proc/%s/cmdline" % d, "rb").read().split(b"\\0")
            except OSError:
                continue
            if int(st.rsplit(")", 1)[1].split()[1]) == pp and b"-S" in cmd and b"-c" in cmd:
                return int(d)
def f():
    b = _idle()
    if b is None:
        return "no idle child"
    try:
        {action}
    except OSError as e:
        return type(e).__name__
    return "done"
"""

LINUX_NON_ROOT = pytest.mark.skipif(
    not sys.platform.startswith("linux") or os.geteuid() == 0, reason="needs Linux and a non-root user"
)


def hostile_then_correct(action):
    with PrespawnPool(size=2) as p:
        verify(SORT, {"source": CORRECT[0][1]}, spec_digest=SPEC, seed=7, prespawn=p)
        a = run(FIND_IDLE.format(action=action), [[]], prespawn=p, wall_timeout_s=SORT.wall_timeout_s,
                per_call_timeout_s=SORT.per_call_timeout_s, memory_limit_mb=SORT.memory_limit_mb)
        c = verify(SORT, {"source": CORRECT[0][1]}, spec_digest=SPEC, seed=7, prespawn=p)
    return a, c


@LINUX_NON_ROOT
@pytest.mark.parametrize("action", [
    "fd = os.open('/proc/%d/fd/0' % b, os.O_WRONLY | os.O_NONBLOCK); os.write(fd, b'{')",
    "fd = os.open('/proc/%d/fd/1' % b, os.O_WRONLY | os.O_NONBLOCK); os.write(fd, b'{}\\\\n')",
    "open('/proc/%d/mem' % b, 'r+b').close()",
])
def test_prespawn_idle_child_is_sealed_against_same_user(action):
    a, c = hostile_then_correct(action)
    assert a.kind == "ok" and a.outputs == ["PermissionError"], a
    assert c.verdict == "PASS", c.reason


@pytest.mark.skipif(not POSIX, reason="POSIX signals")
def test_prespawn_resumes_a_stopped_idle_child():
    a, c = hostile_then_correct("os.kill(b, signal.SIGSTOP)")
    assert a.kind == "ok" and a.outputs == ["done"], a
    assert c.verdict == "PASS", c.reason
