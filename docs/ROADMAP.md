# OneVault: Learning Roadmap (corrected from Spec v1.0)

A personal finance ledger with dashboards and an AI layer, built solo to learn the full stack:
database, backend, frontend, background jobs, AI and deployment.

> **Full build handbook** (architecture, schema, flows, per-phase study material and task checklists):
> https://claude.ai/artifact/Kv6my856Hp5KSohCCqgXa4. This file keeps the spec review and stack decisions.
>
> The original spec is a strong *product* vision. As a *learning plan for one person* it has
> scope problems, some ledger-design bugs and a few stack contradictions. This file records the
> fixes. Where this file and the spec disagree, follow this file.

---

## 1. Spec review: keep, fix, drop

### Keep (the spec gets these right)
- **Money math is deterministic and the LLM only writes the words.** This is the most important idea in the spec.
- `NUMERIC(15,2)` in Postgres and `decimal.Decimal` in Python. No floats for money.
- One backend as a modular monolith, built from the inside out: migration, then logic and tests, then API, then UI.
- Additive-only API changes, expand-and-contract migrations, and the "2-minute capture" rule for new ideas.
- Building the categorizer in two tiers, rules first and the LLM only as a fallback.

### Fix: ledger design bugs
| # | Problem in spec | Fix |
|---|---|---|
| L1 | `accounts.balance` is updated in place *and* transactions exist, so there are two sources of truth. They drift on edit, delete or a bug, and the spec never covers editing or deleting. | **Derive balances** as `opening_balance + SUM(signed amounts)`. Each account stores only its signed `opening_balance`, which never counts as income. Add a cached balance only when profiling proves you need one. |
| L2 | `loans.outstanding_balance` duplicates the LOAN account's balance. | The loan account's balance (negative, because you owe it) *is* the outstanding amount. The `loans` table stores only the terms (rate, tenure, EMI day). |
| L3 | No sign convention for liabilities, so "Net worth = assets − liabilities" is ambiguous for credit cards. | Store balances signed from the user's view: liabilities are negative and net worth = `SUM(all balances)`. |
| L4 | An EMI is one payment but two accounting events. | Record it as two linked rows sharing a `group_id`: a TRANSFER for the principal (bank to loan) and an OUT expense for the interest. |
| L5 | `txn_date TIMESTAMPTZ`: bank rows have dates, not times, so the IST/UTC shift moves transactions across month boundaries. | `txn_date DATE`. Keep `created_at TIMESTAMPTZ` for audit. |
| L6 | `dedup_hash UNIQUE` is global, and the spec gives two different hash formulas. Two genuine identical ₹20 chai payments on the same day get silently dropped. | Make it unique per `(account_id, dedup_hash)`, add an occurrence index to the hash, and **show suspected duplicates for review** instead of skipping them silently. |
| L7 | `recurring_rules.direction` allows TRANSFER but there is no `to_account_id`. | Add `to_account_id`. |
| L8 | Global `merchant_rules` (`user_id NULL`) point at `categories.id`, but categories belong to individual users. | Categories belong to each user and are seeded on signup. Global rules point at a category *slug* (e.g. `food-dining`), not an id. |
| L9 | Investments store `current_value` with no dated cash flows, so XIRR cannot be computed. | XIRR comes from dated transactions into the INVESTMENT account plus the current value. Prices come from a daily job (AMFI NAV for mutual funds). |
| L10 | Multi-currency columns exist but there is no FX handling, so net worth would add INR and USD together. | MVP is **INR only**. Validate and reject anything else. |
| L11 | No `updated_at`, no soft delete, no audit trail, no foreign-key indexes. | Add `updated_at` and `deleted_at` to the ledger tables, and index every foreign key. |
| L12 | Refunds aren't modelled. | An IN row with an *expense* category reduces that category's spend. |

### Fix: AI and analytics bugs
- The spec's anomaly code compares a **partial current month** to **full past months**, so it under-fires early in the month. It also preaches Decimal and then uses `float`. Compare month-to-date with the *same day-of-month* in past months, and use ≥ 3 months of history before alerting.
- "Do not alter numbers" in a prompt is not a guarantee. **Numbers go in a deterministic template, and the LLM writes only the sentence around them.** Validate the output too.
- Pinning to "Gemini 2.5 Flash" will go stale. Put a thin `llm.py` wrapper in front of the provider (structured output plus tool calling) so you can swap models.
- Privacy: send the LLM merchant strings and aggregates only, never account numbers or full statements.
- Add **evals**: a fixed set of about 100 labelled merchant strings to measure categorizer accuracy before and after every prompt change.
- Drop pgvector and embeddings for the MVP. Rules plus an LLM fallback are enough.

### Fix: stack contradictions
| Spec says | Problem | Decision |
|---|---|---|
| "Celery / BullMQ" | BullMQ is Node and the backend is Python | **Celery + Redis + Celery Beat**, run in Docker because Celery doesn't support Windows natively. Introduced in Phase 5, not before. |
| Supabase RLS *and* FastAPI as the API | FastAPI connects with a privileged DB role, so RLS is bypassed and the "security" it claims is illusory | **FastAPI enforces authorization**: every query is scoped by `user_id`, with tests that prove user A can't read user B's data. Use Supabase/Neon as *plain hosted Postgres* only. |
| Raw SQL in `supabase/migrations` | No migration tool for a FastAPI app | **SQLAlchemy 2.0 + Alembic**, with raw SQL for dashboard aggregations. |
| Hand-written Zod schemas plus Pydantic | The same types defined twice will drift | **Pydantic is the source of truth.** Generate the TS client and types from FastAPI's OpenAPI. |
| Next.js + Expo + Turborepo from day 1 | Triples the UI work and adds tooling you don't need yet | **Web first.** Add Expo and a pnpm workspace in Phase 7. |
| Flutter vs React left open | Indecision | **React/TypeScript**. It's the better fit for the desktop dashboard and more widely used in jobs. |
| Next.js for the web app | You're new to JS. Next.js adds server components, server/client boundaries and SSR on top of React, and a logged-in dashboard needs none of them | **Vite + React + TypeScript (single-page app) + React Router.** Everything you learn carries over to Expo and to Next.js later. |
| "AES-256 field encryption" | Complexity with nothing to protect | **Don't store full account numbers at all**, only the last 4 digits. |
| No hosting for FastAPI, worker or Redis | Deployment missing | See Phase 1 and Phase 8. |
| Python 3.12 | Fine, but your machine has 3.15 (too new for some wheels) | `uv` pins **Python 3.13** per project. |

### Drop or defer
- **Account Aggregator (Setu/Finvu) and Plaid.** AA data access requires being an RBI-regulated FIU, so it isn't feasible for a personal project. CSV/XLSX import replaces it.
- **App Store / Play Store publishing.** Optional at the end. iOS store needs a paid Apple account. Expo Go and an Android APK are enough to learn.
- Figma week, feature flags with 10% rollouts, sprint ceremonies and an hour-by-hour schedule. These are team or process overhead. Use one GitHub Project board and one ticket at a time.
- **16-week timeline.** Unrealistic while also learning. Phases below are milestone-based.

### Fix: roadmap order
The spec puts deployment, QA and security at the **end**. Deploy a "walking skeleton" in **week 2**
and ship every phase to production. Testing against a real Postgres starts on day 1, not unit tests alone.

---

## 2. Final stack

| Layer | Choice |
|---|---|
| DB | PostgreSQL 17 (Docker locally, Neon or Supabase in prod) |
| Backend | Python 3.13 (uv) · FastAPI · Pydantic v2 · SQLAlchemy 2.0 · Alembic · psycopg 3 |
| Quality | pytest (against real Postgres) · ruff · pyright · pre-commit · GitHub Actions |
| Jobs | Celery + Celery Beat + Redis (Phase 5+) |
| Web | Vite · React · TypeScript · React Router · Tailwind · shadcn/ui + shadcn charts (Recharts) · TanStack Query · React Hook Form + Zod · OpenAPI-generated client |
| Mobile | Expo (React Native) · Victory Native or Gifted Charts (Phase 7) |
| AI | Provider-agnostic wrapper · structured outputs · tool calling · evals |
| Deploy | Docker · Vercel (web) · container PaaS such as Render, Railway or Fly (API + worker) · managed Postgres + Redis · Sentry |

---

## 3. Phases

Each phase ends with a **checkpoint**: deployed, tested, and you can explain it out loud.
Estimates assume about 10–15 hrs/week.

| Phase | Theme | You learn | Done when |
|---|---|---|---|
| **0** (wk 1) | Tooling + money math | uv, pytest, Decimal, TDD, Docker basics | EMI, amortization and XIRR pass tests that match Excel |
| **1** (wk 2) | Walking skeleton | FastAPI, a minimal Vite + React page, Docker Compose, CI, first deploy | Live URL shows "API ok · DB ok". CI is green |
| **2** (wk 3–6) | Auth + core ledger | Schema design, Alembic, JWT auth, CRUD, transactions, derived balances | You can sign up, add accounts and add, edit or delete income, expenses and transfers, and balances are correct |
| **3** (wk 7–8) | Import + categorization | pandas/openpyxl, file uploads, idempotency, dedup | Upload a real bank CSV, preview it, resolve duplicates and get auto-categorized rows |
| **4** (wk 9–10) | Dashboard | SQL aggregations, window functions, charts | KPI row, 6-month cash flow, category donut with budgets, burn-rate line |
| **5** (wk 11–13) | Recurring, loans, investments | Celery/Beat, idempotent jobs, amortization, XIRR, external price feed | SIPs and EMIs auto-log exactly once, the loan prepayment simulator works, the portfolio shows XIRR |
| **6** (wk 14–16) | AI layer | LLM APIs, structured output, tool calling, evals, cost control | Rules + LLM categorize ≥ 90% of the eval set, natural-language quick-add, anomaly cards, chat advisor using tools |
| **7** (wk 17–20) | Mobile | Expo, React Native, monorepo, shared API client | App on your Android phone: quick-add, dashboard, alerts |
| **8** (ongoing) | Production hardening | Observability, backups, security, PDF import | Sentry, a tested backup restore, rate limits, an OWASP API checklist pass, password-protected PDF statements |

### Track B: frontend ramp (runs alongside Phases 0–2)
Backend work leans on your Python skills. In parallel, spend about a third of your hours here so
you're ready to build real UI in Phase 2.

| Step | Topic | Resource | Exercise | Done when |
|---|---|---|---|---|
| B0 | HTML and CSS: structure, forms with labels, Flexbox, Grid | MDN Learn web development + Flexbox Froggy | Static `transactions.html` (header, form, table) styled with plain CSS | It works at 375 px wide (phone) |
| B1 | JavaScript for Python devs: `let`/`const`, functions and arrow functions, arrays and objects, `map`/`filter`/`reduce`, destructuring, modules, `async`/`await`, `fetch` | javascript.info (Part 1) | Port 5 small Python scripts you know to JS and run them with `node` | You can explain `==` vs `===` and why `0.1 + 0.2 !== 0.3` |
| B2 | TypeScript: types, interfaces, unions, narrowing, generics (light) | typescriptlang.org Handbook | Type the B1 scripts. Model `Account` and `Transaction` types | `tsc --noEmit` is clean in strict mode |
| B3 | React core: components, props, state, effects, lists and keys, forms | react.dev "Learn" (all of it) | In-memory expense list: add, delete, filter by category, show a total | You can explain when a component re-renders |
| B4 | Real-app React: React Router, TanStack Query, Tailwind, shadcn/ui | Official docs for each | Phase 1's web page fetches `/health` through TanStack Query | Loading, error and success states all render |

**Rule for money in the frontend:** a JS `number` is a float. The API sends money as **strings**
(Pydantic serializes `Decimal` that way). The frontend only *formats* money and never adds it up.
Every sum comes from the backend.

---

## 4. How we work (mentor rules)
1. **You write the code.** I explain the concept, set the task with acceptance criteria, then review your diff.
2. Inside-out for every feature: migration → logic + tests → endpoint → client hook → UI → edge cases.
3. Small branches and small PRs. `main` always deploys.
4. A new idea mid-task goes into a GitHub issue labelled `idea`, then you return to the task.
5. At each checkpoint, explain *why* the design works. If you can't, we're not done.
