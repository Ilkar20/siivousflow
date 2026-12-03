# SiivousFlow – vaihe 4: poissaolot ja sijaiset

## Käynnistys (Windows PowerShell)

Avaa PowerShell projektin juuressa ja varmista, että Docker Desktop on käynnissä. Luo `.env` vain, jos sitä ei vielä ole, jotta paikalliset tietokanta-asetukset säilyvät:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose up --build -d
docker compose ps
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.seed
docker compose exec backend python -m pytest -q
```

Vaihe 4 ei muuta skeemaa eikä vaadi uutta migraatiota. Älä poista nykyistä tietokantavolyymia `docker compose down -v` -komennolla.

## Päätyönkulku

Avaa http://localhost:8000/docs tai suorita PowerShellissä. Seed-datassa Aino Mallilla on vuoro 15.1.2027 klo 8–12. Hae ID:t API:sta sen sijaan, että olettaisit niiden olevan aina samat:

```powershell
$employees = Invoke-RestMethod http://localhost:8000/api/employees
$shifts = Invoke-RestMethod http://localhost:8000/api/shifts
$aino = $employees | Where-Object name -eq 'Aino Malli' | Select-Object -First 1
$target = $shifts | Where-Object { $_.employee_id -eq $aino.id } | Select-Object -First 1
$absence = @{
    employee_id = $aino.id
    start_time = '2027-01-15T07:00:00+02:00'
    end_time = '2027-01-15T13:00:00+02:00'
    reason = 'sick'
} | ConvertTo-Json
$created = Invoke-RestMethod -Method Post -Uri http://localhost:8000/api/absences -ContentType 'application/json' -Body $absence
$created
$choices = Invoke-RestMethod "http://localhost:8000/api/shifts/$($target.id)/substitutes"
$choices | Format-Table
$assignment = @{ employee_id = $choices[0].id } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/shifts/$($target.id)/assign" -ContentType 'application/json' -Body $assignment
Invoke-RestMethod "http://localhost:8000/api/shifts/$($target.id)"
```

## API:n toiminta

- `GET /api/absences` ja `GET /api/absences/{id}` listaavat ja hakevat poissaoloja.
- `POST /api/absences` kirjaa poissaolon. Aikojen on oltava aikavyöhykkeen sisältäviä ISO 8601 -arvoja; syyt ovat `sick`, `personal` tai `other`.
- Poissaolo vapauttaa samaan aikaan osuvat vain `planned`-vuorot atomisesti ja palauttaa ID:t `released_shift_ids`-kentässä.
- Päällekkäinen poissaolo tai käynnissä oleva/valmistunut vuoro hylätään HTTP 409 -vastauksella ilman muutoksia.
- `GET /api/shifts/{id}/substitutes` listaa aktiiviset, sillä hetkellä vapaat ja poissaolottomat työntekijät.
- `POST /api/shifts/{id}/assign` tarkistaa kelpoisuuden uudelleen ennen määritystä. Jo määrätty vuoro palauttaa HTTP 409.
- `DELETE /api/absences/{id}` poistaa poissaolon, mutta ei palauta vuoroa automaattisesti vanhalle työntekijälle.

PostgreSQL advisory lockit suojaavat samanaikaisilta päällekkäisiltä API-muutoksilta. Suorat tietokantakirjoitukset eivät käytä näitä lukituksia.

## Rajaukset

Tämä on paikallinen kehitysdemo ilman tunnistautumista tai käyttöoikeuksia. Älä syötä oikeita henkilötietoja. Käyttöliittymässä ei vielä ole poissaolon tai sijaisen hallintalomakkeita; ne kuuluvat myöhempään käyttöliittymävaiheeseen.
