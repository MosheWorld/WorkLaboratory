window.addEventListener('uimetric:page-view', ({ detail: path }) => {
  window.umami?.track(properties => ({ ...properties, url: path }));
});

window.addEventListener('uimetric:generate-string', () => {
  window.umami?.track('generate-random-string12');
});
