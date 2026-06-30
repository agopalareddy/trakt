# Contributing

Thanks for your interest in this project. Pull requests are welcome.

## What this repo is

- **[README.md](./README.md)** — the Google Takeout → trakt.tv import guide. The main entry point.
- **[examples/](./examples/)** — sample CSV and JSON in the trakt format.
- **[trakt-bulkops/](./trakt-bulkops/)** — a Python CLI for the cases the trakt v3 site's built-in tools don't cover: bulk remove plays from a specific date, and headless/scriptable runs. For routine dedup, use trakt's built-in *History Cleanup → Remove Rewatches* — see the [main README](./README.md#after-import-handling-duplicates).
- **[LICENSE](./LICENSE)** — MIT.

## Reporting issues

Open an issue at <https://github.com/agopalareddy/trakt/issues>. Include:

- What you were doing (which step of the guide, which file).
- What you expected.
- What actually happened.
- For conversion issues: a snippet of the source file and the broken output, redacted of any personal titles if you don't want them public.

For trakt.tv API issues, contact `support@trakt.tv` directly — this repo can't fix backend behavior.

## Submitting changes

1. Fork the repo and create a branch from `main`.
2. For the import guide (README.md), changes are documentation-only — no tests needed.
3. For `trakt-bulkops/`, run it against your own trakt data first; the CLI deletes history items.
4. Keep PRs focused. One change per PR.
5. Don't commit personal data — see `.gitignore` for what's excluded.

## Code of conduct

Be kind. This is a small project; everyone using it is a person with a watchlist.

## License

By contributing, you agree that your contributions will be licensed under the [MIT License](./LICENSE).
