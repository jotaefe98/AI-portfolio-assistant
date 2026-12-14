# 0016. Frontend architecture: ports and adapters in React, mobile first

- **Status:** Proposed
- **Version:** 1.15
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
- **The assistant is called Jotabot.** With no profile pictures anywhere, the name (and a
  small wordmark) is its identity in the header, in the menu and in the browser tab.
- **Screens:**
  - **Login:** where the link lands. "Signing you in", then a new chat. Without a link (or
    after logging out) it says access is private and to open the personal link you were
    sent; an expired link says links last a week. Both offer "Contact Juan on LinkedIn".
    The candidate's name and that link come from the API (`CONTACT_URL`), so the public
    setup shows the fictional candidate. The look is quiet and corporate: one card over
    three soft brand-coloured lights drifting slowly on a faint grid, still with reduced
    motion; the splash and fatal errors share it.
  - **Chat** (also the start screen; there is no separate home page):
    - A new chat shows a welcome card with the person's name, then "What
      would you like to know?" and suggested questions (a curated list for now).
    - Questions on the right, answers on the left, no avatars.
    - Numbered source pills under each answer open the document title and the exact
      quote. "Not in my sources" answers look muted; a "low confidence" tag appears only
      when it applies.
    - A copy action on answers (its tick shows only once the text is really copied); a
      thinking indicator while waiting.
    - A pill composer pinned at the bottom, with the line "Answers come only from the
      candidate's documents, always with sources." While it is not focused, a short white
      light runs around its outline (first after a few seconds, then now and then), at one
      speed and length. It runs on one shared clock with the synthwave button's shine, so
      the two flash together; while the box is focused its light skips its turns and then
      rejoins the same rhythm.
    - Limits and outages show as a banner above the composer, with "Try again" to send the
      same question again (after a limit, once it has passed).
  - **Settings:** account (name, read only), how Jotabot is built (links to
    the public repo), what is stored and why, and log out.
- **Navigation:** one menu: New chat at the top, then every past chat (titled by its first
  question, no model call) in a scrolling list, and the account pinned at the bottom,
  which opens Settings. No bottom bar or rail. Hovering a chat highlights it and shows a
  "…" button (always shown on touch screens); its menu has one option, a red Delete, which asks "Delete chat?" before deleting. A long
  title fades out rather than ending in "…", so it is not confused with that button.
  Jotabot's name at the top of the menu also opens a new chat. On a new chat already,
  neither does anything, so a question being typed is kept.
  - On phones, a menu button (three lines) at the top left opens it as a drawer from the
    left over the current screen, which blurs behind it.
  - On larger screens it is a sidebar beside the content, open by default. A sidebar
    button closes it and opens it again; the choice is remembered on that device.
- **Mobile first.** Styles start from a phone screen and add layout for larger ones.
  The composer stays pinned above the keyboard and clear of the device's safe areas.
- **Sources.** Under an answer, one chip per cited section (a section cited twice shows
  once), named by its heading and the document's kind. A chip opens the source the way
  the menu opens, mirrored on the right: a panel beside the chat on larger screens, closed
  until a source is opened, and a drawer on phones. It shows the whole section with the
  quoted words highlighted, and links the answer's other sections of the same document.
- **Look and feel.** A small in-house design system (`ui/design`) built on design tokens
  (colour, spacing, radius, motion) as CSS variables:
  - **Dark only.** No light theme and no theme switch.
  - **Colour:** a deep navy base, dark navy-grey surfaces, one blue for actions (send,
    links, focus) and a periwinkle-to-violet gradient as the only other strong colour.
    The same palette on every screen size.
  - **The chat sits on a soft gradient background** (navy into violet, with a glow), with
    the person's own messages as gradient bubbles and answers on dark surfaces.
  - **An optional synthwave background.** A small palm-and-sun button at the top right of
    the chat turns on an animated scene behind it: a striped sun, low-poly mountains that
    dip in front of it, and a neon road rolling forward between palms. It is drawn in code
    on a canvas (no images), in an 8-bit look, under a dark veil so text stays readable;
    its brightness, speed and look are set in one place. It is off by default, the choice
    is remembered in that browser, and the scene holds still for people who ask their
    device to reduce motion. Every few seconds a light sweeps over the button so it is
    noticed, on the same clock as the question box's light. Chips and answer bubbles have a dark frosted fill, and text that sits
    straight on the background a soft dark halo, so they stay readable over the scene.
  - **Shapes:** large rounded cards, pill buttons and chips (outlined; filled when
    chosen), one font, generous spacing.
  - **Motion** is subtle (answers fade in, sheets slide) and switched off for people who
    ask their device to reduce motion.
- **Left out on purpose:** voice and attachments, chat search, renaming or deleting chats,
  regenerating answers (it costs a model call), thumbs up or down (nowhere to store them
  yet), and installing as an app. Each can come later.
- **Accessible by default.** Keyboard reachable, visible focus, new answers announced to
  screen readers, and colour contrast checked against WCAG AA.
- **Libraries, each for one job:**
  - Tailwind CSS: utility styling on top of the tokens.
  - Radix UI primitives: accessible dialogs, sheets, menus, popovers and tooltips.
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
- Past chats need the API to list a person's conversations and return one with its
  messages, and answers must keep their sources so a reopened chat still shows them
  (look for *Data model*).
- The login cookie is SameSite=Lax, so the frontend and the API must be served from the
  same site in every environment. Locally both are on `localhost`. For the cloud, look for
  *Infrastructure*.

## Open questions
- Suggested questions tailored to each company instead of one curated list.
- A "how this answer was made" drawer (sources found, model, tokens and cost per answer)
  would show off the system. It needs the API to return that data first.
- Whether to add end-to-end tests at a phone screen size in CI, and when.
