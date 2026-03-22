# Email Validator - Claude Code Instructies

## 1. Project Overzicht

Webapplicatie voor het valideren van e-mailadressen (individueel en bulk). Resultaten worden opgeslagen in PostgreSQL met SCD Type 2 geschiedenis.

| | |
|---|---|
| **Locatie** | `E:\scripts\webscraper\CBSbuurt\email-validator\` |
| **URL** | http://localhost:8089 |
| **GitHub** | AnneVersion/email-validator |
| **Stack** | Flask (Python) + PostgreSQL |
| **Port** | 8089 |
| **Thema** | Donker (#0a0f1a), neon groen (#39ff14), Inter lettertype |
| **Frontend** | Single-page `index.html` met Material Icons |

## 2. Starten

### Dependencies installeren
```bash
pip install flask flask-cors psycopg2-binary dnspython openpyxl
```

### Database aanmaken (eenmalig)
```bash
"C:/Program Files/PostgreSQL/18/bin/psql.exe" -U postgres -c "CREATE DATABASE email_validator;"
"C:/Program Files/PostgreSQL/18/bin/psql.exe" -U postgres -d email_validator -f sql/01_schema.sql
```

### Server starten
```bash
cd E:\scripts\webscraper\CBSbuurt\email-validator
python serve.py
```
Open http://localhost:8089 in de browser.

## 3. Branch-strategie

- **main** = stabiel/productie
- **develop** = dagelijkse ontwikkeling (standaard werkbranch)
- **feature/*** = nieuwe features, maak aan vanuit develop
- Alleen mergen naar `main` als het stabiel is

## 4. Architectuur

### Bestanden
```
email-validator/
├── CLAUDE.md          # Dit bestand
├── README.md          # GitHub README
├── serve.py           # Flask API server + alle validatielogica
├── index.html         # Complete frontend (single-page app, 4 tabs)
└── sql/
    └── 01_schema.sql  # Database schema (email_checks + bulk_uploads)
```

### Architectuur overzicht
- **serve.py** bevat alles: Flask app, database operaties, alle 14 validatie checks, score berekening, SCD Type 2 logica, bulk processing (threaded), disposable/free provider lijsten, typo correctie
- **index.html** is een complete single-page app met tabs, styling, en alle frontend logica
- Geen aparte JS/CSS bestanden, geen templates, geen ORM

### API Endpoints
| Method | Endpoint | Beschrijving |
|--------|----------|-------------|
| GET | `/` | Frontend (index.html) |
| POST | `/api/validate` | Enkele e-mail valideren |
| POST | `/api/validate/bulk` | Bulk upload (CSV/Excel/JSON) |
| GET | `/api/batch/<id>` | Batch status en resultaten |
| GET | `/api/history/<email>` | SCD Type 2 validatiegeschiedenis |
| GET | `/api/stats` | Dashboard statistieken |
| GET | `/api/export/<id>` | CSV export van batch resultaten |
| GET | `/api/recent` | Laatste 50 validaties |
| POST | `/api/verify-send` | Bounce test (SMTP verificatie) |

## 5. Key Features

### 14 Validatie Checks
| # | Check | Beschrijving | Methode |
|---|-------|-------------|---------|
| 1 | **Syntax** | RFC 5321 formaat, max 320 tekens, lokaal deel max 64 | Regex |
| 2 | **DNS** | Domein bestaat (A + AAAA records) | dnspython |
| 3 | **MX Records** | Mail servers met prioriteit en IP resolutie | dnspython |
| 4 | **SMTP** | RCPT TO verificatie op primaire MX server | smtplib, poort 25 |
| 5 | **Disposable** | 500+ wegwerp-domeinen (mailinator, guerrillamail, etc.) | Statische set |
| 6 | **Role-based** | 27 functionele adressen (info@, admin@, support@, etc.) | Statische set |
| 7 | **Free Provider** | Gmail, Outlook, Yahoo, NL providers (kpnmail, ziggo, xs4all, etc.) | Statische set |
| 8 | **Catch-all** | Accepteert domein alle adressen? Test met random adres | SMTP |
| 9 | **SPF** | Sender Policy Framework TXT record | dnspython |
| 10 | **DKIM** | DomainKeys (kan niet zonder mail te sturen, altijd `null`) | N/A |
| 11 | **DMARC** | `_dmarc.domein` TXT record | dnspython |
| 12 | **Gravatar** | Profielfoto gekoppeld aan e-mailadres | MD5 hash + HTTP HEAD |
| 13 | **Typo suggestie** | 40+ veelgemaakte typos (gmial.com -> gmail.com, etc.) | Statische map |
| 14 | **Bounce test** | SMTP response codes (550, 551, 552, 553, 554) | smtplib |

### Score Berekening (0-100)
| Check | Punten |
|-------|--------|
| Syntax geldig | +15 |
| Domein bestaat | +15 |
| MX Records gevonden | +20 |
| SMTP geverifieerd | +25 |
| Niet disposable | +10 |
| SPF aanwezig | +5 |
| DMARC aanwezig | +5 |
| Gravatar gevonden | +5 |
| **Totaal** | **100** |

Een e-mail is `is_valid = TRUE` als score >= 40.

### Provider Detectie
Twee methodes:
1. **Statisch**: directe domein-naar-naam mapping (gmail.com -> Google Gmail)
2. **Dynamisch via MX**: hostname patronen in MX records (protection.outlook.com -> Microsoft, googlemail -> Google Workspace, pphosted -> Proofpoint, transip.nl -> TransIP, etc.)

### SCD Type 2 Geschiedenis
- Bij hervalidatie: bestaand record afgesloten met `geldig_tot = NOW()`, `is_actueel = FALSE`
- Nieuw record ingevoegd met `geldig_van = NOW()`, `is_actueel = TRUE`
- Volledige validatiegeschiedenis per e-mailadres behouden

### Bulk Upload
- Ondersteunt CSV en Excel (.xlsx/.xls) bestanden
- Automatische e-mail extractie uit alle cellen met `@`
- Deduplicatie voor verzending
- Achtergrond verwerking via threading
- Voortgang bijhouden in `bulk_uploads` tabel
- CSV export van resultaten

### 4 Tabs (Frontend)
1. **Enkele Validatie** - Individueel e-mailadres valideren, resultaat met score en alle checks
2. **Bulk Validatie** - CSV/Excel upload of JSON, voortgangsbalk, resultaten tabel
3. **Dashboard** - Statistieken: totaal, geldig/ongeldig, gemiddelde score, top domeinen, checks per dag
4. **Geschiedenis** - Laatste 50 validaties met SCD Type 2 historie per adres

### Klikbare Checks
Elke check in het resultaat is uitklapbaar met gedetailleerde uitleg.

## 6. Database Schema

**Database**: `email_validator` | **User**: `postgres` | **Password**: `postgres` | **Host**: `localhost:5432`

### Tabel: `email_checks`
| Kolom | Type | Beschrijving |
|-------|------|-------------|
| `id` | SERIAL PK | Auto-increment ID |
| `email` | VARCHAR(320) | Het gevalideerde e-mailadres |
| `is_valid` | BOOLEAN | Eindoordeel (score >= 40) |
| `score` | INTEGER (0-100) | Totaalscore |
| `syntax_valid` | BOOLEAN | Syntax check resultaat |
| `syntax_error` | VARCHAR(255) | Foutmelding bij ongeldige syntax |
| `domain_exists` | BOOLEAN | DNS A/AAAA lookup |
| `domain` | VARCHAR(255) | Domein deel van e-mail |
| `mx_records` | JSONB | MX records met prioriteit, host, IP |
| `mx_valid` | BOOLEAN | Heeft geldige MX records |
| `smtp_valid` | BOOLEAN | SMTP RCPT TO resultaat (null = onbekend) |
| `smtp_response` | VARCHAR(255) | SMTP server antwoord |
| `is_disposable` | BOOLEAN | Wegwerp-adres |
| `is_role_based` | BOOLEAN | Functioneel adres (info@, admin@) |
| `is_free_provider` | BOOLEAN | Gratis provider |
| `provider_name` | VARCHAR(100) | Naam van de provider |
| `is_catch_all` | BOOLEAN | Catch-all domein |
| `has_spf` | BOOLEAN | SPF record aanwezig |
| `has_dkim` | BOOLEAN | DKIM (altijd null) |
| `has_dmarc` | BOOLEAN | DMARC record aanwezig |
| `spf_record` | TEXT | Volledige SPF TXT record |
| `dmarc_record` | TEXT | Volledige DMARC TXT record |
| `has_gravatar` | BOOLEAN | Gravatar profiel gevonden |
| `typo_suggestion` | VARCHAR(320) | Suggestie bij typo |
| `check_source` | VARCHAR(50) | 'web' of 'bulk' |
| `batch_id` | UUID | Link naar bulk_uploads |
| `geldig_van` | TIMESTAMP | SCD Type 2: start geldigheid |
| `geldig_tot` | TIMESTAMP | SCD Type 2: einde geldigheid |
| `is_actueel` | BOOLEAN | SCD Type 2: actueel record |
| `created_at` | TIMESTAMP | Aanmaakdatum |

### Tabel: `bulk_uploads`
| Kolom | Type | Beschrijving |
|-------|------|-------------|
| `id` | UUID PK | Batch ID |
| `filename` | VARCHAR(255) | Naam van het geupload bestand |
| `total_count` | INTEGER | Totaal aantal e-mails |
| `processed_count` | INTEGER | Aantal verwerkt |
| `valid_count` | INTEGER | Aantal geldig |
| `invalid_count` | INTEGER | Aantal ongeldig |
| `status` | VARCHAR(20) | pending / processing / completed |
| `created_at` | TIMESTAMP | Aanmaakdatum |
| `completed_at` | TIMESTAMP | Voltooiingsdatum |

### Indexes
- `idx_email` op `email_checks(email)`
- `idx_email_actueel` op `email_checks(email, is_actueel)` WHERE `is_actueel = TRUE`
- `idx_batch` op `email_checks(batch_id)` WHERE `batch_id IS NOT NULL`
- `idx_geldig` op `email_checks(geldig_van, geldig_tot)`

## 7. Startup Checklist

### Vereisten
- [x] Python 3.x geinstalleerd
- [x] PostgreSQL 18 draait op localhost:5432
- [x] Dependencies geinstalleerd (`pip install flask flask-cors psycopg2-binary dnspython openpyxl`)

### Eerste keer opstarten
```bash
# 1. Database aanmaken
"C:/Program Files/PostgreSQL/18/bin/psql.exe" -U postgres -c "CREATE DATABASE email_validator;"

# 2. Schema laden
"C:/Program Files/PostgreSQL/18/bin/psql.exe" -U postgres -d email_validator -f sql/01_schema.sql

# 3. Server starten
cd E:\scripts\webscraper\CBSbuurt\email-validator
python serve.py
```

### Testen
```bash
# Test 1: Server draait?
curl http://localhost:8089/

# Test 2: Enkele validatie
curl -X POST http://localhost:8089/api/validate -H "Content-Type: application/json" -d "{\"email\": \"test@gmail.com\"}"

# Test 3: Dashboard stats
curl http://localhost:8089/api/stats

# Test 4: Recente validaties
curl http://localhost:8089/api/recent

# Test 5: Database connectie
"C:/Program Files/PostgreSQL/18/bin/psql.exe" -U postgres -d email_validator -c "SELECT COUNT(*) FROM email_checks;"
```

### Verwacht resultaat
- Server start op http://localhost:8089
- Enkele validatie retourneert JSON met score, alle checks, en provider info
- Dashboard toont statistieken (kan leeg zijn bij eerste start)

## 8. TODO

- [ ] DKIM check implementeren (vereist selector discovery of brute-force common selectors)
- [ ] Rate limiting toevoegen voor API endpoints
- [ ] Autostart via Windows Startup folder (zoals dataconsultants)
- [ ] API key / authenticatie voor externe toegang
- [ ] Webhook notificaties bij bulk upload voltooiing
- [ ] Meer NL-specifieke disposable domeinen toevoegen
- [ ] Export naar Excel naast CSV
- [ ] Historische score trendgrafiek per e-mailadres
- [ ] Caching van DNS lookups (TTL-based)
- [ ] Batch scheduling (bulk validatie op vast tijdstip)
- [ ] GitHub Pages versie (static only, zonder backend checks)

## 9. Belangrijke Opmerkingen

- **Geen autostart**: Server moet handmatig gestart worden (geen .vbs in Startup folder)
- **SMTP check beperkingen**: Veel mailservers blokkeren poort 25 verbindingen. SMTP resultaat kan `null` zijn (niet bevestigd, niet geweigerd). Score telt dit als 0 punten
- **DKIM altijd null**: Kan niet gecontroleerd worden zonder daadwerkelijk een e-mail te sturen. Veld bestaat wel in de database
- **Catch-all detectie**: Kan false positives geven bij servers die alles accepteren en achteraf bouncen
- **Disposable lijst**: Statisch in `serve.py`, geen externe API. 500+ domeinen
- **FREE_PROVIDERS lijst**: Inclusief NL providers (kpnmail.nl, ziggo.nl, xs4all.nl, hetnet.nl, home.nl, etc.)
- **Provider detectie volgorde**: Eerst statische naam-match, dan MX hostname patronen
- **Bulk verwerking**: Draait in daemon thread, voortgang via polling op `/api/batch/<id>`
- **SCD Type 2**: Bij hervalidatie wordt het oude record afgesloten, niet overschreven. Volledige historie blijft behouden
- **Typo suggesties**: Worden getoond maar niet automatisch gecorrigeerd. Gebruiker moet zelf beslissen
- **Bounce codes**: 550 (niet gevonden), 551 (niet lokaal), 552 (mailbox vol), 553 (naam niet toegestaan), 554 (transactie mislukt)
- **Alles in twee bestanden**: `serve.py` (backend) en `index.html` (frontend). Geen aparte modules
