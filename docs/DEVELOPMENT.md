# Development

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
python -m pytest -q
ruff check .
```

Copy `.env.example` to `.env`. Never commit `.env`, database files, or secrets.
