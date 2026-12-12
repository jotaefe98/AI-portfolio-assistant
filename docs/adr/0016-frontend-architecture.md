# 0016. Frontend architecture: ports and adapters in React, mobile first

- **Status:** Proposed
- **Version:** 1.0
- **Date:** 2026-12-12

## Context
The frontend is what a hiring team actually sees, often first on a phone, so it has to
look polished and feel fast. It is also part of the exhibit: its code should show the same
care as the backend. That means clear layers, logic that can be tested without a browser
or a network, and a structure that is easy to explain in an interview.

The backend already follows ports and adapters (look for *Hexagonal architecture*). Using
the same idea on the frontend means one mental model for the whole system.

## Decision
- **Layers.** Each folder under `src/` is a layer, and each layer may import only the ones
  listed:

  | Layer | Holds | May import |
  |-------|-------|------------|
  | `domain` | Plain TypeScript: types (answer, citation, conversation), conversation state, the user-facing meaning of each error | nothing |
  | `ports` | Interfaces the app needs from outside: auth (log in, who am I, log out), assistant (ask) | `domain` |
  | `adapters` | Implementations of the ports: HTTP (the real API) and in-memory fakes | `domain`, `ports` |
  | `hooks` | The use cases as custom hooks (`useSession`, `useLogin`, `useConversation`), written against ports only | `domain`, `ports` |
  | `ui` | Components that render props and raise callbacks; screens that join hooks to components | `domain`, `hooks`, `ui` |
  | `app` | The composition root: reads runtime config, builds the adapters, provides them, routes | everything |

  A test reads every import and fails if a layer breaks these rules, as the backend does.
- **Components render, hooks decide.** Components hold no data fetching and no business
  rules; they get data and callbacks as props. Hooks hold behaviour and get the ports from
  one React context, filled in by `app`. Swapping the HTTP adapters for fakes is a one-line
  change, which is how tests and a backend-free demo mode run.
- **The HTTP adapters own the API contract.** They send the login cookie, check every
  response against a schema before it reaches the app, and turn HTTP statuses into domain
  errors: not logged in, limit reached (with the server's message), unavailable, invalid
  request. Nothing above the adapters knows about status codes or JSON.
- **Mobile first.** Styles start from a phone screen and add layout for larger ones.
  On a phone, sources open in a bottom sheet; on a large screen, in a side panel. The
  composer stays pinned above the keyboard and clear of the device's safe areas.
- **Look and feel.** A small in-house design system (`ui/design`) built on design tokens
  (colour, spacing, radius, motion) as CSS variables. Dark by default, with a light theme
  for devices that prefer it. Motion is subtle and switched off for people who ask their
  device to reduce motion.
- **Accessible by default.** Keyboard reachable, visible focus, new answers announced to
  screen readers, and colour contrast checked against WCAG AA.
- **Libraries, each for one job:**
  - Tailwind CSS: utility styling on top of the tokens.
  - Radix UI primitives: accessible dialogs, sheets and tooltips.
  - Motion: animation.
  - TanStack Query: server state (who is logged in, sending questions).
  - React Router: two routes, the login page and the chat.
  - Zod: response schemas in the adapters.
- **Login link handling.** The login page reads the token from the URL fragment, removes it
  from the address bar at once, and posts it to the API (look for *Security*).
- **Tests by layer:**
  - domain: plain unit tests;
  - hooks: run against the in-memory fakes;
  - components: rendered with props only (Testing Library);
  - HTTP adapters: against a stubbed `fetch` returning real status codes and bodies.

  End-to-end journeys at a phone screen size can come later (look for *Testing*).

## Alternatives considered
- **Feature folders only (`features/chat`, `features/login`).** Familiar, but the
  boundaries between UI, logic and the network are left to discipline. Layers make them
  checkable. Features still group files inside `ui/`.
- **A global store (Redux, Zustand).** The state is small: one session and one
  conversation. Server state belongs in the query cache, and the rest fits in hooks.
- **A component library (MUI, Chakra).** Faster to start, but it looks like every other
  app and is hard to make distinctive. Radix gives accessible behaviour without a look.
- **CSS Modules or CSS-in-JS.** Workable. Tailwind with tokens keeps styles next to the
  markup, avoids naming every class, and needs no runtime.
- **A meta-framework (Next.js, Remix).** Server rendering brings no benefit to a logged-in
  chat behind an invitation, and would add a server to run.

## Consequences
- More folders than a small app strictly needs. In return, every rule is visible and
  checked, and the code reads the same way as the backend.
- New API calls start as a port and an adapter, then a hook, then UI. Small overhead, easy
  to review.
- The login cookie is SameSite=Lax, so the frontend and the API must be served from the
  same site in every environment. Locally both are on `localhost`. For the cloud, look for
  *Infrastructure*.

## Open questions
- A "how this answer was made" drawer (sources found, model, tokens and cost per answer)
  would show off the system. It needs the API to return that data first.
- Whether to add end-to-end tests at a phone screen size in CI, and when.
