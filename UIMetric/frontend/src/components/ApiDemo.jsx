import { useEffect, useState } from 'react';

const STRINGS_PATH = '/api/demo/strings';
const EVENTS_PATH = '/api/demo/events';
const MIN_LENGTH = 4;
const MAX_LENGTH = 32;
const sourceLabels = { ui: 'UI', swagger: 'Swagger', api: 'API' };
const timeFormat = new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit', second: '2-digit' });

async function apiRequest(path, options) {
  const response = await fetch(path, options);
  const data = await response.json().catch(() => null);
  if (!response.ok || data === null) {
    const message = Array.isArray(data?.message) ? data.message.join('. ') : data?.message;
    throw new Error(message || `The API returned HTTP ${response.status}.`);
  }
  return data;
}

export default function ApiDemo() {
  const [length, setLength] = useState('10');
  const [value, setValue] = useState('');
  const [generationError, setGenerationError] = useState('');
  const [generating, setGenerating] = useState(false);
  const [historyVersion, setHistoryVersion] = useState(0);
  const [history, setHistory] = useState({ events: [], error: '', version: -1 });
  const loadingEvents = history.version !== historyVersion;

  function refreshEvents() {
    setHistoryVersion(version => version + 1);
  }

  useEffect(() => {
    const request = new AbortController();
    apiRequest(EVENTS_PATH, { signal: request.signal }).then(events => {
      if (!request.signal.aborted) setHistory({ events, error: '', version: historyVersion });
    }, () => {
      if (!request.signal.aborted) {
        setHistory(previous => ({
          ...previous,
          error: 'Could not load recent events. Try refreshing.',
          version: historyVersion,
        }));
      }
    });
    return () => request.abort();
  }, [historyVersion]);

  async function generate(event) {
    event.preventDefault();
    setGenerating(true);
    setGenerationError('');
    setValue('');
    try {
      const { value: generatedValue } = await apiRequest(STRINGS_PATH, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-Demo-Source': 'ui' },
        body: JSON.stringify({ length: Number(length) }),
      });
      setValue(generatedValue);
      refreshEvents();
    } catch (error) {
      setGenerationError(error.message);
    } finally {
      setGenerating(false);
    }
  }

  return (
    <main id="main-content" tabIndex={-1} className="layout content-page api-page">
      <div className="api-heading">
        <div>
          <h1>API demo.</h1>
          <p>Generate a string with NestJS, then try the same request in Swagger and compare the events.</p>
        </div>
        <a className="api-button" href="/swagger" target="_blank" rel="noreferrer">Open Swagger</a>
      </div>

      <div className="api-grid">
        <section className="generator api-generator" aria-labelledby="api-generate-title">
          <h2 id="api-generate-title">Generate on the server</h2>
          <code className="api-route">POST {STRINGS_PATH}</code>
          <form onSubmit={generate}>
            <label htmlFor="api-length">String length ({MIN_LENGTH} to {MAX_LENGTH})</label>
            <input id="api-length" type="number" min={MIN_LENGTH} max={MAX_LENGTH} step="1" required value={length}
              onChange={event => setLength(event.target.value)} />
            <button type="submit" className="generate-button" disabled={generating}>
              {generating ? 'Generating...' : 'Generate string'}
            </button>
          </form>
          <div className="api-response" role="status" aria-label="API response">
            {generationError || (value
              ? <code className="output-value">{value}</code>
              : 'The generated string will appear here.')}
          </div>
        </section>

        <section className="info-panel api-events" aria-labelledby="api-events-title">
          <div className="api-events-heading">
            <div>
              <h2 id="api-events-title">Recent events</h2>
              <code className="api-route">GET {EVENTS_PATH}</code>
            </div>
            <button type="button" className="api-button" disabled={loadingEvents} onClick={refreshEvents}>
              Refresh
            </button>
          </div>
          <p>Refresh after running a request in Swagger. This list resets when the backend restarts.</p>
          <div role="status">
            {loadingEvents ? 'Loading events...' : history.error || (history.events.length === 0 && 'No events recorded yet.')}
          </div>
          {history.events.length > 0 && (
            <ul className="api-event-list" aria-label="Generation events">
              {history.events.map(event => (
                <li key={event.id}>
                  <div className="api-event-detail">
                    <code>{event.name}</code>
                    <span>{event.length} characters</span>
                  </div>
                  <div className="api-event-meta">
                    <strong>{sourceLabels[event.source]}</strong>
                    <time dateTime={event.createdAt}>{timeFormat.format(new Date(event.createdAt))}</time>
                  </div>
                </li>
              ))}
            </ul>
          )}
          <a href="http://localhost:3000" target="_blank" rel="noreferrer">Open Umami</a>
        </section>
      </div>
    </main>
  );
}
