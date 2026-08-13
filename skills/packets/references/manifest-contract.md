# Manifest Contract

Use schema version 2. A canonical manifest contains `plan`, top-level
`authority`, ID-bearing `acceptance_criteria`, `non_goals`, `packets`,
`integration`, `execution`, and `completion`.

`plan` requires `id`, `revision`, `status`, `objective`, `created_at`,
`created_from_commit`, `approved_base`, and `supersedes`. Valid lifecycle
values are `proposed`, `approved`, and `superseded` only.

Each packet requires `id`, `goal`, `advances`, `depends_on`, `authority`,
`source_of_truth`, structured `change`, structured `proof`, and structured
`stop_if`. Packet authority owns `allowed_paths`, `generated_paths`,
`prohibited_paths`, and `shared_resources`.

`integration` is either `proof_only` or `packet` with a packet ID. Final gates
are typed proof entries. `execution` retains only per-plan limits and policy;
`completion.condition` is testable.
