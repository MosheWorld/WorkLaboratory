import { useEffect, useRef } from 'react';
import { BrowserRouter, NavLink, Route, Routes, useLocation } from 'react-router-dom';
import ApiDemo from './components/ApiDemo.jsx';
import Compare from './components/Compare.jsx';
import Generator from './components/Generator.jsx';
import './index.css';

function HomePage() {
  return (
    <main id="main-content" tabIndex={-1} className="home layout">
      <div className="intro">
        <h1>Random string <em>generator.</em></h1>
        <p>Generate a random string in one click. Copy it for a test, a placeholder, or whenever you need a quick identifier.</p>
        <dl className="string-specs">
          <div>
            <dt>Length</dt>
            <dd>10 characters</dd>
          </div>
          <div>
            <dt>Character set</dt>
            <dd>a-z, 0-9</dd>
          </div>
        </dl>
      </div>
      <Generator />
    </main>
  );
}

function AboutPage() {
  return (
    <main id="main-content" tabIndex={-1} className="layout content-page">
      <h1>About.</h1>
      <p>UIMetric is a small utility for generating random strings for tests and placeholders. Each string contains 10 lowercase letters or digits.</p>
      <section className="info-panel">
        <h2>Analytics</h2>
        <p>This local app compares Umami and PostHog using page views and clicks on Generate.</p>
      </section>
    </main>
  );
}

function ContactPage() {
  return (
    <main id="main-content" tabIndex={-1} className="layout content-page">
      <h1>Contact.</h1>
      <p>Have feedback about the generator?</p>
      <section className="info-panel">
        <h2>Email</h2>
        <a href="mailto:hello@example.com">hello@example.com</a>
      </section>
    </main>
  );
}

function ReportPageView() {
  const { pathname } = useLocation();
  const previous = useRef();
  useEffect(() => {
    if (previous.current === pathname) return;
    previous.current = pathname;
    window.dispatchEvent(new CustomEvent('uimetric:page-view', { detail: pathname }));
  }, [pathname]);
  return null;
}

export default function App() {
  return (
    <BrowserRouter>
      <ReportPageView />
      <a className="skip-link" href="#main-content">Skip to content</a>
      <header className="site-header">
        <div className="layout header-inner">
          <NavLink to="/" end className="brand">
            <span className="brand-mark" aria-hidden="true"><i /><i /><i /><i /></span>
            UIMetric
          </NavLink>
          <nav aria-label="Main navigation">
            <NavLink to="/" end>Generator</NavLink>
            <NavLink to="/compare">Compare</NavLink>
            <NavLink to="/api-demo">API Demo</NavLink>
            <NavLink to="/about">About</NavLink>
            <NavLink to="/contact">Contact</NavLink>
          </nav>
        </div>
      </header>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/about" element={<AboutPage />} />
        <Route path="/contact" element={<ContactPage />} />
        <Route path="/compare" element={<Compare />} />
        <Route path="/api-demo" element={<ApiDemo />} />
      </Routes>
    </BrowserRouter>
  );
}
