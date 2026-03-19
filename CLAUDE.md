# Email Validator

## Project
Webapplicatie voor het valideren van e-mailadressen (individueel en bulk). Resultaten worden opgeslagen in PostgreSQL met SCD Type 2 geschiedenis.

## Server
- **Port**: 8089
- **URL**: http://localhost:8089
- **Framework**: Flask (Python)

## Branch Strategie
- `main` (stabiel) -> `develop` (actief) -> `feature/*` (nieuw)
- Standaard werkbranch = `develop`

## Database
- **Database**: `email_validator`
- **User**: `postgres`
- **Password**: `postgres`
- **Host**: `localhost:5432`

### Setup
```bash
"C:/Program Files/PostgreSQL/18/bin/psql.exe" -U postgres -c "CREATE DATABASE email_validator;"
"C:/Program Files/PostgreSQL/18/bin/psql.exe" -U postgres -d email_validator -f sql/01_schema.sql
```

## Dependencies
```bash
pip install flask flask-cors psycopg2-binary dnspython openpyxl
```

## Starten
```bash
python serve.py
```

## API Endpoints
| Method | Endpoint | Beschrijving |
|--------|----------|-------------|
| GET | `/` | Frontend |
| POST | `/api/validate` | Enkele e-mail valideren |
| POST | `/api/validate/bulk` | Bulk upload (CSV/Excel/JSON) |
| GET | `/api/batch/<id>` | Batch status en resultaten |
| GET | `/api/history/<email>` | Validatiegeschiedenis |
| GET | `/api/stats` | Dashboard statistieken |
| GET | `/api/export/<id>` | CSV export van batch |
| GET | `/api/recent` | Laatste 50 validaties |

## Validatie Checks
Syntax, DNS, MX Records, SMTP, Disposable, Role-based, Free Provider, Typo suggestie, Catch-all, SPF, DMARC, Gravatar

## Score Berekening (0-100)
- Syntax geldig: +15
- Domein bestaat: +15
- MX geldig: +20
- SMTP geldig: +25
- Niet disposable: +10
- SPF aanwezig: +5
- DMARC aanwezig: +5
- Gravatar gevonden: +5
