from __future__ import annotations

import importlib.util
from pathlib import Path

import yaml


SCRIPT = Path(__file__).parents[1] / "scripts" / "packet_plan.py"
SPEC = importlib.util.spec_from_file_location("packet_plan", SCRIPT)
assert SPEC and SPEC.loader
packet_plan = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(packet_plan)
GOAL_SCRIPT = Path("/home/adi/.codex/skills/packet-goal/scripts/packet_goal.py")
GOAL_SPEC = importlib.util.spec_from_file_location("packet_goal", GOAL_SCRIPT)
assert GOAL_SPEC and GOAL_SPEC.loader
packet_goal = importlib.util.module_from_spec(GOAL_SPEC)
GOAL_SPEC.loader.exec_module(packet_goal)


def manifest(status: str = "proposed") -> dict:
    return {
        "schema_version": 2,
        "plan": {
            "id": "demo-plan",
            "revision": 1,
            "status": status,
            "objective": "Deliver the bounded change",
            "created_at": "2026-08-04T15:19:00+03:00",
            "created_from_commit": "abc123",
            "approved_base": "abc123",
            "supersedes": None,
        },
        "authority": ["architecture/owner.yaml#demo"],
        "acceptance_criteria": [
            {"id": "AC-01", "criterion": "First behavior works."},
            {"id": "AC-02", "criterion": "Second behavior works."},
        ],
        "non_goals": ["No production deployment."],
        "packets": [
            {
                "id": "P1",
                "goal": "Implement the first behavior.",
                "advances": ["AC-01"],
                "depends_on": [],
                "authority": {
                    "allowed_paths": ["src/one.py"],
                    "generated_paths": [],
                    "prohibited_paths": [],
                    "shared_resources": [],
                },
                "source_of_truth": ["src/contracts.py"],
                "change": {
                    "required": ["Implement the first behavior."],
                    "exclusions": [],
                },
                "proof": [
                    {
                        "id": "PF-P1",
                        "command": "pytest test_one.py -q",
                        "proves": {
                            "criteria": ["AC-01"],
                            "risks": ["first-regression"],
                        },
                        "phase": "packet",
                        "expected": {"exit_code": 0},
                    }
                ],
                "stop_if": [],
            },
            {
                "id": "P2",
                "goal": "Implement the second behavior.",
                "advances": ["AC-02"],
                "depends_on": ["P1"],
                "authority": {
                    "allowed_paths": ["src/two.py"],
                    "generated_paths": [],
                    "prohibited_paths": [],
                    "shared_resources": [],
                },
                "source_of_truth": ["src/contracts.py"],
                "change": {
                    "required": ["Implement the second behavior."],
                    "exclusions": [],
                },
                "proof": [
                    {
                        "id": "PF-P2",
                        "command": "pytest test_two.py -q",
                        "proves": {
                            "criteria": ["AC-02"],
                            "risks": ["second-regression"],
                        },
                        "phase": "packet",
                        "expected": {"exit_code": 0},
                    }
                ],
                "stop_if": [],
            },
        ],
        "integration": {
            "mode": "proof_only",
            "final_gates": [
                {
                    "id": "PF-FINAL",
                    "command": "pytest -q",
                    "proves": {
                        "criteria": ["AC-01", "AC-02"],
                        "risks": ["integration-regression"],
                    },
                    "phase": "final",
                    "expected": {"exit_code": 0},
                }
            ],
        },
        "execution": {
            "max_parallel_agents": 3,
            "commit_policy": "no_commits",
            "production_actions_authorized": False,
            "audit": {"level": "standard", "max_repair_iterations": 1},
        },
        "completion": {"condition": "All required proofs pass."},
    }


def write_plan(tmp_path: Path, value: dict | None = None) -> Path:
    path = tmp_path / ".agent-packets" / "demo-plan.yaml"
    path.parent.mkdir()
    path.write_text(yaml.safe_dump(value or manifest(), sort_keys=False))
    return path


def test_validate_and_summarize_canonical_plan(tmp_path: Path) -> None:
    path = write_plan(tmp_path)

    result = packet_plan.validate(path)
    summary = packet_plan.summarize(path)

    assert result["valid"] is True
    assert result["derived_parallel_waves"] == [["P1"], ["P2"]]
    assert summary["packet_count"] == 2


def test_validation_rejects_same_wave_path_conflict(tmp_path: Path) -> None:
    value = manifest()
    value["packets"][1]["depends_on"] = []
    value["packets"][1]["authority"]["allowed_paths"] = ["src"]

    result = packet_plan.validate(write_plan(tmp_path, value))

    assert result["valid"] is False
    assert any("path overlap" in error for error in result["errors"])


def test_approval_is_explicit_and_validated(tmp_path: Path) -> None:
    path = write_plan(tmp_path)

    result = packet_plan.approve(path, "def456")

    assert result["valid"] is True
    approved = yaml.safe_load(path.read_text())
    assert approved["plan"]["status"] == "approved"
    assert approved["plan"]["approved_base"] == "def456"


def test_projection_is_limited_to_one_packet(tmp_path: Path) -> None:
    projection = packet_plan.project(write_plan(tmp_path), "P1")

    assert projection["packet"]["id"] == "P1"
    assert projection["packet"]["authority"]["allowed_paths"] == ["src/one.py"]


def test_packet_goal_accepts_approved_v2_manifest(tmp_path: Path) -> None:
    path = write_plan(tmp_path, manifest(status="approved"))

    validation = packet_goal.validate_plan(path)
    initialized = packet_goal.initialize_run(path)
    projection = packet_goal.packet_projection(path, "P1")

    assert validation["valid"] is True
    assert Path(initialized["run_path"]).suffix == ".yaml"
    assert projection["authority"]["allowed_paths"] == ["src/one.py"]
