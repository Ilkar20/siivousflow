# SiivousFlow – vaihe 5: käyttöliittymä

## Toteutettu

React + TypeScript -sovellus, jossa viisi näkymää: yhteenveto, työvuorot, työntekijät, siivouskohteet ja poissaolot. Kaikki tietoja muuttavat toiminnot käyttävät vaiheen 4 FastAPI-rajapintoja. Työvuoron sijaisvalinta avaa modal-ikkunan ja hakee kelvolliset työntekijät backendistä. Virheet, kuten 409 Conflict ja 422 Validation Error, näytetään käyttäjälle.

## Windows 11 / PowerShell

1. Asenna Docker Desktop (WSL2) ja käynnistä se.
2. Pura ZIP esimerkiksi `C:\Projects\siivousflow-phase5`.
3. Avaa PowerShell projektikansiossa:

```powershell
cd C:\Projects\siivousflow-phase5
Copy-Item .env.example .env
code .
docker compose up --build -d
docker compose ps
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.seed
```

Avaa http://localhost:5173. FastAPI Swagger: http://localhost:8000/docs.

Jos seed ilmoittaa olemassa olevista tiedoista, sitä ei ajeta uudelleen. **Älä käytä `docker compose down -v`**, jos haluat säilyttää tietokannan.

## Kokeile poissaolo- ja sijaisprosessia

Esimerkkitiedot ovat päivälle **15.1.2027**. Siirry Työvuorot-näkymään: yksi vuoro on valmiiksi avoin. Paina `Sijainen`, valitse vapaa työntekijä ja vahvista. Voit myös siirtyä Poissaolot-näkymään, valita Aino Mallin, kirjata poissaolon aikavälille `15.1.2027 07:00–13:00`, ja sen jälkeen määrätä vapautuneelle vuorolle sijaisen. Jos kokeilet poissaoloa uudelleen samalle aikavälille, palvelin palauttaa 409-virheen.

## Testit

```powershell
docker compose exec backend pytest -q
docker compose exec frontend npm run build
docker compose exec frontend node --test tests/*.test.mjs
```

Frontendin lähdekoodin staattiset sopimustestit ovat `frontend/tests/api-contract.test.mjs`; ne eivät korvaa selaimen E2E-testejä. Backendin testit ovat `backend/tests`.

## Rajapinnat

- `/api/employees`: GET, POST; `/{id}`: GET, PATCH, DELETE
- `/api/sites`: GET, POST; `/{id}`: GET, PATCH, DELETE
- `/api/shifts`: GET, POST; `/{id}`: GET, PATCH, DELETE
- `/api/absences`: GET, POST; `/{id}`: GET, DELETE
- `/api/shifts/{id}/substitutes`: GET
- `/api/shifts/{id}/assign`: POST

Frontend käyttää Viten `/api`-välityspalvelinta, joka ohjaa pyynnöt Docker-verkon backend-palveluun.

## Rajaukset

Tämä on erillinen demoympäristö: ei tunnistautumista, käyttöoikeusrooleja tai integraatioita oikeisiin yritysjärjestelmiin. Älä vie oikeita henkilötietoja demoon. Backendin PostgreSQL-samanaikaisuuslukitusten tuotantokäyttäytymistä ei ole tässä ympäristössä testattu. UI:n tuotantokäännös tulee varmistaa Windowsin Docker-kontissa.
