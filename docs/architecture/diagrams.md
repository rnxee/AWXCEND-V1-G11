# AWXCEND — Diagrams (Mermaid sources)

GitHub renders these directly. The manuscript's figures are rendered from these sources with mermaid-cli into `docs/manuscript/figures/` (named `diagrams_<n>.png` in order of appearance).

## C4 Level 1 — System context

```mermaid
flowchart TB
  player([Player<br/>adult gym-goer, phone-first])
  mod([Moderator / Admin])
  awx[AWXCEND<br/>Flet app: Android + Windows]
  supa[(Supabase<br/>Auth, Postgres, Edge Functions, Storage)]
  usda[USDA FoodData Central]
  ai[AI model endpoint<br/>Ollama-compatible]
  player -->|logs workouts and meals, chats| awx
  mod -->|reviews reports, sanctions| awx
  awx -->|HTTPS JSON + JWT| supa
  supa -->|food lookup fallback| usda
  supa -->|coach prompts| ai
```
*Figure 2. C4 system context.*

## C4 Level 2 — Containers

```mermaid
flowchart TB
  subgraph Device["Player's device"]
    views[Views<br/>Flet screens, src/views]
    vms[ViewModels<br/>src/viewmodels]
    data[Data layer<br/>api.py, data/, offline_store.py]
    svc[Service clients<br/>src/services]
    pose[Pose pipeline<br/>OpenCV + MediaPipe, desktop]
    local[(Local storage<br/>SharedPreferences, SQLite cache, log file)]
    views --> vms --> data
    vms --> svc
    data --> local
    views --> pose
  end
  subgraph Supabase
    auth[Auth<br/>JWT 1 h + refresh rotation]
    fn[67 Edge Functions<br/>Deno / TypeScript]
    db[(Postgres<br/>65 tables, RLS)]
    st[(Storage<br/>post and report images)]
  end
  data -->|sign in, refresh| auth
  data -->|HTTPS + Bearer JWT| fn
  svc -->|search-food| fn
  fn -->|service role, transactions| db
  fn --> st
```
*Figure 3. C4 containers. The client never writes the database directly.*

## UML use case diagram

```mermaid
flowchart LR
  P([Player])
  M([Moderator])
  A([Admin])
  USDA([USDA FDC])
  subgraph AWXCEND
    UC1((Log a workout))
    UC2((Search food and log a meal))
    UC3((Track a run or walk))
    UC5((Use the app offline))
    UC4((Sanction a player from a report))
    UC6((Change a user's role))
  end
  P --- UC1 & UC2 & UC3
  M --- UC4
  A --- UC4 & UC6
  UC2 --- USDA
  UC1 -. include .-> UC5
  UC2 -. include .-> UC5
```
*Figure 4. Use cases. Admin inherits the moderator's use cases.*

## UML class diagram — meals (MVVM)

```mermaid
classDiagram
  direction LR
  class FoodView {
    +view(app, vm) Control
    -redraw()
  }
  class MealViewModel {
    +state: MealState
    +subscribe(observer)
    +load()
    +search(query) async
    +log_meal(item, grams_text, period) tuple
    +edit_meal(meal, grams_text, period) tuple
    +delete_meal(meal) tuple
    +today_totals dict
  }
  class MealState {
    logs: list
    loading: bool
    offline: bool
    query: str
    results: list
    search_status: str
    search_message: str
    last_updated: datetime
  }
  class MealRepository {
    +list_logs() MealList
    +add(body) tuple
    +edit(meal, grams, period) str
    +delete(meal) str
  }
  class FoodApiClient {
    +search(query) async list
    +for_api(api)$ FoodApiClient
  }
  class FoodCache {
    +put(query, results)
    +get(query) tuple
  }
  class OfflineStore
  class Api
  FoodView --> MealViewModel : observes
  MealViewModel *-- MealState
  MealViewModel --> MealRepository
  MealViewModel --> FoodApiClient
  MealViewModel --> FoodCache
  MealRepository --> Api
  MealRepository --> OfflineStore
```
*Figure 5. Class diagram of the meals feature.*

## UML activity diagram AD-1 — Log a meal

```mermaid
flowchart TD
  s((start)) --> pick[Pick a food from results]
  pick --> enter[Enter grams and meal period]
  enter --> valid{1 ≤ grams ≤ 5000<br/>and a number?}
  valid -- no --> err[Show field error] --> enter
  valid -- yes --> signed{Signed in with<br/>offline store?}
  signed -- no --> online[Send log-meal] --> ok
  signed -- yes --> save[Save on device] --> sync[Try sync now]
  sync --> synced{Synced?}
  synced -- yes --> ok[Show gold earned]
  synced -- no --> later[Show: saved, will sync when online]
  ok --> totals[Update today's totals]
  later --> totals
  totals --> e((end))
```
*Figure 6. Activity: log a meal (FR-09, FR-07).*

## UML activity diagram AD-2 — Sanction from a report

```mermaid
flowchart TD
  s((start)) --> open[Open Admin → Reports]
  open --> read[Read report and context excerpt]
  read --> decide{Action needed?}
  decide -- no --> dismiss[Resolve as no action] --> e((end))
  decide -- yes --> kind{Ban or restrict?}
  kind -- ban --> dur
  kind -- restrict --> priv[Choose privileges: post, chat, DM, friends, report] --> dur
  dur[Choose duration and reason] --> preview[Preview: ends on ...]
  preview --> confirm[Confirm]
  confirm --> may{Server: actor may sanction target?<br/>admins cannot be sanctioned; only admins may sanction moderators}
  may -- no --> refused[Show refusal reason] --> e
  may -- yes --> server[Store sanction, resolve report, write audit log]
  server --> e
```
*Figure 7. Activity: sanction a player (FR-19).*

## UML sequence diagram SD-1 — Log a workout (online and offline)

```mermaid
sequenceDiagram
  actor P as Player
  participant V as Train view
  participant S as OfflineStore
  participant A as Api
  participant F as log-workout (Edge Function)
  participant D as Postgres
  P->>V: enter sets, reps, weight
  V->>VM: prepare_log(form values)
  VM-->>V: validated payload or field error
  V->>R: add(payload)
  R->>S: add_workout(payload)
  S-->>R: local record + client_request_id
  R->>A: call("log-workout", payload + client_request_id)
  alt online
    A->>F: POST + Bearer JWT
    F->>F: auth, ban check, rate limit, validate
    F->>D: log in one transaction (XP, rank, record)
    D-->>F: row id, xp_earned
    F-->>A: 200 {xp_earned}
    A-->>V: result
    V->>S: mark synced
    V-->>P: "+XP"
  else no connection
    A-->>R: ApiError("No internet connection.")
    R-->>V: local / pending result
    V-->>P: "saved locally · pending sync"
  Note over S: Home retries later with backoff (5 s doubling, capped at 3600 s), same client_request_id
  end
```
*Figure 8. Sequence: log a workout (FR-05, FR-07).*

## UML sequence diagram SD-2 — Food search with cache fallback

```mermaid
sequenceDiagram
  actor P as Player
  participant V as Food view
  participant VM as MealViewModel
  participant C as FoodApiClient
  participant K as FoodCache (SQLite)
  participant F as search-food
  P->>V: type "adobo", Search
  V->>VM: page.run_task(vm.search, "adobo")
  VM->>C: await search("adobo")
  C->>F: GET ?q=adobo (timeout 10 s)
  alt success
    F-->>C: 200 results
    C-->>VM: foods
    VM->>K: put("adobo", foods)
    VM-->>V: notify → redraw results
  else timeout / offline / HTTP error
    C-->>VM: raise FoodApiError(kind)
    VM->>K: get("adobo")
    alt cached
      K-->>VM: foods, fetched_at
      VM-->>V: "… Showing saved results." + Last updated
    else nothing saved
      VM-->>V: "… There are no saved results for “adobo” yet."
    end
  end
```
*Figure 9. Sequence: food search (FR-08, NFR-01).*

## UML state machine SM-1 — GPS run

```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> Notice: Start (first time)
  Notice --> Idle: Decline
  Notice --> Permission: Accept
  Idle --> Permission: Start (notice already accepted)
  Permission --> Idle: Denied / plugin missing
  Permission --> Tracking: Granted
  Tracking --> Tracking: fix accepted (≤ 30 m, ≤ 10 m/s, ≥ 3 m step) / add distance
  Tracking --> Tracking: fix rejected (weak, jump, drift, out of order)
  Tracking --> Paused: Pause
  Paused --> Tracking: Resume (gap not counted)
  Tracking --> Review: Stop
  Paused --> Review: Stop
  Review --> Logged: distance ≥ 100 m / log distance + time
  Review --> Idle: distance < 100 m / not logged
  Logged --> Idle
  Tracking --> Idle: leave screen / GPS stopped
```
*Figure 10. State machine: GPS run (FR-13, FR-14).*

## ER diagram (core tables)

```mermaid
erDiagram
  direction LR
  USERS ||--o{ WORKOUT_LOGS : logs
  USERS ||--o{ FITRACK_LOGS : logs
  FOODS |o--o{ FITRACK_LOGS : "picked in"
  USERS ||--o{ CHAT_MESSAGES : sends
  USERS ||--o{ DIRECT_MESSAGES : "sends / receives"
  USERS ||--o{ FRIENDSHIPS : "requests / receives"
  USERS ||--o{ GYMMUNITY_POSTS : writes
  USERS ||--o{ USER_REPORTS : "files / is reported"
  USERS ||--o{ USER_SANCTIONS : "receives / issues"
  USERS ||--o{ USER_CONSENTS : gives
  USERS { uuid id PK
    text username
    text role
    text focus_type
    int xp }
  WORKOUT_LOGS { uuid id PK
    uuid user_id FK
    text exercise
    int sets
    int reps
    int duration_seconds
    numeric distance_m }
  FITRACK_LOGS { uuid id PK
    uuid user_id FK
    uuid food_id FK
    numeric weight_g
    text meal_period }
  FOODS { uuid id PK
    text name
    numeric calories
    text source }
  USER_SANCTIONS { uuid id PK
    uuid user_id FK
    text kind
    timestamptz ends_at }
  OFFLINE_SYNC_OPERATIONS {
    uuid id PK
    uuid user_id FK
    text request_id
    text operation
    jsonb response }
  USERS ||--o{ OFFLINE_SYNC_OPERATIONS : queues
```
*Figure 11. Entity–relationship diagram of the core tables.*
