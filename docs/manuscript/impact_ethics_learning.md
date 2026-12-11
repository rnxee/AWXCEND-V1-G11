# Impact, Ethics, and Learning

## 1 Social and user impact

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

AWXCEND is free and runs on low-end Android phones. Players who cannot pay for a coach or a subscription app can still use it.

What works in the player's favour:
- **Offline logging (FR-07):** players on prepaid mobile data do not lose their workouts or meals when the signal drops.
- **Local foods:** the food database includes Filipino foods and local names (for example "kanin"). Nutrition logging is therefore usable for local meals, not only for imported products.
- **Gamification:** XP, ranks and missions give beginners visible short-term progress, which is when most people give up.

What could work against the player:
- **Unhealthy pressure:** leaderboards and streaks can push some players too hard.
- **Mitigations already in the design:**
  - the relative strength board is opt-in (FR-24);
  - streak restores exist in the Shop;
  - the AI coach shows a notice that its advice is general and not medical (FR-26).

## 2 Privacy and data protection (RA 10173)

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

AWXCEND processes personal information: name, email, age and sex. It also processes data that can reveal health: weight, height, meals and training. Under the Data Privacy Act of 2012 and its IRR, the system applies the principles of transparency, legitimate purpose and proportionality as follows.

| Obligation | How AWXCEND meets it |
|---|---|
| Consent and transparency | Terms of Use, Privacy Policy and Cookie Policy are shown at sign-up. Versions are recorded in `user_consents`. New versions must be accepted again (FR-01, FR-21). The GPS and AI notices are separate consents (FR-14, FR-26) |
| Proportionality (data minimisation) | GPS stores only total distance and time, never the route. Camera video never leaves the device (NFR-12, ADR-004) |
| Data subject rights | Download your data (`export-my-data`), hide your account, delete it (FR-22). A sanction never blocks these rights (FR-19) |
| Security of processing | RLS; Edge Functions as the only write path; rate limits; no secrets in the client; tokens never logged (NFR-07 to NFR-10) |
| Age | Adults only (18+), checked before an account is created (FR-01) |
| Breach management | NPC Circular 16-03: notify the NPC and affected players within 72 hours of knowing about a breach. Team contact and response steps: **[TEAM INPUT]** |

**Remaining gap:** the app does not yet name a Data Protection Officer or a formal retention period for deleted accounts' backups. **[TEAM INPUT: decide and add to the Privacy Policy.]**

## 3 Security and abuse

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

Community features can be abused. The moderation design has four parts:
- **Reports and sanctions:** players report users, and moderators can ban or restrict them (FR-18, FR-19).
- **Separation of power:** nobody can sanction an admin or themselves, only admins can sanction moderators, and the audit log records sanctions and role changes.
- **Rate limits:** they slow down spam and automated abuse (NFR-07).
- **Legal backdrop:** RA 10175 (Cybercrime Prevention Act) applies to serious cases such as threats, harassment or illegal content. Moderators keep the report evidence and do not delete it.

## 4 Professional ethics (ACM/IEEE-CS Software Engineering Code)

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

| Principle | Application in this project |
|---|---|
| 1 Public | Health-related advice is labelled as general guidance; no medical claims |
| 3 Product | Requirements have fit criteria and tests; known defects and debt are disclosed (D-10, TD-1 to TD-5), not hidden |
| 6 Profession | AI use is disclosed in the AI Use Disclosure table; no work is claimed for a person who did not do it |
| 8 Self | Each member presents and explains the part they built |

## 5 Sustainability and maintainability

> **Rewrite: Jay Marion B. Ubante and Ydonna Pearl B. Quiaño**

- **Rules in one place:** the rules live on the server and in pure modules (counters, GPS, ViewModel), so a change is made once.
- **Automatic checks:** CI runs lint, the tests, the layer check and the traceability check on every push. A future team can change the code safely.
- **Measured debt:** the technical debt is listed and measured (16 older screens), and the next steps are planned.

## 6 Learning and reflection

> **Rewrite: each member writes their own paragraph**

**[TEAM INPUT]** Each member writes their own paragraph, in their own words, roughly 100–150 words. Suggested prompts:

- What did you build or test, and what was the hardest part?
- What would you do differently: requirements earlier? Tests first? Smaller pull requests?
- What did the layer check or the traceability check catch that you would otherwise have missed?
- How did you check the AI output you used, and where was it wrong?

| Member | Reflection |
|---|---|
| Gelorenz D. Sta. Ana | **[TEAM INPUT]** |
| Renz Angelo S. Priela | I worked on the backend and architecture boundary, especially the workout repository and ViewModel, Supabase schema and policies, offline-sync idempotency, and the Edge-Function-only write path. The hardest part was checking that the manuscript described the deployed code rather than an earlier design: rate limits, foreign keys, sanctions, and the `client_request_id` contract had to be traced back to migrations and function handlers. I would start the documentation and review checklist earlier, because stale diagrams and duplicated limits are easy to miss near a deadline. The layer check helped expose older screens that still bypass ViewModels. I used AI to locate inconsistencies and draft wording, but verified every technical claim against the repository and corrected its outdated function count and workflow details. |
| Jay Marion B. Ubante | **[TEAM INPUT]** |
| Ydonna Pearl B. Quiaño | **[TEAM INPUT]** |
