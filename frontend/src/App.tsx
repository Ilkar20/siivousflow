import { useEffect, useState } from 'react';

type Health = { status: string; service?: string; database?: string };

export default function App() {
  const [api, setApi] = useState<Health | null>(null);
  const [db, setDb] = useState<Health | null>(null);
  const [error, setError] = useState('');
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    let cancelled = false;
    async function check() {
      setError('');
      try {
        const [apiResponse, dbResponse] = await Promise.all([
          fetch('/api/health'), fetch('/api/health/db')
        ]);
        if (!apiResponse.ok || !dbResponse.ok) throw new Error('Palvelu ei vastaa oikein');
        const apiData: Health = await apiResponse.json();
        const dbData: Health = await dbResponse.json();
        if (!cancelled) { setApi(apiData); setDb(dbData); }
      } catch (e) {
        if (!cancelled) { setApi(null); setDb(null); setError(e instanceof Error ? e.message : 'Tuntematon virhe'); }
      }
    }
    void check();
    return () => { cancelled = true; };
  }, [refresh]);

  return (
    <main className="layout">
      <header className="header"><div className="logo">✦ SiivousFlow</div><span className="tag">DEMO · VAIHE 1</span></header>
      <section className="hero">
        <p className="eyebrow">TYÖNJOHDON HALLINTAPANEELI</p>
        <h1>Siivoustyön hallinta, selkeästi.</h1>
        <p>Full Stack -projektin tekninen perusta on käynnissä. Seuraavassa vaiheessa lisäämme työntekijät, kohteet ja työvuorot.</p>
      </section>
      <section className="cards">
        <article className="card"><span>Frontend</span><strong>React + TypeScript</strong><p className="ok">● Käynnissä</p></article>
        <article className="card"><span>Backend</span><strong>FastAPI</strong><p className={api ? 'ok' : 'bad'}>● {api ? 'Yhdistetty' : 'Ei yhteyttä'}</p></article>
        <article className="card"><span>Tietokanta</span><strong>PostgreSQL</strong><p className={db ? 'ok' : 'bad'}>● {db ? 'Yhdistetty' : 'Ei yhteyttä'}</p></article>
      </section>
      <section className="panel"><div><h2>Järjestelmän tila</h2><p>{error || (api && db ? 'Kaikki palvelut vastaavat onnistuneesti.' : 'Tarkistetaan palveluita…')}</p></div><button onClick={() => setRefresh(x => x + 1)}>Tarkista uudelleen</button></section>
      <footer>Vain kuvitteellista demodataa · Ei yhteyksiä tuotantojärjestelmiin</footer>
    </main>
  );
}
