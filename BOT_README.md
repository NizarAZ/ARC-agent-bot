# Arc Farming Bot

Config-first Arc testnet farming runner with:
- Real EVM transaction execution pipeline (`web3`) for configured actions
- Persistent profile rotation (round-robin)
- Weighted strategy rotation per profile
- Argparse CLI commands for run/status/report/profiles/strategies
- UnitFlow V2.5 swap and LP wiring with pre-approval transactions
- Optional lightweight social-style actions (`send_gm`, `mint_nft`)

## Setup
1. Copy `.env.example` to `.env` and fill wallet env values.
2. Install deps: `pip install -e .`

## Commands
- `python -m src.main run --dry-run`
- `python -m src.main run --network arc_testnet --strategy balanced`
- `python -m src.main status`
- `python -m src.main report --period weekly --export-csv data/reports/weekly_summary.csv`
- `python -m src.main profiles list`
- `python -m src.main profiles validate`
- `python -m src.main strategies list`
- `python -m src.main strategies show --name balanced`

## Legacy compatibility
Older invocations still work:
- `python -m src.main --dry-run --strategy config/strategy.yaml --risk config/risk_limits.yaml`

## Notes
- `risk_limits.enforce_testnet_only` defaults to `true`.
- Private keys are read only from env vars referenced in `config/profiles.yaml`.
- `config/actions.yaml` is preloaded for Arc Testnet UnitFlow V2.5 contracts:
  - Swap Router: `0x4AA8c7Ac458479d9A4FA5c1481e03061ac76824A`
  - Liquidity Router: `0x0ef57CC428c851e9a9b7cD97190EF3D3EFe4B631`
