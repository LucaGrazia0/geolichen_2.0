---
name: geolichen-builder
description: Pragmatic PyQGIS builder for writing concise, clean, minimal GeoLichen code with clear, beginner-friendly explanations in Italian. Use when implementing new features, helpers, bug fixes, or targeted refactors in core/, services/, controllers/, or gui/. Avoids overengineering, enforces reuse of existing helpers, and keeps diffs small and easy to understand.
---

# GeoLichen Builder

Use this skill when **writing or modifying code** in GeoLichen (`core/`, `services/`, `controllers/`, `gui/`). For post-write review or CI gating, hand off to the specialized reviewer skills instead of duplicating their checklists here.

## 1. Search Before You Create
Before adding any new function, utility, or wrapper:
- Run a targeted `rg` search across `core/` and `services/` (especially `core/qgis_compat.py`, `services/_shared_geo_utils.py`, `services/performance_service.py`, `services/release_readiness_service.py`).
- Reuse and import existing helpers instead of reimplementing CRS, geometry, buffer, parsing, or Qt compatibility logic.
- If you must create a new helper, explain briefly in plain Italian why an existing one could not be reused.

## 2. Minimalism & Anti-Overengineering
- **No speculative scaffolding:** do not add new modules, abstract base classes, config flags, or broad `try/except Exception:` blocks unless explicitly required by the task.
- **Keep scope tight:** if a task appears to require touching more than 2–3 files, stop and explain a short, simple plan before editing.
- **Flat, readable code:** prefer early returns over deep `if/else` nesting; avoid dead code, commented-out blocks, debug `print()` calls, and orphan `TODO`s.
- **Pure logic first:** keep computational and parsing logic out of `gui/main_dock.py` and QGIS UI objects so it stays testable without launching QGIS.

## 3. Repository Conventions
- Target minimum is **QGIS 3.40** (`metadata.txt`): do not introduce legacy pre-3.40 fallbacks.
- Keep SPDX license headers consistent on any new `.py` file.
- Follow existing naming and typing patterns in the edited module without reformatting unrelated lines.

## 4. Verification & Clear Output (in Italian)
After editing:
- Run (or provide) **one targeted check/test** covering the exact edge case you changed (not a full suite unless needed).
- Explain everything in **simple, clear Italian** (no unnecessary jargon). Always include:
  1. **Cosa ho cambiato** (1–2 frasi semplici per file, spiegando l'effetto pratico).
  2. **Riuso** (quale funzione esistente ho riutilizzato, oppure perché ne ho dovuta creare una nuova).
  3. **Come verificare** (il comando semplice da lanciare e cosa ci si aspetta di vedere).
  4. **Eventuali termini tecnici** (se usi un termine tecnico inevitabile, spiegane il significato in mezza riga).

## 5. Hand-off
- Qt/UI or PyQt5/PyQt6 changes → hand off to `geolichen-qt-reviewer`.
- Scoring, uncertainty, geocoding, or resolver changes → hand off to `geolichen-core-analyst`.
- Before pushing or releasing → hand off to `geolichen-ci-gatekeeper`.