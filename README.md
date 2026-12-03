# SiivousFlow – vaihe 5

Full Stack -demo: React + TypeScript + Vite, FastAPI + SQLAlchemy, PostgreSQL 17 ja Alembic. Käyttöliittymä yhdistää työntekijöiden, kohteiden, työvuorojen, poissaolojen ja sijaisten hallinnan vaiheen 4 API-rajapintoihin.

## Käynnistys (Windows 11 / PowerShell)

Asenna Docker Desktop (Linux-kontit ja WSL2), Git ja VS Code. Avaa PowerShell projektin juuressa. Luo `.env` vain, jos sitä ei vielä ole, jotta olemassa olevat paikalliset asetukset säilyvät:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose up --build -d
docker compose ps
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.seed
Invoke-RestMethod http://localhost:8000/api/health/db
Invoke-RestMethod http://localhost:8000/api/demo/summary
```

Avaa http://localhost:5173 ja http://localhost:8000/docs.

## Migraatiot

```powershell
docker compose exec backend alembic current
docker compose exec backend alembic history
docker compose exec backend alembic check
```

`alembic upgrade head` on toistettava turvallisesti. `python -m app.seed` ei lisää esimerkkitietoja uudelleen, jos employees- tai sites-taulussa on jo tietoja. Siementiedot lisätään yhdellä transaktiolla. Seed on tarkoitettu vain tyhjään demotietokantaan.

Vaihe 3 ei muuta tietokantaskeemaa. Vaiheen 2 migraatio riittää.

Vaihe 4 ei myöskään muuta skeemaa. Nykyiset `employees`, `sites`, `shifts` ja `absences`-taulut riittävät.

## API

- `GET`, `POST /api/employees`; `GET`, `PATCH`, `DELETE /api/employees/{id}`
- `GET`, `POST /api/sites`; `GET`, `PATCH`, `DELETE /api/sites/{id}`
- `GET`, `POST /api/shifts`; `GET`, `PATCH`, `DELETE /api/shifts/{id}`
- `GET`, `POST /api/absences`; `GET`, `DELETE /api/absences/{id}`
- `GET /api/shifts/{id}/substitutes`
- `POST /api/shifts/{id}/assign`

Poissaolon kirjaus vapauttaa samaan aikaan osuvat suunnitellut vuorot ja palauttaa vapautettujen vuorojen ID:t. Jos poissaolo osuisi käynnissä olevaan tai valmistuneeseen vuoroon, pyyntö epäonnistuu ilman muutoksia. Päällekkäiset poissaolot estetään. Sijaislista näyttää vain aktiiviset työntekijät, joilla ei ole päällekkäistä vuoroa tai poissaoloa; määritys tarkistaa kelpoisuuden uudelleen tallennuksen yhteydessä. Poissaolon poistaminen ei palauta aiemmin vapautettua vuoroa automaattisesti.

Työvuoron ja poissaolon ajat annetaan aikavyöhykkeen sisältävinä ISO 8601 -aikaleimoina. API estää työntekijän päällekkäiset vuorot ja poissaoloihin osuvat vuorot sekä hylkää passiivisen työntekijän tai kohteen käytön. Viitattua työntekijää tai kohdetta ei voi poistaa; sen voi merkitä passiiviseksi.

HTTP-vastaukset: `201` luonti, `200` haku tai muokkaus, `204` poisto, `404` puuttuva tietue, `409` ristiriita ja `422` virheellinen syöte. API-dokumentaatio: http://localhost:8000/docs.

## Testit

```powershell
docker compose exec backend python -m pytest -q
docker compose exec frontend npm run build
docker compose exec frontend node --test tests/*.test.mjs
```

Frontendin staattiset API-sopimustestit tarkistavat, että käyttöliittymän näkymät ja kutsut vastaavat rajapintoja. Ne eivät korvaa selaimessa suoritettavia E2E-testejä.

PostgreSQL-integraatiotesti on valinnainen ja käyttää erillistä testitietokantaa:

```powershell
# Luo tyhjä testitietokanta (vain ensimmäisellä kerralla)
docker compose exec db psql -U siivousflow -d postgres -c 'CREATE DATABASE siivousflow_test;'
# Korvaa VAIHDA_SALASANAAN paikallisessa .env-tiedostossa olevalla POSTGRES_PASSWORD-arvolla.
docker compose exec -e DATABASE_URL=postgresql+psycopg://siivousflow:VAIHDA_SALASANAAN@db:5432/siivousflow_test backend alembic upgrade head
docker compose exec -e TEST_DATABASE_URL=postgresql+psycopg://siivousflow:VAIHDA_SALASANAAN@db:5432/siivousflow_test backend python -m pytest -q tests/test_postgres_integration.py
```

Jos tietokannan käyttäjä tai salasana on vaihdettu, käytä vastaavia arvoja testikannan komentojen URL:ssa.

## Tietomallit

- `employees`: työntekijät
- `sites`: siivouskohteet
- `shifts`: työvuorot; työntekijä voi olla NULL (avoin vuoro)
- `absences`: poissaolot

Vuorojen päällekkäisyys- ja poissaolotarkistukset ovat API:n palvelulogiikassa. PostgreSQL:n advisory lockit suojaavat samanaikaisilta poissaolo- ja sijaismääritysmuutoksilta näiden API-reittien kautta. Suorat tietokantakirjoitukset eivät saa näitä tarkistuksia.

Demodatan työpäivä on 15.1.2027, aikavyöhyke +02:00. Kaikki nimet ja osoitteet ovat kuvitteellisia.

## Vianetsintä ja lopetus

```powershell
docker compose logs --tail=100 backend
docker compose logs --tail=100 db
docker compose down
```

Älä suorita `docker compose down -v`, ellet tarkoituksella halua poistaa paikallista tietokantaa.

## Tietoturva

Vain paikallinen demo. Esimerkkitunnukset eivät sovellu tuotantoon. Älä tallenna oikeita henkilötietoja tai asiakastietoja. Backend ja frontend ovat sidottuja Windowsin localhost-osoitteeseen.

Katso vaiheiden ohjeet: [vaihe 3](PHASE3_GUIDE.md) ja [vaihe 4](PHASE4_GUIDE.md).

Vaiheen 5 käyttöliittymän esittely ja testaus: [PHASE5_GUIDE.md](PHASE5_GUIDE.md).
