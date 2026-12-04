# ADR-001: MVVM layers in the Flet client

> **Rewrite: Gelorenz D. Sta. Ana**

- **Status:** Accepted for meals and food search (release after 1.1.0). In progress for the other screens.
- **Date:** 2026-12-03
- **Deciders:** Team Apollo

## Context

The first Flet screens mixed three things in one function:
- drawing;
- validation;
- HTTP calls.

As a result, rules such as "a portion is 1–5000 g" could only be tested by opening a window. A change to one rule risked breaking the layout. The courses require layered code (CCCS 106 R3) and a layer check (CS 3110 Part II §6).

## Decision

Split the client into four layers. Imports go one way only.

| Layer | Holds | Contains Flet? |
|---|---|---|
| **Views** (`src/views`) | Drawing; the view reads `vm.state` and calls ViewModel commands | Only layer that does |
| **ViewModels** (`src/viewmodels`) | Screen state, rules and commands; observers are notified on change | No Flet |
| **Data** (`src/data`, `src/api.py`, `src/offline_store.py`) | Repositories, the only code that reaches player data on the server or device | — |
| **Services** (`src/services`) | Clients for outside services, such as the async food API client | — |

`tools/check_layers.py` checks the import rules, and CI runs it.

## Consequences

- **Good:**
  - Meal rules have 30 tests that never open a window.
  - Coverage: ViewModel 91 %, repository 90 %, food client 92 %, cache 100 %.
- **Good:** the layer check found 3 real violations on its first run. All 3 were fixed.
- **Cost:** 16 older screens still import `api` directly. They are listed as debt (TD-1), and the check reports them on every run.
- **Cost:** there are more files per feature (view, ViewModel, repository).
