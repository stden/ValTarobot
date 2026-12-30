<!-- self-improve:managed -->
# HEARTBEAT.md

Use heartbeat/check-ins to maintain ValTarobot.

## Checklist
- Check latest build/test status before making changes
- Rust: run `cargo check -q` and `cargo test -q` when relevant
- JavaScript: run `npm build` and `npm test` when relevant
- Services: verify related systemd/service health after deploys or fixes
- Record successful solutions that worked well
- Record approaches or fixes that did not work
- Promote reusable lessons from `memory/*.md` into `MEMORY.md`

## Silence rule
If nothing needs attention, do not create noise.
