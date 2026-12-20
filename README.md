# tokenmeter 📊

**What are your AI coding tools actually costing you?**

You use Claude Code, Codex, Cursor, Copilot — each with its own limits,
its own billing page, its own surprises. `tokenmeter` reads the usage
logs already on your machine and shows one table: tokens and estimated
spend per tool, per model. Local only, nothing leaves your computer.

```bash
uvx tokenmeter
```

```
tool          model                            input      output   est. cost
claude-code   claude-sonnet-4-5            4,210,553     812,904      $24.83
codex         gpt-5                        1,904,221     402,117       $6.40
TOTAL                                                                $31.23
```

## Features

- **Claude Code + Codex** local log parsing (Cursor / Copilot on roadmap)
- Per-tool, per-model token totals with estimated USD cost
- `--json` for scripting, dashboards and CI budget checks
- Zero config, zero API keys, zero telemetry

## Roadmap

- [ ] Cursor & Copilot usage
- [ ] Daily / weekly breakdown and burn-rate projection
- [ ] Budget alerts ("you'll hit your weekly limit on Thursday")
- [ ] HTML dashboard (`tokenmeter --html`)
- [ ] Team mode: aggregate across machines

## License

MIT
