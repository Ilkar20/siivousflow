# SiivousFlow – vaihe 1

Full Stack -demo siivousyrityksen työnjohdon ja vuorosuunnittelun harjoitteluun.

## Käynnistys (Windows PowerShell)

Asenna Docker Desktop ja käynnistä se. Avaa PowerShell projektin juuressa:

```powershell
Copy-Item .env.example .env
docker compose up --build -d
docker compose ps
```

Avaa http://localhost:5173 (frontend), http://localhost:8000/docs (FastAPI) ja http://localhost:8000/api/health/db (DB-testi).

## Testit

```powershell
docker compose exec backend pytest -q
docker compose exec frontend npm run build
```

## Lopetus

```powershell
docker compose down
```

Huomaa: `docker compose down -v` poistaa myös tietokannan tallennetun datan.

## Tietoturva

Vain paikallinen demo. Esimerkkitunnukset eivät sovellu tuotantoon. Älä tallenna oikeita henkilötietoja tai asiakastietoja. Backend ja frontend ovat sidottuja Windowsin localhost-osoitteeseen.
