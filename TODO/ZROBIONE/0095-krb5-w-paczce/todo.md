---
noteId: "0dca561818734eb7a8c3e6fa194e155d"
tytul: "MIT krb5 1.22.5 w paczce i wydanie 0.10.26"
numer: "0095"
status: zrobione
priorytet: p1
tags: [todo, bezpieczenstwo, flatpak, zaleznosci]
zalezy_od: []
utworzono: 2026-12-31 06:58
zaktualizowano: 2026-12-31 06:58
zamknieto: 2026-12-31 06:58
---

# 0095 — MIT krb5 1.22.5 w paczce i wydanie 0.10.26

> [!info] Status
> **zrobione** · priorytet **p1** · [← tablica zadań](../../README.md)

## Cel

Paczka niesie bibliotekę MIT krb5 z aktualnymi poprawkami bezpieczeństwa.

## Kontekst

- Cotygodniowy audyt. Moduł `krb5` manifestu
  ([opis modułów](../../../docs/integracje/flatpak.md)) wymaga QtNetwork; aplikacja sama Kerberosa nie używa.
- Ani Dependabot, ani [strażnik Qt](../../../flatpak/straznik.py) nie pilnują tego modułu.

## Kryteria akceptacji

- [x] Manifest wskazuje 1.22.5 z sumą potwierdzoną w dwóch źródłach
- [x] Biblioteka buduje się opcjami z manifestu, a samotest aplikacji z nią przechodzi
- [x] Test pilnuje najniższej wersji
- [x] Dokumentacja zaktualizowana

## Kroki

- [x] Manifest i test
- [x] Dokumentacja
- [x] Wersja 0.10.26

## Materiały

Brak osobnych plików.

## Dziennik

### 2026-12-31 06:58

- Utworzono zadanie.
- **06:58** Start pracy.
- **06:58** Testy zielone; poprawka czeka na wydanie 0.10.26.

## Wynik

- Manifest: krb5 1.22.5; suma SHA-256 zgodna w Homebrew i OpenWrt. Pilnuje tego
  [test_pakiet.py](../../../tests/test_pakiet.py).
- Biblioteka zbudowana ze źródeł (tag 1.22.5) opcjami z manifestu; względem 1.22.2 nie zniknął żaden eksportowany
  symbol, a `dk_tracker.ui.selfcheck` z nią przechodzi.
- Paczki Flatpak nie zbudowano w tym zadaniu (brak Dockera); zrobi to workflow wydania.
