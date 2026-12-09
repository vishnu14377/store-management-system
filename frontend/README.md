# SpiritStock frontend

React 19 single-page app for the SpiritStock store management system. It talks to the FastAPI backend in [`../backend`](../backend). Project overview, architecture, API reference and known limitations are in the [root README](../README.md).

## Layout

| Path | Contents |
| --- | --- |
| `src/App.js` | The whole application: auth context, login/registration, dashboard and the POS, Inventory, Customers, Analytics, Alerts and Reports tabs. An axios interceptor sends the stored login token as `Authorization: Bearer <token>` on every API call and returns to the login screen when the backend answers 401 |
| `src/components/ui/` | shadcn/ui components (Radix UI primitives styled with Tailwind CSS) |
| `src/hooks/`, `src/lib/` | Toast hook and the `cn` class-name helper |
| `craco.config.js` | CRACO overrides for Create React App 5: the `@` alias for `src/` and the optional `DISABLE_HOT_RELOAD` switch |
| `public/index.html` | HTML shell |

## Running locally

Requires Node.js (CI uses Node 24) and Yarn 1.22, and a backend running on the URL set in `.env`.

```bash
cp .env.example .env            # sets REACT_APP_BACKEND_URL=http://localhost:8001
yarn install --frozen-lockfile
yarn start                      # development server on http://localhost:3000
yarn build                      # production bundle in build/
```

`REACT_APP_BACKEND_URL` is inlined at build time, so restart `yarn start` or rebuild after changing it. See the Configuration section of the [root README](../README.md#configuration) for all settings.
