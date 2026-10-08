"""Run one owned Compose container, stop on timeout, retrieve evidence, then remove it."""

import argparse
import math
import os
from pathlib import Path
import signal
import shlex
import subprocess
import uuid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--service", required=True)
    parser.add_argument("--log", type=Path, required=True)
    parser.add_argument("--result-output", type=Path, help="optional pure command stdout, separate from container logs")
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--compose", default="docker compose", help="Compose command, parsed as argv without shell execution")
    parser.add_argument("--artifact")
    parser.add_argument("--artifact-output", type=Path)
    parser.add_argument("--command", nargs=argparse.REMAINDER, required=True)
    args = parser.parse_args()
    if not args.command or not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("command and positive timeout required")
    if bool(args.artifact) != bool(args.artifact_output):
        parser.error("artifact and artifact-output must be supplied together")
    args.log.parent.mkdir(parents=True, exist_ok=True)
    # A UUID identifies this invocation's container; never stop another member's container.
    name = "e4-" + args.service + "-" + uuid.uuid4().hex
    command = shlex.split(args.compose) + ["run", "--no-deps", "-T", "--name", name,
               "-w", "/app", "--entrypoint", args.command[0], args.service] + args.command[1:]
    code = 1
    process = None
    with args.log.open("w", encoding="utf-8") as log:
        result_stream = args.result_output.open("w", encoding="utf-8") if args.result_output else log
        try:
            process = subprocess.Popen(command, stdout=result_stream, stderr=log, start_new_session=True)
            try:
                code = process.wait(timeout=args.timeout)
            except subprocess.TimeoutExpired:
                log.write("\nERROR: container deadline exceeded\n")
                code = 124
                try:
                    stopped = subprocess.run(["docker", "stop", "--time", "2", name], stdout=log, stderr=subprocess.STDOUT, timeout=15)
                    if stopped.returncode != 0:
                        log.write("\nERROR: container stop failed; force removal will be attempted\n")
                finally:
                    if process.poll() is None:
                        try:
                            os.killpg(process.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                    process.wait()
            if args.artifact:
                args.artifact_output.parent.mkdir(parents=True, exist_ok=True)
                copied = subprocess.run(["docker", "cp", name + ":" + args.artifact,
                                         str(args.artifact_output)], stdout=log, stderr=subprocess.STDOUT, timeout=30)
                if copied.returncode != 0:
                    code = code or copied.returncode
        except (OSError, subprocess.TimeoutExpired) as exc:
            log.write("\nERROR: " + str(exc) + "\n")
            code = 1
        finally:
            if process is not None and process.poll() is None:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
            try:
                # Force removal is attempted; failure is recorded, never claimed as successful cleanup.
                cleanup = subprocess.run(["docker", "rm", "-f", name], stdout=log, stderr=subprocess.STDOUT, timeout=15)
                if cleanup.returncode != 0:
                    code = code or cleanup.returncode
            except (OSError, subprocess.TimeoutExpired) as exc:
                log.write("\nERROR: container cleanup failed: " + str(exc) + "\n")
                code = 1
            if result_stream is not log:
                result_stream.close()
    print(args.log.read_text(encoding="utf-8"), end="")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
