"""Harbor-style oracle + NOP simulation using Docker (separate verifier).

Usage:  python run_oracle_nop.py <task-dir>

<task-dir> must contain environment/, solution/, tests/. Builds both images,
runs the oracle (solve.sh in the agent container, then grades the artifacts in
a fresh verifier container) and the NOP (untouched environment, graded the same
way). Success = oracle reward 1 and NOP reward 0.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

if len(sys.argv) < 2:
    sys.exit("usage: python run_oracle_nop.py <task-dir>")
TASK = Path(sys.argv[1]).resolve()
if not (TASK / "environment").is_dir() or not (TASK / "tests").is_dir():
    sys.exit(f"{TASK} does not look like a task dir (need environment/ and tests/)")

SLUG = re.sub(r"[^a-z0-9]+", "-", TASK.name.lower()).strip("-") or "task"
WORK = TASK.parent / f"_harbor_sim_{SLUG}"
ENV_TAG = f"{SLUG}-env:local"
VER_TAG = f"{SLUG}-ver:local"


def run(cmd: list[str], **kwargs) -> subprocess.CompletedProcess:
    print("+", " ".join(cmd), flush=True)
    return subprocess.run(cmd, **kwargs)


def docker_ok() -> None:
    proc = run(["docker", "info"], capture_output=True, text=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr)
        raise SystemExit("Docker is not running")


def build_images() -> None:
    if run(["docker", "build", "-t", ENV_TAG, str(TASK / "environment")]).returncode != 0:
        raise SystemExit("environment image build failed")
    if run(["docker", "build", "-t", VER_TAG, str(TASK / "tests")]).returncode != 0:
        raise SystemExit("verifier image build failed")


def rm(name: str) -> None:
    run(["docker", "rm", "-f", name], capture_output=True)


def start(name: str, image: str) -> None:
    rm(name)
    if run(["docker", "create", "--name", name, "-w", "/app", image, "sleep", "1800"]).returncode != 0:
        raise SystemExit(f"create {name} failed")
    if run(["docker", "start", name]).returncode != 0:
        raise SystemExit(f"start {name} failed")


def docker_cp(src: str, dst: str) -> subprocess.CompletedProcess:
    return run(["docker", "cp", src, dst])


def exec_bash(name: str, command: str) -> subprocess.CompletedProcess:
    return run(["docker", "exec", name, "bash", "-lc", command])


def collect_artifacts(agent: str, dest: Path) -> None:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    (dest / "out").mkdir()
    (dest / "environment").mkdir()
    out_cp = docker_cp(f"{agent}:/app/out/.", str(dest / "out"))
    env_cp = docker_cp(f"{agent}:/app/environment/.", str(dest / "environment"))
    if env_cp.returncode != 0:
        raise SystemExit("failed to copy /app/environment from agent")
    if out_cp.returncode != 0:
        print("note: /app/out missing or empty (ok for NOP)", flush=True)


def grade(art: Path, ver_name: str) -> str:
    start(ver_name, VER_TAG)
    exec_bash(ver_name, "mkdir -p /app/out /app/environment /logs/verifier")
    docker_cp(str(art / "out") + "/.", f"{ver_name}:/app/out/")
    docker_cp(str(art / "environment") + "/.", f"{ver_name}:/app/environment/")
    exec_bash(ver_name, "bash /tests/test.sh; echo EXIT:$?")
    reward = run(
        ["docker", "exec", ver_name, "cat", "/logs/verifier/reward.txt"],
        capture_output=True,
        text=True,
    )
    reward_txt = (reward.stdout or "").strip()
    print("reward.txt:", repr(reward_txt), flush=True)
    return reward_txt


def run_oracle() -> str:
    print("\n===== ORACLE =====", flush=True)
    start(f"{SLUG}-oracle", ENV_TAG)
    exec_bash(f"{SLUG}-oracle", "mkdir -p /solution")
    docker_cp(str(TASK / "solution") + "/.", f"{SLUG}-oracle:/solution/")
    proc = exec_bash(f"{SLUG}-oracle", "bash /solution/solve.sh")
    if proc.returncode != 0:
        raise SystemExit("oracle solve.sh failed")
    art = WORK / "oracle_art"
    collect_artifacts(f"{SLUG}-oracle", art)
    return grade(art, f"{SLUG}-oracle-ver")


def run_nop() -> str:
    print("\n===== NOP =====", flush=True)
    start(f"{SLUG}-nop", ENV_TAG)
    art = WORK / "nop_art"
    collect_artifacts(f"{SLUG}-nop", art)
    return grade(art, f"{SLUG}-nop-ver")


def main() -> None:
    docker_ok()
    if WORK.exists():
        shutil.rmtree(WORK)
    WORK.mkdir()
    build_images()
    oracle_reward = run_oracle()
    nop_reward = run_nop()
    print("\n===== SUMMARY =====", flush=True)
    print(f"oracle reward = {oracle_reward!r} (want 1)")
    print(f"nop    reward = {nop_reward!r} (want 0)")
    raise SystemExit(0 if (oracle_reward == "1" and nop_reward == "0") else 1)


if __name__ == "__main__":
    main()
