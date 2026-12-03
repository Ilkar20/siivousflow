# SiivousFlow – vaihe 6

Full Stack -demo: React + TypeScript + Vite, FastAPI + SQLAlchemy, PostgreSQL 17 ja Alembic. Käyttöliittymä yhdistää työntekijöiden, kohteiden, työvuorojen, poissaolojen ja sijaisten hallinnan API-rajapintoihin. Vaihe 6 lisää testauksen, Playwright-työnkulkutestit ja esittelyohjeet.

## Käynnistys (Windows 11 / PowerShell)

Asenna Docker Desktop (Linux-kontit ja WSL2), Git ja VS Code. Avaa PowerShell projektin juuressa. Paikallinen Docker Compose käyttää kehityskäyttöön tarkoitettuja oletusarvoja; `.env`-tiedostoa ei tarvita:

```powershell
docker compose up --build -d
docker compose ps
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.seed
Invoke-RestMethod http://localhost:8000/api/health/db
Invoke-RestMethod http://localhost:8000/api/demo/summary
```

Avaa http://localhost:5173 ja http://localhost:8000/docs.

## Julkaisu Renderiin

Projektissa on `render.yaml`-Blueprint FastAPI-rajapinnalle, React-käyttöliittymälle ja PostgreSQL-tietokannalle.

1. Tallenna ja pushaa muutokset GitHub-repositorioon.
2. Renderissä valitse **New + → Blueprint** ja yhdistä repositorio.
3. Tarkista `render.yaml`-palvelut ja hyväksy käyttöönotto.
4. Kun käyttöönotto valmistuu, avaa `https://siivousflow-web.onrender.com`. API:n terveystarkistus on osoitteessa `https://siivousflow-api.onrender.com/api/health/db`.

Blueprint ajaa migraatiot API-palvelun käynnistyessä. Esimerkkitietoja ei lisätä automaattisesti; ne voi lisätä API-palvelun Shellistä komennolla `python -m app.seed`.

Blueprint käyttää Renderin ilmaistasoa. Ilmaiset web-palvelut voivat käynnistyä viiveellä oltuaan käyttämättöminä. Renderin ilmainen PostgreSQL-tietokanta vanhenee 30 päivän kuluttua, joten se sopii kokeiluun mutta ei pysyvään käyttöön. Valitse maksullinen tietokantapaketti, jos tarvitset pitkäaikaista tallennusta. Tuotantoympäristön muuttujat ja salaisuudet asetetaan Render-palvelun asetuksissa; paikallista `.env`-tiedostoa ei julkaista.

Jos vaihdat käyttöliittymän oletusosoitteen tai lisäät oman verkkotunnuksen, päivitä API-palvelun `CORS_ORIGINS`-ympäristömuuttuja vastaamaan käyttöliittymän `https://`-alkuista osoitetta. Sovelluksessa ei ole kirjautumista eikä käyttöoikeushallintaa; älä käytä oikeita henkilötietoja.

## Migraatiot

```powershell
docker compose exec backend alembic current
docker compose exec backend alembic history
docker compose exec backend alembic check
```

`alembic upgrade head` on toistettava turvallisesti. `python -m app.seed` ei lisää esimerkkitietoja uudelleen, jos employees- tai sites-taulussa on jo tietoja. Siementiedot lisätään yhdellä transaktiolla. Seed on tarkoitettu vain tyhjään demotietokantaan.

Vaihe 3 ei muuta tietokantaskeemaa. Vaiheen 2 migraatio riittää. Vaihe 4 ei myöskään muuta skeemaa; nykyiset `employees`, `sites`, `shifts` ja `absences`-taulut riittävät.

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

Backendin yksikkö- ja API-testit sekä frontendin tuotantokäännös ja API-sopimustestit:

```powershell
docker compose exec backend python -m pytest -q
docker compose exec frontend npm run build
docker compose exec frontend node --test tests/*.test.mjs
```

Playwright ja PostgreSQL-integraatiotestit käyttävät erillistä `test`-profiilia. Testikanta on tilapäinen eikä käytä demokannan `.env`-asetuksia:

```powershell
docker compose --profile test up --build -d db_test backend_test frontend_e2e
docker compose --profile test exec backend_test alembic upgrade head
docker compose --profile test exec backend_test python -m app.seed
```

PostgreSQL-integraatio- ja samanaikaisuustestit:

```powershell
docker compose --profile test exec -e TEST_DATABASE_URL="postgresql+psycopg://siivousflow_test:local_test_only@db_test:5432/siivousflow_test" backend_test python -m pytest -q tests/test_postgres_integration.py tests/test_postgres_workflow.py
```

Playwright ajetaan Windowsin PowerShellissä. Node.js tarvitaan selain- ja E2E-testeihin:

```powershell
cd frontend
npm install
npx playwright install chromium
npm run test:e2e
cd ..
```

Testikäyttöliittymä on http://localhost:5174 ja se käyttää `db_test`-kantaa. Playwrightin onnistunut työnkulku lisää testikantaan poissaolon ja sijaismääräyksen, eikä muuta varsinaista demokantaa. Uutta puhdasta ajoa varten poista vain testiprofiilin säiliöt:

```powershell
docker compose --profile test rm -sf frontend_e2e backend_test db_test
```

Älä aja Playwright-työnkulkua varsinaista demokantaa vasten äläkä poista `postgres_data`-volyymia testien nollaamiseksi. Frontendin staattiset API-sopimustestit tarkistavat näkymien ja kutsujen olemassaolon; Playwright testaa selainpohjaisen työnkulun.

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

## Tietoturva ja rajaukset

Vain paikallinen demo. Esimerkkitunnukset eivät sovellu tuotantoon. Älä tallenna oikeita henkilötietoja tai asiakastietoja. Backend ja frontend ovat sidottuja Windowsin localhost-osoitteeseen. Sovelluksessa ei ole kirjautumista tai käyttöoikeushallintaa.
