---
noteId: "bdee0c72f53043ac82d1558b8eae0007"
tytul: "Wydanie jednym przyciskiem w GitHub Actions"
numer: "0094"
status: zrobione
priorytet: p2
tags: [todo, ci, wydanie]
zalezy_od: []
utworzono: 2026-12-29 14:09
zaktualizowano: 2026-12-29 14:10
zamknieto: 2026-12-29 14:10
---

# 0094 — Wydanie jednym przyciskiem w GitHub Actions

> [!info] Status
> **zrobione** · priorytet **p2** · [← tablica zadań](../../README.md)

## Cel

Właściciel uruchamia wydanie przyciskiem w GitHubie: testy, tag i dopiero potem budowa i publikacja.

## Kontekst

- Prośba użytkownika (2026-12-29 14:09): GitHub Actions mają robić wydania po testach.
- Powiązane dokumenty: [wydania](../../../docs/procesy/wydania.md),
  [GitHub Actions](../../../docs/integracje/github-actions.md)

## Kryteria akceptacji

- [x] `wydaj.yml` działa tylko z `main`, powtarza testy, tworzy tag i uruchamia `wydanie.yml` na tym tagu.
- [x] Odmowa, gdy tag istnieje albo dla commita działała już „Strona”.
- [x] Testy pakietu i dokumentacja zaktualizowane.

## Kroki

- [x] [wydaj.yml](../../../.github/workflows/wydaj.yml), start ręczny w
  [wydanie.yml](../../../.github/workflows/wydanie.yml).
- [x] Testy w [test_pakiet.py](../../../tests/test_pakiet.py).

## Materiały

Brak.

## Dziennik

### 2026-12-29 14:09

- Utworzono zadanie.
- **14:10** Workflow Wydaj, testy i dokumentacja.
- **14:10** Status: zrobione → do-zrobienia.
- **14:10** Workflow Wydaj, testy i dokumentacja.

## Wynik

- Przycisk **Actions → Wydaj → Run workflow**. Pierwsze prawdziwe wydanie tą drogą jeszcze się nie odbyło.
