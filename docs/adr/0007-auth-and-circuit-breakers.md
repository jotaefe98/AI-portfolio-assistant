# 0007. Passwordless allowlist auth, rate limits and spend circuit breakers

- **Status:** Proposed
- **Version:** 2.6
- **Date:** 2026-12-12

## Context
The app is public-facing but meant for a small audience: people at the companies Juan
applies to, whom he allowlists himself. Each question costs money. An open endpoint is a
wallet with no lock on it.

## Decision
- **Auth:** passwordless, by personal login link, and only for people in `allowed_users`.
  **Juan creates each link with the admin CLI and sends it himself.** There is no email
  provider and no "send me a link" form, so there is nothing to enumerate or spam.
- **Login links:** a random 256-bit token, valid for 7 days on any number of devices, so a
  person can open it on a computer first and later on a phone. Each device gets its own
  session, and the link counts the devices it signed in, so Juan can see how it was used.
  Opening it again on a device already signed in as that person keeps the session it has.
  Rate and spend limits apply per person, whatever the number of devices. The link points
  to the frontend's login page with the token in the URL fragment, which browsers never
  send to a server, so it stays out of access logs. The page posts it to the API.
- **Login sessions:** a second random token in a cookie that is HttpOnly (page scripts cannot
  read it), Secure (HTTPS only, off for local plain-HTTP runs) and SameSite=Lax (other sites
  cannot make the browser send it with a POST). Sessions last 30 days and can be ended by
  logging out. **Only SHA-256 hashes of both tokens are stored**, so reading the database is
  not enough to log in.
- **Access is checked on every request**, not only at login: archiving a tenant or reaching
  a user's `expires_at` ends their open sessions at once. Every invalid case (unknown,
  expired, no access) gets the same answer.
- **One public read:** `GET /api/welcome` returns only the candidate's name and the contact
  link (`CONTACT_URL`) for the login page. It reads no database and says nothing about any
  company or person.
- **No endpoint that costs money is served without a login method.** The ask endpoint is
  only mounted when the app is given a way to identify the user; the tenant and user come
  from that identity, never from the request body.
- **Each allowed user belongs to one tenant (company).** Logging in fixes the tenant for the
  whole session; it is never taken from the request body. Access can expire
  (`expires_at`) and ends when the tenant is archived (look for *Multi-tenancy*).
- **Juan manages access** with a small admin CLI: add tenants and users (with notes and an
  optional expiry), change notes, archive a tenant, create login links. An admin web page
  can come later.
- **Dev mode (local only):** with `DEV_LOGIN_EMAIL` set, the API offers one more route that
  signs the browser in as that person with no link. It issues a fresh login link and
  redeems it at once, so it runs the same session path as a real login. It needs an owner
  connection to issue the link, which only the local setup provides. The API refuses to
  start with it when cookies are HTTPS-only, which every deployed environment uses, and
  without the setting the route does not exist. The frontend tries it only when its own
  runtime config turns it on.
- **Rate limits per user:** questions per minute and per day, counted from the stored
  questions. Every endpoint that costs money needs a login, so the user is the right key.
  Per-IP limits belong at the edge, in front of the app (look for *Infrastructure*).
- **Spend circuit breakers:** caps per user (daily), per tenant (daily) and globally (daily
  and monthly), computed from `llm_usage_logs`. Days and months are UTC.
- **Checked before the question costs anything:** a question starts only if every limit has
  room. When one is reached the API answers 429 with a clear message, and no model call is
  made. A question in flight can go over a spend cap by its own cost (a fraction of a cent);
  the next one is refused.
- **Visible to each person:** Settings shows their own questions today and this minute and
  the cost of their answers today, each against its limit, with when the daily counts reset:
  always 00:00 UTC, shown as that fixed time plus the time left (`GET /api/usage`). The
  messages for a reached daily limit say the same. In the chat, a ring beside the send
  button fills as the person's fullest limit does; clicking it shows each limit with its
  percentage and reset, and links to Settings. It refreshes after every question. Company and global budgets are not shown: they would reveal
  other people's activity.
- **Starting values** (env vars, so they change without a release): 5 questions a minute and
  60 a day per user; $0.50 per user a day, $2 per tenant a day, $5 a day and $30 a month
  overall. They are deliberately low for a small audience; raise them when real usage says so.
- Counting from the database rather than in memory means the limits hold across restarts
  and across several copies of the API.
- **Scoped agency:** the assistant can only read its own knowledge base. It has no tools that
  write, send or browse.
- **Baseline hardening:** strict CORS allowlist, security headers, and GDPR data minimisation
  (store only what is needed, with a defined retention policy).
- **Input/output guardrails** (prompt-injection checks, output filters) come in phase 2.

## Alternatives considered
- **Open/anonymous access.** This means unbounded cost and abuse.
- **Passwords or OAuth.** Passwords are more friction and more to secure for a tiny audience. OAuth could come later.
- **Emailing links from the app.** It needs an email provider, sender-domain setup and a
  public "send me a link" form to protect. For a handful of people Juan invites himself,
  sending the link by hand is simpler and more personal.
- **Signed cookies or JWTs instead of stored sessions.** They need no lookup, but cannot be
  revoked before they expire. A stored session ends at once on logout or archiving, and the
  lookup is one indexed query.
- **In-memory rate limits.** Simpler, but reset on every restart and differ between copies.
- **One-time links, or a cap on devices.** Safer if a link is forwarded, but a recruiter
  who opens it on a computer could not use it again on a phone. The people are few and
  hand-picked, every link expires in a week, the limits cap any cost, and the use count
  shows when a link has been opened more than expected.

## Consequences
- No email adapter is needed. Juan's own inbox is the delivery channel, which also means
  each link goes out with a personal note.
- Limits are checked in the application layer, so they apply whatever the entry point.

## Open questions
- Whether to email login links automatically later (behind a port), if the audience grows.
- Retention: how long to keep chat messages and usage logs.
