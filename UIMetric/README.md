# UIMetric

A React and NestJS demo for comparing API calls from the app and Swagger in Umami.

## Run locally

Start Docker with Linux containers and Compose v2.24.4 or newer on an x86-64 host. From the repo root, run this in Bash (Git Bash on Windows).

```sh
bash analytics/setup.sh
```

The script creates `.env` on the first run and starts the frontend, backend, Umami, and PostgreSQL.

## Try it

1. Open the [API Demo](http://localhost:5173/api-demo) and click **Generate string**.
2. In [Swagger](http://localhost:5173/swagger), open `POST /api/demo/strings` and click **Try it out**, then **Execute**.
3. Refresh **Recent events** on the demo page to see both sources.
4. Open [Umami](http://localhost:3000), go to **moshe-umami → Events**, and find `api-string-generated`. The default sign-in is `admin` / `umami` on a fresh install.

Do Not Track skips analytics. The recent list resets when the backend restarts.

## How tracking works

The browser sends page views and original **Generate string** clicks to Umami through Nginx. NestJS returns the generated string immediately and sends the caller source and string length in the background. Each tracked event uses one HTTP request today. [Batching can reduce requests during bursts](https://docs.umami.is/docs/api/sending-stats#post-apibatch).

## Docker commands

| Task | Command |
| --- | --- |
| Restart or rebuild | `docker compose up -d --build --wait frontend` |
| Check status | `docker compose ps -a` |
| View logs | `docker compose logs --tail 50 frontend backend umami` |
| Stop | `docker compose down` |

[Frontend](frontend) · [Backend](backend) · [Optional PostHog setup](analytics/README.md#optional-posthog-setup)
