# Laptop launchers archived on 2026-12-15

These scripts assume the laptop checkout is at `~/vad-final`, the helper
Python files are copied into `~/vad-final/.workflow-local/`, and the Pi
checkout is at `~/vision-active-docking-hwp0`. The archived copies use
`VAD_PI` for the SSH destination (user@host). No device address is stored.

The original and V2 launchers are preserved separately. Live modes and
`vad-demo` without arguments can start fans. Do not run unattended.
`vad-approve` is a historical HW-P5 workflow tool that can change approval
records. Do not run it to restore the archive.

The 54 laptop copies in `logs/raw/geometry-20261215/` are unedited traces,
not validated trials. Each row contains elapsed time, blobs and markers.
The manifest lists SHA-256 hashes, line counts and malformed line numbers.
Five files are empty, two contain one row, and the final row of the
160225 trace is incomplete. Exclude that row when parsing.
