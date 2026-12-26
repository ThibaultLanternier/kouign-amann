This is a [Next.js](https://nextjs.org) project bootstrapped with [`create-next-app`](https://nextjs.org/docs/app/api-reference/cli/create-next-app).

## Getting Started

The UI talks to the Kouign-Amann Python API (`crawler/server.py`), whose endpoints live under `/api`.

By default the UI calls the API on the **same origin** that served it. This is how the packaged UI works when the Python server serves it (see `make build-ui` in `crawler/Makefile`).

In development the UI runs on its own dev server, so point it at the API with `NEXT_PUBLIC_API_BASE_URL`:

```bash
# terminal 1: start the API (from crawler/)
python server.py

# terminal 2: start the UI dev server (from ui/kouign-amann-ui/)
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000 yarn dev
```

You can also put `NEXT_PUBLIC_API_BASE_URL=http://localhost:8000` in a `.env.development.local` file (ignored by git).

Open [http://localhost:3000](http://localhost:3000) with your browser to see the result.

## Static export

`next.config.ts` uses `output: 'export'`: `yarn build` writes a static site to `out/`, with no Node server needed at runtime. Pages that depend on an id read it from the query string (for example `/heaps/view/?id=<heapId>`), because dynamic route segments can't be exported statically.

## Learn More

To learn more about Next.js, take a look at the following resources:

- [Next.js Documentation](https://nextjs.org/docs) - learn about Next.js features and API.
- [Learn Next.js](https://nextjs.org/learn) - an interactive Next.js tutorial.

You can check out [the Next.js GitHub repository](https://github.com/vercel/next.js) - your feedback and contributions are welcome!

## Deploy on Vercel

The easiest way to deploy your Next.js app is to use the [Vercel Platform](https://vercel.com/new?utm_medium=default-template&filter=next.js&utm_source=create-next-app&utm_campaign=create-next-app-readme) from the creators of Next.js.

Check out our [Next.js deployment documentation](https://nextjs.org/docs/app/building-your-application/deploying) for more details.
