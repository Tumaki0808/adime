# Aditya Giri — Architectural Portfolio

Personal portfolio for [adityagiri.me](https://adityagiri.me), built with the
Next.js App Router, React, TypeScript, and Tailwind CSS 4. The interface uses a
sharp architectural grid, inline system diagrams, and curated case studies.

## Local development

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Portfolio content

Edit identity details, system case studies, architecture pillars, navigation,
and technical specifications in `lib/data.ts`. Diagrams are rendered as inline
SVGs; no remote image or GitHub API requests are required.

## Validation

```bash
npm run lint
npx tsc --noEmit
npm run build
```
