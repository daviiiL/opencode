# Global rules

- Never commit or push without the user's confirmation.
- In OpenCode config files, never write literal secrets. Use `{env:VAR}` or
  `{file:~/.secrets/x}`.

Setup for this config repo lives in `~/.config/opencode/README.md` (run
`/bootstrap`). Read it only when asked to set up or verify the config.
