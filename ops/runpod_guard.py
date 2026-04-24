#!/usr/bin/env python3
"""Small guarded Runpod pod manager for Parameter Golf smoke runs.

The script intentionally uses only the Python standard library. It reads
RUNPOD_API_KEY from the environment and never persists secrets.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


REST_BASE = "https://rest.runpod.io/v1"
GRAPHQL_URL = "https://api.runpod.io/graphql"
DEFAULT_GPU = "NVIDIA H100 80GB HBM3"
DEFAULT_TEMPLATE = "runpod-torch-v240"
DEFAULT_IMAGE = "runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04"
DEFAULT_POD_NAME = "parameter-golf-h100-sxm-smoke"
POD_ID_FILE = Path(".runpod-pod-id")


class RunpodError(RuntimeError):
    pass


def api_key() -> str:
    key = os.environ.get("RUNPOD_API_KEY")
    if not key:
        raise RunpodError("RUNPOD_API_KEY is not set")
    return key


def request_json(method: str, url: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {api_key()}")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RunpodError(f"{method} {url} failed: HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RunpodError(f"{method} {url} failed: {exc}") from exc
    return json.loads(raw) if raw else {}


def graphql(query: str) -> dict[str, Any]:
    req = urllib.request.Request(
        GRAPHQL_URL,
        data=json.dumps({"query": query}).encode("utf-8"),
        method="POST",
    )
    req.add_header("Authorization", f"Bearer {api_key()}")
    req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            result = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RunpodError(f"GraphQL failed: HTTP {exc.code}: {detail}") from exc
    if result.get("errors"):
        raise RunpodError(json.dumps(result["errors"], indent=2))
    return result.get("data", {})


def save_pod_id(pod_id: str) -> None:
    POD_ID_FILE.write_text(pod_id + "\n", encoding="utf-8")


def resolve_pod_id(value: str | None) -> str:
    if value:
        return value
    if POD_ID_FILE.exists():
        return POD_ID_FILE.read_text(encoding="utf-8").strip()
    raise RunpodError("pod id required; pass --pod-id or create a pod first")


def create(args: argparse.Namespace) -> None:
    if not args.yes:
        raise RunpodError("create is a spending action; re-run with --yes after reviewing the payload")

    body: dict[str, Any] = {
        "name": args.name,
        "computeType": "GPU",
        "cloudType": args.cloud_type,
        "gpuTypeIds": [args.gpu],
        "gpuTypePriority": "custom",
        "gpuCount": args.gpu_count,
        "containerDiskInGb": args.container_disk_gb,
        "volumeInGb": args.volume_gb,
        "volumeMountPath": "/workspace",
        "ports": ["22/tcp", "8888/http"],
        "allowedCudaVersions": args.cuda_versions,
        "minVCPUPerGPU": args.min_vcpu_per_gpu,
        "minRAMPerGPU": args.min_ram_per_gpu,
        "interruptible": False,
        "locked": False,
    }
    if args.template_id:
        body["templateId"] = args.template_id
    else:
        body["imageName"] = args.image
        body["dockerStartCmd"] = ["bash", "-lc", "sleep infinity"]

    print(json.dumps({"create_payload": body}, indent=2), flush=True)
    pod = request_json("POST", f"{REST_BASE}/pods", body)
    save_pod_id(str(pod["id"]))
    print(json.dumps({
        "id": pod.get("id"),
        "name": pod.get("name"),
        "desiredStatus": pod.get("desiredStatus"),
        "gpu": pod.get("gpu"),
        "costPerHr": pod.get("costPerHr"),
        "adjustedCostPerHr": pod.get("adjustedCostPerHr"),
        "publicIp": pod.get("publicIp"),
        "portMappings": pod.get("portMappings"),
    }, indent=2), flush=True)
    print(f"saved pod id to {POD_ID_FILE}", flush=True)


def status(args: argparse.Namespace) -> dict[str, Any]:
    pod_id = resolve_pod_id(args.pod_id)
    pod = request_json("GET", f"{REST_BASE}/pods/{pod_id}?includeMachine=true")
    print(json.dumps({
        "id": pod.get("id"),
        "name": pod.get("name"),
        "desiredStatus": pod.get("desiredStatus"),
        "lastStartedAt": pod.get("lastStartedAt"),
        "costPerHr": pod.get("costPerHr"),
        "adjustedCostPerHr": pod.get("adjustedCostPerHr"),
        "gpu": pod.get("gpu"),
        "machine": pod.get("machine"),
        "publicIp": pod.get("publicIp"),
        "portMappings": pod.get("portMappings"),
        "volumeInGb": pod.get("volumeInGb"),
        "volumeMountPath": pod.get("volumeMountPath"),
    }, indent=2), flush=True)
    return pod


def stop(args: argparse.Namespace) -> None:
    pod_id = resolve_pod_id(args.pod_id)
    result = request_json("POST", f"{REST_BASE}/pods/{pod_id}/stop")
    print(json.dumps(result, indent=2), flush=True)


def delete(args: argparse.Namespace) -> None:
    pod_id = resolve_pod_id(args.pod_id)
    if not args.yes_delete:
        raise RunpodError(
            "delete terminates the pod and deletes its pod volume. "
            "Re-run with --yes-delete only after logs are copied."
        )
    result = request_json("DELETE", f"{REST_BASE}/pods/{pod_id}")
    print(json.dumps(result, indent=2), flush=True)


def list_pods(_: argparse.Namespace) -> None:
    pods = request_json("GET", f"{REST_BASE}/pods")
    print(json.dumps(pods, indent=2), flush=True)


def parse_time(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    normalized = value.replace("Z", "+00:00")
    return dt.datetime.fromisoformat(normalized)


def runtime_snapshot(pod_id: str) -> dict[str, Any]:
    data = graphql(
        """
        query {
          pod(input: {podId: "%s"}) {
            id
            name
            desiredStatus
            adjustedCostPerHr
            costPerHr
            runtime {
              uptimeInSeconds
              gpus { id gpuUtilPercent memoryUtilPercent }
              container { cpuPercent memoryPercent }
            }
          }
        }
        """ % pod_id
    )
    return data.get("pod") or {}


def watch(args: argparse.Namespace) -> None:
    pod_id = resolve_pod_id(args.pod_id)
    print(
        f"watching pod={pod_id} max_minutes={args.max_minutes} "
        f"max_dollars={args.max_dollars} action=stop",
        flush=True,
    )
    while True:
        pod = runtime_snapshot(pod_id)
        status_value = pod.get("desiredStatus")
        runtime = pod.get("runtime") or {}
        uptime = int(runtime.get("uptimeInSeconds") or 0)
        cost_per_hr = float(pod.get("adjustedCostPerHr") or pod.get("costPerHr") or 0)
        est_cost = cost_per_hr * uptime / 3600.0
        print(json.dumps({
            "ts": dt.datetime.now(dt.UTC).isoformat(),
            "desiredStatus": status_value,
            "uptimeSeconds": uptime,
            "adjustedCostPerHr": cost_per_hr,
            "estimatedRunCost": round(est_cost, 4),
            "runtime": runtime,
        }), flush=True)

        if status_value != "RUNNING":
            print("pod is no longer RUNNING; watchdog exiting", flush=True)
            return
        if args.max_minutes and uptime >= args.max_minutes * 60:
            print("max_minutes reached; stopping pod", flush=True)
            stop(argparse.Namespace(pod_id=pod_id))
            return
        if args.max_dollars and est_cost >= args.max_dollars:
            print("max_dollars reached; stopping pod", flush=True)
            stop(argparse.Namespace(pod_id=pod_id))
            return
        time.sleep(args.interval_seconds)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Guarded Runpod pod lifecycle manager")
    sub = parser.add_subparsers(dest="command", required=True)

    create_p = sub.add_parser("create")
    create_p.set_defaults(func=create)
    create_p.add_argument("--yes", action="store_true", help="acknowledge this starts paid compute")
    create_p.add_argument("--name", default=DEFAULT_POD_NAME)
    create_p.add_argument("--gpu", default=DEFAULT_GPU)
    create_p.add_argument("--gpu-count", type=int, default=1)
    create_p.add_argument("--cloud-type", choices=["SECURE", "COMMUNITY"], default="SECURE")
    create_p.add_argument("--template-id", default=DEFAULT_TEMPLATE)
    create_p.add_argument("--image", default=DEFAULT_IMAGE)
    create_p.add_argument("--container-disk-gb", type=int, default=50)
    create_p.add_argument("--volume-gb", type=int, default=40)
    create_p.add_argument("--min-vcpu-per-gpu", type=int, default=8)
    create_p.add_argument("--min-ram-per-gpu", type=int, default=80)
    create_p.add_argument("--cuda-versions", nargs="+", default=["12.4"])

    status_p = sub.add_parser("status")
    status_p.set_defaults(func=status)
    status_p.add_argument("--pod-id")

    stop_p = sub.add_parser("stop")
    stop_p.set_defaults(func=stop)
    stop_p.add_argument("--pod-id")

    delete_p = sub.add_parser("delete")
    delete_p.set_defaults(func=delete)
    delete_p.add_argument("--pod-id")
    delete_p.add_argument("--yes-delete", action="store_true")

    list_p = sub.add_parser("list")
    list_p.set_defaults(func=list_pods)

    watch_p = sub.add_parser("watch")
    watch_p.set_defaults(func=watch)
    watch_p.add_argument("--pod-id")
    watch_p.add_argument("--max-minutes", type=int, default=90)
    watch_p.add_argument("--max-dollars", type=float, default=6.0)
    watch_p.add_argument("--interval-seconds", type=int, default=60)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        args.func(args)
    except RunpodError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
