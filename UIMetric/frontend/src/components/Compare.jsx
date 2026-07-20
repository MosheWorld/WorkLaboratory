import { Link } from 'react-router-dom';

const providers = [
  {
    name: 'Umami',
    url: 'http://localhost:3000',
    focus: 'Page traffic and simple event reporting',
    reports: 'Open moshe-umami. Check Pages, Events, and Journeys.',
    configured: true,
  },
  {
    name: 'PostHog',
    url: 'http://localhost:3031',
    focus: 'Product analytics and funnels',
    reports: 'Check Activity for the click event. Use Funnels to see which visits reached Generate.',
    configured: Boolean(import.meta.env.VITE_POSTHOG_PROJECT_KEY),
  },
];

export default function Compare() {
  const doNotTrack = navigator.doNotTrack === '1';

  return (
    <main id="main-content" tabIndex={-1} className="layout content-page compare-page">
      <h1>Compare analytics.</h1>
      <p>Use one browser session to test the same actions in both platforms.</p>
      {doNotTrack && <p>Do Not Track is on. This browser session will be excluded from the comparison.</p>}
      <ol className="comparison-steps">
        <li>Open the <Link to="/">generator</Link> and generate one string.</li>
        <li>Visit <Link to="/about">About</Link> and <Link to="/contact">Contact</Link> from the app.</li>
        <li>Check both dashboards for the page views and the generator event.</li>
      </ol>
      <div className="provider-grid">
        {providers.map(provider => (
          <section className="info-panel provider-card" key={provider.name}>
            <h2>{provider.name}</h2>
            <p className="provider-focus">{provider.focus}</p>
            <p>{provider.configured ? provider.reports : 'Add the project key to connect this dashboard to the app.'}</p>
            <a href={provider.url} target="_blank" rel="noreferrer">Open {provider.name} ↗</a>
          </section>
        ))}
      </div>
    </main>
  );
}
