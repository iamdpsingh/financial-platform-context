# Security Standards

Status: proposed baseline; detailed controls require component-specific design.

- Keep credentials, private keys, tokens, and private financial records out of repositories and logs.
- Identify trust boundaries and access requirements for each component.
- Use least-privilege access, input validation, and auditable changes where applicable.
- Document data licenses, retention requirements, and sensitive-data handling before ingestion.
- Define recovery and incident procedures for deployed components.
- Do not treat inclusion of a trading component as authorization to place live trades, move funds, or expose services publicly.

Identity provider, secrets management, encryption configuration, authorization model, and compliance obligations remain undecided.
