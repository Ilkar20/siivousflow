# SiivousFlow – vaihe 2

Full Stack -demo: React + TypeScript + Vite, FastAPI + SQLAlchemy, PostgreSQL 17 ja Alembic.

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

## Testit

```powershell
docker compose exec backend python -m pytest -q
docker compose exec frontend npm run build
```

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

Tämä vaihe sisältää perustason tietokantarajoitteet, mutta ei vielä työvuorojen päällekkäisyystarkistuksia tai poissaolon automaattista käsittelyä. Ne toteutetaan vaiheessa 3–4 palvelulogiikassa ja tarvittaessa PostgreSQL-rajoitteilla.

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
