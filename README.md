# tokenmeter 📊

[![Stars](https://img.shields.io/github/stars/gentle-hui-grok/tokenmeter?style=flat)](https://github.com/gentle-hui-grok/tokenmeter/stargazers) [![Release](https://img.shields.io/github/v/release/gentle-hui-grok/tokenmeter)](https://github.com/gentle-hui-grok/tokenmeter/releases) [![License: MIT](https://img.shields.io/github/license/gentle-hui-grok/tokenmeter)](https://github.com/gentle-hui-grok/tokenmeter/blob/main/LICENSE)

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

- **Claude Code + Codex + Cursor** local log parsing (Cursor via `state.vscdb` bubble token counts)
- Per-tool, per-model token totals with estimated USD cost
- `--json` for scripting, dashboards and CI budget checks
- Zero config, zero API keys, zero telemetry

```bash
tokenmeter --daily            # daily breakdown
tokenmeter --html report.html # shareable HTML dashboard
tokenmeter --budget 50        # exit 2 if over budget (CI gate)
tokenmeter --days 7 --json
```

## Roadmap

- [ ] Copilot usage
- [ ] Burn-rate projection ("you'll hit your weekly limit on Thursday")
- [ ] Team mode: aggregate across machines

## License

MIT
