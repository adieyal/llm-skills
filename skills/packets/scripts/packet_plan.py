#!/usr/bin/env python3
"""Compile-time validation and utilities for packet manifests."""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any, cast

import yaml


class PlanError(ValueError):
    pass


def object_value(value: object) -> dict[str, Any]:
    return cast(dict[str, Any], value) if isinstance(value, dict) else {}


def list_value(value: object) -> list[Any]:
    return list(value) if isinstance(value, list) else []


def load(path: Path) -> dict[str, Any]:
    try:
        value = yaml.safe_load(path.read_text())
    except (OSError, yaml.YAMLError) as exc:
        raise PlanError(f"cannot read {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise PlanError(f"manifest must contain an object: {path}")
    return cast(dict[str, Any], value)


def write(path: Path, value: Mapping[str, Any]) -> None:
    with tempfile.NamedTemporaryFile(
        "w", dir=path.parent, prefix=f".{path.name}.", delete=False
    ) as stream:
        yaml.safe_dump(dict(value), stream, sort_keys=False, allow_unicode=True)
        temporary = Path(stream.name)
    os.replace(temporary, path)


def packet_id(packet: Mapping[str, Any]) -> str:
    return str(packet.get("id", ""))


def authority(packet: Mapping[str, Any]) -> dict[str, Any]:
    return object_value(packet.get("authority"))


def paths(packet: Mapping[str, Any]) -> list[str]:
    data = authority(packet)
    return [
        str(item)
        for item in list_value(data.get("allowed_paths"))
        + list_value(data.get("generated_paths"))
    ]


def resources(packet: Mapping[str, Any]) -> set[str]:
    return {str(item) for item in list_value(authority(packet).get("shared_resources"))}


def prefix(pattern: str) -> str:
    known = []
    for part in PurePosixPath(pattern).parts:
        if any(character in part for character in "*?["):
            break
        known.append(part)
    return PurePosixPath(*known).as_posix() if known else ""


def overlaps(left: str, right: str) -> bool:
    left_prefix, right_prefix = prefix(left).rstrip("/"), prefix(right).rstrip("/")
    if not left_prefix or not right_prefix:
        return True
    return (
        left_prefix == right_prefix
        or left_prefix.startswith(f"{right_prefix}/")
        or right_prefix.startswith(f"{left_prefix}/")
    )


def waves(packets: Sequence[dict[str, Any]]) -> list[list[str]]:
    graph = {
        packet_id(packet): {str(item) for item in list_value(packet.get("depends_on"))}
        for packet in packets
    }
    known: set[str] = set(graph)
    remaining: set[str] = set(graph)
    complete: set[str] = set()
    if any(
        dependency not in known
        for dependencies in graph.values()
        for dependency in dependencies
    ):
        raise PlanError("a dependency references an unknown packet")
    result = []
    while remaining:
        wave = sorted(item for item in remaining if graph[item] <= complete)
        if not wave:
            raise PlanError("packet dependency graph is cyclic")
        result.append(wave)
        complete.update(wave)
        remaining.difference_update(wave)
    return result


def proof_errors(
    entries: Sequence[object], known_criteria: set[str], phase: str
) -> list[str]:
    errors = []
    for item in entries:
        proof = object_value(item)
        proof_id = str(proof.get("id", "<unknown>"))
        proves = object_value(proof.get("proves"))
        if not proof.get("id") or not proof.get("command"):
            errors.append(f"{phase} proof {proof_id} requires id and command")
        if proof.get("phase") != phase:
            errors.append(f"{phase} proof {proof_id} has incorrect phase")
        criteria = {str(value) for value in list_value(proves.get("criteria"))}
        if not criteria or not criteria <= known_criteria:
            errors.append(f"{phase} proof {proof_id} has unknown or missing criteria")
        if not list_value(proves.get("risks")):
            errors.append(f"{phase} proof {proof_id} requires named risks")
        if object_value(proof.get("expected")).get("exit_code") != 0:
            errors.append(f"{phase} proof {proof_id} must expect exit code 0")
    return errors


def validate(path: Path) -> dict[str, Any]:
    try:
        manifest = load(path)
    except PlanError as exc:
        return {"valid": False, "errors": [str(exc)], "warnings": []}
    errors: list[str] = []
    warnings: list[str] = []
    plan = object_value(manifest.get("plan"))
    if manifest.get("schema_version") != 2:
        errors.append("schema_version must be 2")
    for key in (
        "id",
        "revision",
        "status",
        "objective",
        "created_at",
        "created_from_commit",
        "approved_base",
        "supersedes",
    ):
        if key not in plan:
            errors.append(f"plan.{key} is required")
    if plan.get("status") not in {"proposed", "approved", "superseded"}:
        errors.append("plan.status must be proposed, approved, or superseded")
    criteria = list_value(manifest.get("acceptance_criteria"))
    criterion_ids = [str(object_value(item).get("id", "")) for item in criteria]
    if (
        not criteria
        or any(not item for item in criterion_ids)
        or len(set(criterion_ids)) != len(criterion_ids)
    ):
        errors.append("acceptance criteria require unique stable IDs")
    known_criteria = set(criterion_ids)
    packet_list = [object_value(item) for item in list_value(manifest.get("packets"))]
    packet_ids = [packet_id(packet) for packet in packet_list]
    if (
        not packet_list
        or any(not item for item in packet_ids)
        or len(set(packet_ids)) != len(packet_ids)
    ):
        errors.append("packets require unique stable IDs")
    covered = set()
    for packet in packet_list:
        current = packet_id(packet) or "<unknown>"
        advances = {str(item) for item in list_value(packet.get("advances"))}
        covered.update(advances)
        if not advances or not advances <= known_criteria:
            errors.append(f"{current}: advances must reference known criteria")
        required_authority = authority(packet)
        for key in (
            "allowed_paths",
            "generated_paths",
            "prohibited_paths",
            "shared_resources",
        ):
            if key not in required_authority:
                errors.append(f"{current}: authority.{key} is required")
        if not list_value(packet.get("source_of_truth")):
            errors.append(f"{current}: source_of_truth is required")
        change = object_value(packet.get("change"))
        if not list_value(change.get("required")) or "exclusions" not in change:
            errors.append(
                f"{current}: change.required and change.exclusions are required"
            )
        errors.extend(
            proof_errors(list_value(packet.get("proof")), known_criteria, "packet")
        )
        for stop in list_value(packet.get("stop_if")):
            condition = object_value(stop)
            if not condition.get("kind") or not condition.get("condition"):
                errors.append(f"{current}: stop_if entries require kind and condition")
    if not known_criteria <= covered:
        errors.append(
            f"criteria not advanced by packets: {', '.join(sorted(known_criteria - covered))}"
        )
    try:
        derived_waves = waves(packet_list)
    except PlanError as exc:
        errors.append(str(exc))
        derived_waves = []
    by_id = {packet_id(packet): packet for packet in packet_list}
    for number, wave in enumerate(derived_waves, start=1):
        for index, left_id in enumerate(wave):
            for right_id in wave[index + 1 :]:
                left, right = by_id[left_id], by_id[right_id]
                if any(overlaps(a, b) for a in paths(left) for b in paths(right)):
                    errors.append(
                        f"wave {number}: path overlap between {left_id} and {right_id}"
                    )
                shared = resources(left) & resources(right)
                if shared:
                    errors.append(
                        f"wave {number}: resource conflict between {left_id} and {right_id}"
                    )
    integration = object_value(manifest.get("integration"))
    mode = integration.get("mode")
    if mode not in {"proof_only", "packet"}:
        errors.append("integration.mode must be proof_only or packet")
    if mode == "packet" and str(integration.get("packet_id", "")) not in set(
        packet_ids
    ):
        errors.append("integration.packet_id must reference a packet")
    errors.extend(
        proof_errors(
            list_value(integration.get("final_gates")), known_criteria, "final"
        )
    )
    execution = object_value(manifest.get("execution"))
    max_parallel = execution.get("max_parallel_agents")
    if not isinstance(max_parallel, int) or max_parallel < 1:
        errors.append("execution.max_parallel_agents must be a positive integer")
    if execution.get("commit_policy") not in {"no_commits", "commits_allowed"}:
        errors.append("execution.commit_policy is required")
    if not isinstance(execution.get("production_actions_authorized"), bool):
        errors.append("execution.production_actions_authorized must be boolean")
    repair_cap = object_value(execution.get("audit")).get("max_repair_iterations")
    if not isinstance(repair_cap, int) or not 0 <= repair_cap <= 3:
        errors.append("execution.audit.max_repair_iterations must be 0 through 3")
    if not object_value(manifest.get("completion")).get("condition"):
        errors.append("completion.condition is required")
    return {
        "valid": not errors,
        "plan_id": plan.get("id"),
        "revision": plan.get("revision"),
        "status": plan.get("status"),
        "derived_parallel_waves": derived_waves,
        "warnings": warnings,
        "errors": errors,
    }


def project(path: Path, requested_id: str) -> dict[str, Any]:
    manifest = load(path)
    packet = next(
        (
            item
            for item in list_value(manifest.get("packets"))
            if object_value(item).get("id") == requested_id
        ),
        None,
    )
    if packet is None:
        raise PlanError(f"unknown packet: {requested_id}")
    return {
        "plan": object_value(manifest.get("plan")),
        "authority": list_value(manifest.get("authority")),
        "acceptance_criteria": list_value(manifest.get("acceptance_criteria")),
        "packet": object_value(packet),
        "execution": object_value(manifest.get("execution")),
    }


def summarize(path: Path) -> dict[str, Any]:
    result = validate(path)
    if not result["valid"]:
        return result
    manifest = load(path)
    return {
        **result,
        "objective": object_value(manifest.get("plan")).get("objective"),
        "packet_count": len(list_value(manifest.get("packets"))),
        "integration": object_value(manifest.get("integration")).get("mode"),
    }


def approve(path: Path, base: str) -> dict[str, Any]:
    manifest = load(path)
    plan = object_value(manifest.get("plan"))
    if plan.get("status") != "proposed":
        raise PlanError("only proposed plans may be approved")
    plan["approved_base"] = base
    plan["status"] = "approved"
    manifest["plan"] = plan
    result = validate_after_write(path, manifest)
    write(path, manifest)
    return result


def validate_after_write(path: Path, manifest: Mapping[str, Any]) -> dict[str, Any]:
    with tempfile.NamedTemporaryFile(
        "w", dir=path.parent, prefix=f".{path.name}.validate.", delete=False
    ) as stream:
        yaml.safe_dump(dict(manifest), stream, sort_keys=False, allow_unicode=True)
        temporary = Path(stream.name)
    try:
        result = validate(temporary)
    finally:
        temporary.unlink(missing_ok=True)
    if not result["valid"]:
        raise PlanError("refusing approval because manifest validation failed")
    return result


def emit(value: Mapping[str, Any], code: int = 0) -> None:
    print(json.dumps(value, indent=2, sort_keys=True, default=str))
    raise SystemExit(code)


def main() -> None:
    parser = argparse.ArgumentParser(prog="packet-plan")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("validate", "summarize"):
        command = commands.add_parser(name)
        command.add_argument("plan")
    approval = commands.add_parser("approve")
    approval.add_argument("plan")
    approval.add_argument("--base", required=True)
    projection = commands.add_parser("project")
    projection.add_argument("plan")
    projection.add_argument("packet_id")
    args = parser.parse_args()
    try:
        if args.command == "validate":
            result = validate(Path(args.plan))
            emit(result, 0 if result["valid"] else 1)
        if args.command == "summarize":
            emit(summarize(Path(args.plan)))
        if args.command == "approve":
            emit(approve(Path(args.plan), args.base))
        emit(project(Path(args.plan), args.packet_id))
    except (PlanError, OSError) as exc:
        emit({"error": str(exc)}, 2)


if __name__ == "__main__":
    main()
