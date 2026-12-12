# guitar-practice

README.md describes the features, the NixOS module options, how the parts fit together and the song folder format. Read it before changing behavior.

## Rules

- This repo is public and standalone. Keep it a generic guitar app: no names of other services, hosts or paths from the machine that runs it.
- Check with `nix flake check` (importer, normalizer, shellcheck and ruff). A new importer site needs a parser, a `SITES` entry and a test page, as README.md says.
- Keep the README in step with what you change: features, file formats and module options are documented there.

## Gotchas

- `web/index.html` is the whole page. alphaTab runs with `useWorkers: false` and needs absolute URLs, or it never draws.
- Audio copied into `inbox/` by hand must arrive atomically (copy beside it, then `mv`); the path unit reads half-copied files.
- Browser settings (favorites filter, Shapes view, follow) live in localStorage. Testing in a shared browser changes the user's settings; restore them afterwards.
