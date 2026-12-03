import { useEffect, useState } from 'react';
type Health = { status: string; service?: string; database?: string };
type Summary = { employees: number; sites: number; shifts: number; absences: number; unassigned_shifts: number };

export default function App() {
  const [api, setApi] = useState<Health | null>(null);
  const [db, setDb] = useState<Health | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [error, setError] = useState('');
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    let cancelled = false;
    async function check() {
      setError('');
      try {
        const responses = await Promise.all([
          fetch('/api/health'), fetch('/api/health/db'), fetch('/api/demo/summary')
        ]);
        if (responses.some(response => !response.ok)) {
          throw new Error('API tai tietokanta ei vastaa. Suorita migraatiot ja seed.');
        }
        const [apiData, dbData, summaryData] = await Promise.all(responses.map(response => response.json()));
        if (!cancelled) {
          setApi(apiData);
          setDb(dbData);
          setSummary(summaryData);
        }
      } catch (e) {
        if (!cancelled) {
          setApi(null);
          setDb(null);
          setSummary(null);
          setError(e instanceof Error ? e.message : 'Tuntematon virhe');
        }
      }
    }
    void check();
    return () => { cancelled = true; };
  }, [refresh]);

  return (
    <main className="layout">
      <header className="header"><div className="logo">✦ SiivousFlow</div><span className="tag">DEMO · VAIHE 2</span></header>
      <section className="hero">
        <p className="eyebrow">TYÖNJOHDON HALLINTAPANEELI</p>
        <h1>Siivoustyön hallinta, selkeästi.</h1>
        <p>Vaihe 2: PostgreSQL-tietokantamallit, migraatiot ja kuvitteelliset esimerkkitiedot.</p>
      </section>
      <section className="cards">
        <article className="card"><span>Frontend</span><strong>React + TypeScript</strong><p className="ok">● Käynnissä</p></article>
        <article className="card"><span>Backend</span><strong>FastAPI</strong><p className={api ? 'ok' : 'bad'}>● {api ? 'Yhdistetty' : 'Ei yhteyttä'}</p></article>
        <article className="card"><span>Tietokanta</span><strong>PostgreSQL</strong><p className={db ? 'ok' : 'bad'}>● {db ? 'Yhdistetty' : 'Ei yhteyttä'}</p></article>
      </section>
      <section className="panel"><div><h2>Demotietokannan sisältö</h2>
        {summary
          ? <p>Työntekijöitä: <b>{summary.employees}</b> · Kohteita: <b>{summary.sites}</b> · Vuoroja: <b>{summary.shifts}</b> · Poissaoloja: <b>{summary.absences}</b> · Avoimia vuoroja: <b>{summary.unassigned_shifts}</b></p>
          : <p>{error || 'Haetaan tietoja…'}</p>}
      </div><button onClick={() => setRefresh(x => x + 1)}>Päivitä tiedot</button></section>
      <footer>Vain kuvitteellista demodataa · Ei yhteyksiä tuotantojärjestelmiin</footer>
    </main>
  );
}
