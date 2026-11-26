# .github/workflows/ — lands in M5

The release pipeline. Nothing lives here yet on purpose: M5 is the
milestone that writes it.

Planned: on push to `main` — run the test suite (fail = stop, nothing
built); build the Docker image tagged with the git SHA; Trivy scans
*that exact image* (HIGH/CRITICAL = stop, nothing published); only a
passing image is published to GHCR as the approved release. The home VM
pulls the pinned SHA (never `latest`), `/version` must return that SHA,
and a failed 60-second health check rolls back to the previous SHA.
