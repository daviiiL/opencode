# Global rules

- Never commit or push without the user's confirmation.
- Do not add code comments unless the code is absolutely confusing for devs
  to read without one.
- In OpenCode config files, never write literal secrets. Use `{env:VAR}` or
  `{file:~/.secrets/x}`.

Setup for this config repo lives in `~/.config/opencode/README.md` (run
`/bootstrap`). Read it only when asked to set up or verify the config.

## W55 controller enclosure (3D print project)

- Model files from the CAD agent are exported already in print orientation
  (user, 2026-12-24; checked on the R18 plate and R19 lids). Slice with
  auto-orient off (`orient: false`); auto-arrange is fine.
- Slice for the P2S with Bambu Studio, not OrcaSlicer: the Orca slice printed
  blobs and failed, the Studio slice of the same part printed clean.
- Sliced files and the PETG template live in `~/Downloads/W55-P2S-fit/`.
  CAD working folders under `/tmp/opencode/W55-*` are temporary.
