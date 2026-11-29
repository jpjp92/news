# Commit workflow

- Before every commit, inspect the exact staged file list and diff. Stage explicit paths so unrelated files are not included.
- Run `python3 tools/check_staged_secrets.py` and `git diff --cached --check` before every commit. Fix any findings before committing; never print secret values while investigating.
- Keep real `.env` files, ADC credentials, tokens, logs, caches, and model weights out of commits. `.env.example` may contain placeholders only.
- Split commits by purpose and include relevant documentation and validation results with each change.
- The user always performs pushes. Do not run `git push` unless the user explicitly changes this instruction.
