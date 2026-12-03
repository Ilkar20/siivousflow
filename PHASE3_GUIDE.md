# SiivousFlow – vaihe 3: käyttöohje (Windows 11)

## Käynnistys

Avaa PowerShell projektikansiossa ja varmista, että Docker Desktop on käynnissä. Luo `.env` vain, jos tiedostoa ei vielä ole:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose up --build -d
docker compose ps
```

Jos jatkat vaiheen 2 tietokantavolyymilla, käytä samaa projektikansiota. Uuden kansion Compose-projekti saa oletusarvoisesti uuden tietokantavolyymin.

## Migraatiot ja demodata

```powershell
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.seed
```

Vaihe 3 ei muuta tietokantaskeemaa: vaiheen 2 migraatio `0001_initial_schema` riittää. Seed ei ylikirjoita olemassa olevaa demodataa.

## Testaus

```powershell
docker compose exec backend pytest -q
docker compose exec frontend npm run build
```

Avaa http://localhost:8000/docs ja kokeile `POST /api/employees`, `POST /api/sites` sekä `POST /api/shifts`.

## Esimerkki PowerShellissä

```powershell
$employee = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/employees -ContentType 'application/json' -Body '{"name":"Demo Työntekijä"}'
$site = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/sites -ContentType 'application/json' -Body '{"name":"Demo Kohde","address":"Esimerkkikatu 1"}'
$payload = @{ employee_id=$employee.id; site_id=$site.id; start_time='2027-01-16T08:00:00+02:00'; end_time='2027-01-16T12:00:00+02:00'; status='planned' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/shifts -ContentType 'application/json' -Body $payload
# Saman vuoron luontiyritys uudelleen palauttaa HTTP 409 Conflict.
Invoke-RestMethod http://localhost:8000/api/shifts
```

## Virhekoodit

- `201`: luonti onnistui
- `200`: haku tai muokkaus onnistui
- `204`: poisto onnistui
- `404`: työntekijää, kohdetta tai vuoroa ei löydy
- `409`: päällekkäinen vuoro, poissaolo, passiivinen resurssi tai viitattu tietue
- `422`: Pydantic-validointi epäonnistui

## Rajaukset

Tämä on paikallinen kehitysdemo, ei tuotantokäyttöön tarkoitettu sovellus. Käyttäjätunnistus, käyttöoikeudet ja tuotantotason kovennus puuttuvat. Vaihe 3 toteuttaa backend-CRUDin; Reactin hallintalomakkeet rakennetaan myöhemmässä vaiheessa. Työvuorot vaativat aikavyöhykkeen sisältävät ISO 8601 -aikaleimat. PostgreSQL advisory lock estää saman työntekijän päällekkäisten vuorojen lisäysten kilpailutilanteet näiden API-reittien kautta.
