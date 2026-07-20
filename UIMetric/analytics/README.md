# Analytics comparison

Open [Compare](http://localhost:5173/compare), generate a string, then visit **About** and **Contact**. Both providers receive page views and the `generate-random-string12` event. Use a fresh browser profile to make the test visit easier to find.

| Provider | Where to check |
| --- | --- |
| [Umami](http://localhost:3000) | Open `moshe-umami`, then check Pages, Events, or Journeys. |
| [PostHog](http://localhost:3031) | Check Activity for individual events and Funnels for progress through steps. |

Both trackers honor Do Not Track and run on loopback. Session recording is disabled in the app. For the main demo, see the [project README](../README.md).

## Optional PostHog setup

With the main demo running, open Bash from the repo root. The setup also needs Git and curl.

```sh
bash analytics/providers.sh posthog
```

1. Wait for the [PostHog health endpoint](http://localhost:3031/_health) to respond.
2. Open [PostHog](http://localhost:3031), create an account and project, and copy the public **Project API key** from **Project settings > Project variables**.
3. Add `POSTHOG_PROJECT_KEY=your_posthog_project_api_key` to the root `.env`, then run `docker compose up -d --build --wait frontend`.
4. Open [Compare](http://localhost:5173/compare) and follow its steps.

Run `bash analytics/providers.sh posthog stop` to stop PostHog. Use `ps` or `logs` in place of `stop` to check its status.
