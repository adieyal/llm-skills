# Packet Design Guidance

One packet owns one coherent behavior change and the smallest path set that can
prove it. Use dependencies for sequencing. Do not duplicate a criterion's prose
inside packets: reference its stable ID through `advances`.

Treat a new public contract, owner, migration, registry, dependency-injection
assembly, or generated canonical artifact as a single declared owner. Add an
integration packet only if real reconciliation or cross-boundary work remains;
otherwise use `integration.mode: proof_only`.
