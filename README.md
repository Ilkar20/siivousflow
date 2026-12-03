# SiivousFlow

Työntekijöiden, siivouskohteiden, työvuorojen ja poissaolojen hallinta. Teknologiat: React, TypeScript, FastAPI, PostgreSQL ja Docker Compose.

## Paikallinen käynnistys

Tarvitset Docker Desktopin. Projektin juuressa:

```powershell
docker compose up --build -d
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.seed
```

Käyttöliittymä: http://localhost:5173

API-dokumentaatio: http://localhost:8000/docs

Paikallinen `.env` ei ole tarpeen. Compose käyttää kehityskäyttöön tarkoitettuja oletuksia.

## Julkaisu Renderiin

Projektin `render.yaml` määrittää frontendin, API:n ja PostgreSQL-tietokannan.

1. Push-muutokset GitHubiin.
2. Renderissä valitse **New + → Blueprint** ja yhdistä repositorio.
3. Hyväksy palveluiden luonti.

Migraatiot ajetaan API:n käynnistyksessä. Demotiedot voi lisätä API-palvelun Shellissä komennolla `python -m app.seed`. Ilmainen Render-tietokanta vanhenee 30 päivässä. Sovelluksessa ei ole kirjautumista; älä käytä oikeita henkilötietoja.

## Testit

```powershell
docker compose exec backend python -m pytest -q
docker compose exec frontend npm run build
docker compose exec frontend node --test tests/*.test.mjs
```
