# Security Policy for `o-openrouter-bot`

## Reporting a Vulnerability

If you discover a security issue or potential credential leak vector in `o-openrouter-bot`, please report it privately instead of opening a public issue:

- Use **GitHub Security Advisories** ("Report a vulnerability" under the repository's **Security** tab), or contact the maintainer directly.
- Include reproduction steps, affected files, and any suggested mitigation.

## Credential & Data Hygiene

- OpenRouter API keys are stored outside the repo at `$HOME/.config/octl/openrouter.key` (`0600` permissions) or supplied via `OPENROUTER_API_KEY`.
- Never commit live keys, local caches, or `data/o.db`.
