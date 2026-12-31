---
noteId: "0dca561818734eb7a8c3e6fa194e155d"
tytul: "MIT krb5 1.22.5 w paczce i wydanie 0.10.26"
numer: "0095"
status: w-trakcie
priorytet: p1
tags: [todo, bezpieczenstwo, flatpak, zaleznosci]
zalezy_od: []
utworzono: 2026-12-31 06:58
zaktualizowano: 2026-12-31 06:58
zamknieto:
---

# 0095 — MIT krb5 1.22.5 w paczce i wydanie 0.10.26

> [!info] Status
> **w-trakcie** · priorytet **p1** · [← tablica zadań](../../README.md)

## Cel

Paczka niesie bibliotekę MIT krb5 z aktualnymi poprawkami bezpieczeństwa.

## Kontekst

- Cotygodniowy audyt. Moduł `krb5` manifestu
  ([opis modułów](../../../docs/integracje/flatpak.md)) wymaga QtNetwork; aplikacja sama Kerberosa nie używa.
- Ani Dependabot, ani [strażnik Qt](../../../flatpak/straznik.py) nie pilnują tego modułu.

## Kryteria akceptacji

- [ ] Manifest wskazuje 1.22.5 z sumą potwierdzoną w dwóch źródłach
- [ ] Biblioteka buduje się opcjami z manifestu, a samotest aplikacji z nią przechodzi
- [ ] Test pilnuje najniższej wersji
- [ ] Dokumentacja zaktualizowana

## Kroki

- [ ] Manifest i test
- [ ] Dokumentacja
- [ ] Wersja 0.10.26

## Materiały

Brak osobnych plików.

## Dziennik

### 2026-12-31 06:58

- Utworzono zadanie.
- **06:58** Start pracy.

## Wynik
