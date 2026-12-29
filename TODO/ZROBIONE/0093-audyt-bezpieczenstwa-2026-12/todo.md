---
noteId: "7475717c978f4aeeafc0e1a853cf8761"
tytul: "Audyt bezpieczeństwa i aktualizacje (2026-12)"
numer: "0093"
status: zrobione
priorytet: p1
tags: [todo, bezpieczenstwo, zaleznosci]
zalezy_od: []
utworzono: 2026-12-29 14:00
zaktualizowano: 2026-12-29 14:02
zamknieto: 2026-12-29 14:02
---

# 0093 — Audyt bezpieczeństwa i aktualizacje (2026-12)

> [!info] Status
> **zrobione** · priorytet **p1** · [← tablica zadań](../../README.md)

## Cel

Cotygodniowy przegląd: aktualne zależności paczki i CI oraz utwardzenie miejsc, w których aplikacja przyjmuje dane
z sieci.

## Kontekst

- Zależności paczki: [python3-deps.yaml](../../../flatpak/python3-deps.yaml) — Dependabot tego pliku nie czyta.
- Powiązane dokumenty: [httpx](../../../docs/integracje/httpx.md),
  [Qt / PySide6](../../../docs/integracje/qt-pyside6.md),
  [GitHub Actions](../../../docs/integracje/github-actions.md)

## Kryteria akceptacji

- [x] Zależności paczki i CI bez zgłoszeń `pip-audit`
- [x] Teksty z serwera pokazywane dosłownie, z testem
- [x] Odpowiedzi HTTP z limitem rozmiaru i czasu, z testem
- [x] Adresy zapytań poza logiem, z testem
- [x] Dokumentacja zaktualizowana

## Kroki

- [x] Koła w `python3-deps.yaml` i `requirements-ci.txt`
- [x] CodeQL, Scorecard i zizmor w workflowach
- [x] Poprawki w kodzie i testy

## Materiały

Brak osobnych plików.

## Dziennik

### 2026-12-29 14:00

- Utworzono zadanie.
- **14:02** Testy, lint i audyty zielone; poprawki w gałęzi maintenance/2026-12-29.

## Wynik

- Paczka: certifi 2026.11.20, httpx 0.29.0, anyio 4.16.0, idna 3.22; te same wersje w CI.
- Kod: [http_limits.py](../../../src/dk_tracker/core/http_limits.py), `PlainLabel` i `PlainTip` w QML, zwykły tekst
  w okienku przy tacce, logger `httpx` od `WARNING`.
- Paczki Flatpak nie zbudowano w tym zadaniu (brak Dockera); zmiany trafią do użytkowników z następnym wydaniem.
