# SiivousFlow

Työntekijöiden, siivouskohteiden, työvuorojen ja poissaolojen hallinta.

## Verkkoversio

Avaa sovellus: https://siivousflow-web.onrender.com

## Paikallinen käyttö

Tarvitset Docker Desktopin. Avaa projektikansio terminaalissa ja suorita:

```powershell
docker compose up --build -d
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.seed
```

Sovellus: http://localhost:5173

API-dokumentaatio: http://localhost:8000/docs

Esimerkkitiedot lisätään vain tyhjään tietokantaan. Sovelluksessa ei ole kirjautumista; käytä vain kuvitteellisia tietoja.
