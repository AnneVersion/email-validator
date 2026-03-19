# Email Validator

Webapplicatie voor het valideren van e-mailadressen met uitgebreide controles en geschiedenisbijhouding (SCD Type 2).

## Features

- **Enkele validatie**: Valideer individuele e-mailadressen met gedetailleerde resultaten
- **Bulk validatie**: Upload CSV/Excel of plak een lijst met e-mailadressen
- **Dashboard**: Statistieken, grafieken en recente validaties
- **Geschiedenis**: Volledige SCD Type 2 historie per e-mailadres met diff-weergave

### Validatie Checks

| Check | Beschrijving | Punten |
|-------|-------------|--------|
| Syntax | RFC 5321 compliant regex check | +15 |
| Domein DNS | A/AAAA record lookup | +15 |
| MX Records | Mail exchanger records met prioriteit | +20 |
| SMTP | RCPT TO verificatie via port 25 | +25 |
| Disposable | Check tegen ~500+ wegwerpdomein-lijst | +10 |
| SPF | TXT record v=spf1 check | +5 |
| DMARC | _dmarc TXT record check | +5 |
| Gravatar | Profielfoto via MD5 hash | +5 |
| Role-based | Detectie van generieke adressen (info@, admin@, etc.) | - |
| Free provider | Gmail, Yahoo, Outlook, etc. | - |
| Catch-all | Detectie of domein alle adressen accepteert | - |
| Typo suggestie | Automatische correctie van veelvoorkomende typos | - |

### Score Systeem

- **70-100**: Geldig (groen)
- **40-69**: Twijfelachtig (oranje)
- **0-39**: Ongeldig (rood)

## Installatie

### Vereisten

- Python 3.8+
- PostgreSQL 14+

### Database Setup

```bash
# Database aanmaken
"C:/Program Files/PostgreSQL/18/bin/psql.exe" -U postgres -c "CREATE DATABASE email_validator;"

# Schema uitvoeren
"C:/Program Files/PostgreSQL/18/bin/psql.exe" -U postgres -d email_validator -f sql/01_schema.sql
```

### Python Dependencies

```bash
pip install flask flask-cors psycopg2-binary dnspython openpyxl
```

### Server Starten

```bash
python serve.py
```

Open http://localhost:8089 in je browser.

## API

### POST /api/validate
Valideer een enkel e-mailadres.

```json
{"email": "test@example.com"}
```

### POST /api/validate/bulk
Upload CSV/Excel bestand of stuur JSON met e-mailadressen.

```json
{"emails": ["a@example.com", "b@test.com"]}
```

### GET /api/batch/<batch_id>
Status en resultaten van een bulk upload.

### GET /api/history/<email>
Volledige SCD Type 2 geschiedenis voor een e-mailadres.

### GET /api/stats
Dashboard statistieken (totaal, geldig, ongeldig, top domeinen, per dag).

### GET /api/export/<batch_id>
Download resultaten als CSV bestand.

### GET /api/recent
Laatste 50 gevalideerde e-mailadressen.

## Technologie

- **Backend**: Flask (Python)
- **Database**: PostgreSQL met SCD Type 2
- **Frontend**: Vanilla HTML/CSS/JS
- **DNS**: dnspython
- **Port**: 8089
