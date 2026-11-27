## Contributing

Contributions that improve research validity, reproducibility, privacy, accessibility, or usability are welcome. For larger changes, open an issue to discuss the approach before starting implementation.

## Development setup

Requirements and setup instructions are in the root [README](README.md). Install the locked dependencies, then run the checks from the repository root:

```sh
uv sync --all-groups
cd apps/web && pnpm install --frozen-lockfile
cd ../.. && make lint && make test
```

## Contribution guidelines

- Add or update deterministic tests for behavior changes.
- Keep prediction features restricted to information in the initial user message.
- Label synthetic examples and weak heuristic targets clearly; do not present them as validated research findings.
- Do not add raw conversations, credentials, local datasets, model artifacts, or private user content.
- Check source terms before adding datasets or redistributing derived artifacts.
- Update documentation when behavior, limitations, or commands change.
- Use clear commit messages and describe verification in pull requests.

Report bugs and propose improvements through the repository's issue tracker. Do not include private conversation data, credentials, or other sensitive information in issues.
