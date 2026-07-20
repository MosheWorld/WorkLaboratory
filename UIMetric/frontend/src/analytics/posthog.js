import posthog from 'posthog-js/full/no-external';

const projectKey = import.meta.env.VITE_POSTHOG_PROJECT_KEY;

if (projectKey && ['localhost', '127.0.0.1'].includes(location.hostname) && navigator.doNotTrack !== '1') {
  posthog.init(projectKey, {
    api_host: 'http://localhost:3031',
    autocapture: false,
    capture_pageview: false,
    capture_pageleave: false,
    capture_exceptions: false,
    disable_session_recording: true,
    disable_surveys: true,
    disable_external_dependency_loading: true,
    person_profiles: 'identified_only',
    respect_dnt: true,
    property_denylist: ['$referrer', '$referring_domain', '$initial_referrer', '$initial_referring_domain'],
  });

  window.addEventListener('uimetric:page-view', ({ detail: path }) => {
    posthog.capture('$pageview', { $current_url: location.origin + path, $pathname: path });
  });
  window.addEventListener('uimetric:generate-string', () => {
    posthog.capture('generate-random-string12', { $current_url: location.origin + location.pathname });
  });
}
