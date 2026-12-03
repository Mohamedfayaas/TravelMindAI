# TravelMind frontend

The frontend uses React, TypeScript, Vite, Tailwind CSS, Vitest, and React Testing Library. For the complete backend + frontend setup, see the [project README](../README.md).

## Commands

Run from `app\` in Windows PowerShell:

```powershell
npm.cmd install
npm.cmd run dev
npm.cmd run test -- --run
npm.cmd run build
npm.cmd run lint
```

The default API base URL is `http://127.0.0.1:8000/api`. Override it with `VITE_API_URL` in `.env.local`.

The production build includes an app-shell service worker. It caches the frontend shell and same-origin static assets only; API responses are not cached by the service worker. A trip itinerary is stored separately in browser storage after a successful online load and removed when the user logs out.
