"""Run each task through `dsh headless` in a fresh copy of its starter directory, then grade with the hidden tests.
usage: run_agentic.py LABEL [task-id ...]     (env: TASK_TIMEOUT seconds, default 2400)"""
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
label, only = sys.argv[1], sys.argv[2:]
limit = int(os.environ.get("TASK_TIMEOUT", "2400"))
runs = HERE.parent / "work" / label
runs.mkdir(parents=True, exist_ok=True)

for task in sorted((HERE / "tasks").iterdir()):
    if only and task.name not in only:
        continue
    work = runs / task.name.split("-", 1)[1]
    code, t = "graded only", time.time()
    if not os.environ.get("GRADE_ONLY"):               # GRADE_ONLY=1: the work is already there, from another solver
        shutil.rmtree(work, ignore_errors=True)
        shutil.copytree(task / "start", work) if (task / "start").exists() else work.mkdir()
        with open(runs / f".{task.name}.log", "w") as log:
            try:
                code = subprocess.run(["dsh", "headless", "--permission-mode", "workspace-write", "--approval-policy",
                                       "never", (task / "prompt.md").read_text()], cwd=work, stdout=log,
                                      stderr=subprocess.STDOUT, timeout=limit).returncode
            except subprocess.TimeoutExpired:
                code = "timeout"
    seconds = round(time.time() - t)
    grade = HERE / "graded" / label / task.name
    shutil.rmtree(grade, ignore_errors=True)
    grade.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(work, grade)
    shutil.copytree(task / "hidden", grade, dirs_exist_ok=True)
    test = subprocess.run([sys.executable, "-m", "unittest", "-q", "test_hidden"], cwd=grade, capture_output=True, text=True,
                          timeout=300)
    tail = test.stderr.strip().splitlines()[-1] if test.stderr.strip() else ""
    rec = {"task": task.name, "passed": test.returncode == 0, "dsh_exit": code, "seconds": seconds, "tests": tail}
    with open(HERE / "graded" / f"{label}.jsonl", "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(rec, flush=True)
