---
noteId: "a623b049c34a473c8ef446e883fc9922"
tytul: Qt 6 / PySide6
tags: [integracja, qt, python, ui, tray]
status_integracji: w-uzyciu
wersja: PySide6 6.11.3; Flatpak — koła PyPI z Qt w środku na org.freedesktop.Platform 26.08 (Python 3.14)
utworzono: 2026-09-25 17:28
zaktualizowano: 2026-12-29 14:30
---

# Qt 6 / PySide6

> [!info] W skrócie
> Oficjalne wiązania Pythona do Qt 6 (Qt for Python). Dają UI aplikacji, ikonę w tacce
> (`QSystemTrayIcon`, na Linuksie przez SNI), pętlę zdarzeń i sieć. Decyzja:
> [ADR-0002](../decyzje/0002-stos-python-pyside6.md).

## Do czego używamy

| Obszar | Klasa Qt | Funkcje |
| --- | --- | --- |
| Ikona w tacce | `QSystemTrayIcon` (+ `QMenu` jako menu kontekstowe) | F-02, F-20 |
| Okno główne | Qt Quick / QML (`QQmlApplicationEngine`, Qt Quick Controls w stylu Basic, `QQuickImageProvider`) — logika w Pythonie (`QObject`, `QAbstractListModel`) | F-35 |
| Okno szybkiej obsługi, ustawienia | Qt Widgets ([ADR-0004](../decyzje/0004-architektura-rdzen-python-ui-qt.md)) | F-03…F-13 |
| Zegar / odświeżanie | `QTimer` | F-02, F-12 |
| Powiadomienia | `QSystemTrayIcon.showMessage` albo portal Notification | F-21 |
| Otwieranie linków | `QDesktopServices.openUrl` (w Flatpaku przez portal OpenURI) | F-08 |

## QSystemTrayIcon na Linuksie

Z [dokumentacji Qt 6](https://doc.qt.io/qt-6/qsystemtrayicon.html):

- Działa we wszystkich pulpitach implementujących **D-Bus StatusNotifierItem**
  (KDE, GNOME, Xfce, LXQt, DDE) oraz w tackach **XEmbed** pod X11.
- Sygnał `activated(reason)`: `Trigger` (lewy klik), `Context`, `DoubleClick`,
  `MiddleClick`.
- `isSystemTrayAvailable()` pozwala sprawdzić, czy jest host tacki. Używamy go do
  przełączenia w tryb okna ([GNOME bez tacki](gnome-appindicator.md)).
- `geometry()` zwraca położenie ikony. Na Waylandzie i tak nie ustawimy według niego okna.

> [!warning] Ograniczenia z dokumentacji Qt
>
> - „Od GNOME Shell 3.26 nie wszystkie `ActivationReason` są obsługiwane bez rozszerzeń.”
> - Zdarzenia `QEvent::ToolTip` i kółka myszy są dostępne **tylko na X11**.
>   Na Waylandzie tooltip ustawiamy wyłącznie właściwością `setToolTip()`.

```mermaid
flowchart LR
    CLICK[Klik w ikonę] --> SIG["activated(reason)"]
    SIG -->|Trigger| WIN[Pokaż / schowaj okno]
    SIG -->|Context| MENU[Menu kontekstowe<br/>rysowane przez host]
    SIG -->|MiddleClick| NONE[nic — celowo, bez przypadkowego stop]
```

## Flatpak

Qt jest w paczce ([ADR-0008](../decyzje/0008-qt-w-paczce-flatpak.md)): koła `shiboken6` i `pyside6-essentials` z PyPI
niosą własne Qt (biblioteki, QML, wtyczki platform Wayland/XCB, `xdg-desktop-portal`, ICU, tłumaczenia), a paczka stoi
na `org.freedesktop.Platform`, który Qt nie ma. Aktualizacja runtime'u nie dotyka więc prywatnego API Qt, z którym
PySide6 jest związany. Moduły i ich źródła: [Flatpak](flatpak.md#qt-w-paczce-adr-0008).

- `pyside6-essentials` ma wszystkie moduły aplikacji (Core, Gui, Network, Qml, Quick, QuickControls2, Svg, Widgets);
  `pyside6-addons` nie jest potrzebny.
- Do 0.10.19 paczka korzystała z bazy [io.qt.PySide.BaseApp](https://github.com/flathub/io.qt.PySide.BaseApp) na
  `org.kde.Platform` 6.11 — aktualizacja runtime'u do Qt 6.11.3 wyłączyła ją
  ([0085](../../TODO/ZROBIONE/0085-flatpak-qt-6-11-3/todo.md)).

## Testy

- Logika domenowa bez Qt: zwykły `pytest`.
- Widżety i sygnały: [pytest-qt](https://pytest-qt.readthedocs.io/) (fixture `qtbot`).

## Pułapki

> [!warning]
>
> - Na Waylandzie aplikacja nie ustawia pozycji okna
>   ([Wayland and Qt](https://doc.qt.io/qt-6/wayland-and-qt.html)).
> - `layer-shell-qt` (panele i popupy zakotwiczone w KDE) nie wchodzi w skład żadnego runtime'u — w paczce
>   budujemy go na nagłówkach Qt tej samej wersji co koło ([layer-shell-qt](layer-shell-qt.md)).
> - Qt z koła linkuje `libgssapi_krb5.so.2` (QtNetwork), którego `org.freedesktop.Platform` nie ma — paczka buduje
>   MIT krb5. Brak biblioteki kończy się `ImportError` przy pierwszym imporcie Qt; łapie to samotest
>   (`python3 -m dk_tracker.ui.selfcheck`).
> - Python w paczce pochodzi z runtime'u (26.08: 3.14), CI testuje na 3.13 — koła PySide6 są `abi3`.

- **Tekst**: `Label` i `Text` w QML oraz `QLabel` same zgadują format (`AutoText`). Teksty z serwera pokazujemy
  zawsze dosłownie: w QML przez `PlainLabel` i `PlainTip` (podpowiedzi), w Qt Widgets przez
  `setTextFormat(PlainText)` i `plain_tooltip`. Pilnuje tego
  [test_plain_text.py](../../tests/ui/main_window/test_plain_text.py).
- **QML**: `checked` w `Button` jest `FINAL` — własna właściwość musi mieć inną nazwę (`active`). Brak klucza w mapie
  `QVariantMap` to tylko ostrzeżenie w QML — `MainBridge` zakłada wszystkie klucze od startu, a test pada na każdym
  ostrzeżeniu przy ładowaniu. Wiersze `ListView` mają tylko rodzica wizualnego, więc `findChild` ich nie widzi —
  testy szukają po `childItems()`.
- **Styl Basic** ma własne, jasne kolory kontrolek — paleta `ApplicationWindow` musi przyjść z motywu aplikacji.
  Na KDE motyw platformy ustawia wcześniej styl `org.kde.desktop`, który tej palety nie bierze (białe pola na
  ciemnym oknie) — `MainWindow` zawsze wybiera Basic. Basic przebarwia też ikony kolorem tekstu: przyciski z
  kolorowym glifem mają `icon.color: "transparent"`.
- **`QWindow.show()` to na pulpicie `showNormal()`** — wywołane na otwartym, zmaksymalizowanym oknie zdejmuje
  maksymalizację. `MainWindow.show()` otwarte okno tylko podnosi.
- **Wiersze listy**: przyciski (`$`, ▶, kosz) przejmują kliknięcie, `TapHandler` wiersza dostaje resztę (okno edycji).
- **`top`, `left` (i inne nazwy kotwic) są właściwościami `Item`** (`FINAL`) — własna właściwość o tej nazwie nie ładuje
  pliku QML
  („Cannot override FINAL property”); skala wykresu nazywa się `scaleTop`.
- **Delegat przysłania nazwy**: `required property var grid` w delegacie i `grid: grid` przy nim — prawa strona to
  już właściwość delegata (pusta), nie `id` z zewnątrz; nazwy muszą się różnić (`canvas: grid`, kalendarz 0.10.5).
- **Wykresy bez QtCharts** (podsumowania, 0.10.3): słupki to prostokąty (`topLeftRadius`/`topRightRadius`
  zaokrąglają tylko górę), pierścień to `Shape` z `ShapePath` i
  [`PathAngleArc`](https://doc.qt.io/qt-6/qml-qtquick-pathanglearc.html) (kąty od godziny 3, zgodnie z ruchem
  wskazówek), linia normy — `ShapePath.DashLine`. Moduł `QtQuick.Shapes` jest w PySide6 i w runtime KDE.
- **Zamykanie**: okno QML ma rodzica `MainBridge`, a `MainWindow.dispose()` usuwa okno i silnik od razu
  (`DeferredDelete`) — inaczej przy wyjściu QML zgłasza „app is null”.

## Gdzie w kodzie

Wszystko, co importuje PySide6, leży w [src/dk_tracker/ui/](../../src/dk_tracker/ui/) (test architektury
pilnuje, by
`core/` i `desktop/` nie importowały Qt):

- [app.py](../../src/dk_tracker/ui/app.py) — `Controller`: wątki, odświeżanie, akcje, powiadomienia, ustawienia,
  autostart.
- [main.py](../../src/dk_tracker/ui/main.py) — start: `--hidden`, jedna instancja (`QLocalServer`), logi,
  `QTranslator`
  dla `qtbase`, czekanie na tackę.
- [state.py](../../src/dk_tracker/ui/state.py) — `AppState`: ostatni Snapshot, ustawienia, język; jeden sygnał
  `changed`.
- [worker.py](../../src/dk_tracker/ui/worker.py) — `Worker`: jeden wątek, wynik wraca do wątku GUI sygnałem w
  kolejce.
- [tray.py](../../src/dk_tracker/ui/tray.py) — `QSystemTrayIcon` i menu.
- [popup.py](../../src/dk_tracker/ui/popup.py), [form.py](../../src/dk_tracker/ui/form.py),
  [recent.py](../../src/dk_tracker/ui/recent.py) — okno szybkiej obsługi.
- [main_window/](../../src/dk_tracker/ui/main_window/) — okno główne: `window.py` (silnik QML, ikony
  `image://glyph/…`), `bridge.py` (`MainBridge` jako `app` w kontekście QML), `models.py`,
  `settings_form.py` (ustawienia jako strona okna), `summary_page.py` (podsumowania jako `app.summaryPage`),
  widoki w `qml/`.
- [placement.py](../../src/dk_tracker/ui/placement.py) — layer-shell / bez ramki / zwykłe okno.
- [desktop_bridge.py](../../src/dk_tracker/ui/desktop_bridge.py) — usługi D-Bus w wątku, `ClickListener` jako
  `QThread`.
- [theme.py](../../src/dk_tracker/ui/theme.py), [icons.py](../../src/dk_tracker/ui/icons.py) — palety wtyczki
  (motyw z
  `QStyleHints.colorScheme()`), ikony rysowane `QPainter` / `QSvgRenderer`.
- Testy: [tests/ui/](../../tests/ui/) — pytest-qt na platformie `offscreen`.

## Sprawdzone w prototypie 0004 (2026-09-25 20:39)

- `QSystemTrayIcon` na Plasmie 6.7.5 Wayland: `isSystemTrayAvailable()=True`, `platformName()="wayland"`,
  lewy klik = `Trigger`, prawy klik obsługuje host (menu z `setContextMenu` eksportowane przez dbusmenu).
- Okno `Qt.Tool | FramelessWindowHint`: KWin stawia je na środku; `WindowDeactivate` po kliknięciu obok działa.
- `layer-shell-qt` z PySide: bez wiązań, przez `ctypes` + `setProperty` — [layer-shell-qt](layer-shell-qt.md).
- Budowa Flatpaka z `io.qt.PySide.BaseApp` na Fedorze 44 wymagała kontenera —
  [ADR-0006](../decyzje/0006-budowanie-flatpaka-w-kontenerze.md).
  Alternatywa: PySide6 z PyPI (`pyside6-essentials` + `shiboken6`, 80 MB) — działa, ale z własnym Qt (wtedy bez
  `layer-shell-qt`; od [ADR-0008](../decyzje/0008-qt-w-paczce-flatpak.md) z nim).

## Dokumentacja

- [Qt for Python (PySide6)](https://doc.qt.io/qtforpython-6/)
- [PySide6 — QSystemTrayIcon](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QSystemTrayIcon.html)
- [Qt 6 — QSystemTrayIcon (uwagi o platformach)](https://doc.qt.io/qt-6/qsystemtrayicon.html)
- [Wayland and Qt](https://doc.qt.io/qt-6/wayland-and-qt.html)
- [Flathub: io.qt.PySide.BaseApp](https://github.com/flathub/io.qt.PySide.BaseApp) (do 0.10.19)
- [PyPI: pyside6-essentials](https://pypi.org/project/PySide6-Essentials/)
- [Oficjalne binaria Qt (repozytorium instalatora online)](https://download.qt.io/online/qtsdkrepository/linux_x64/desktop/)
- [pytest-qt](https://pytest-qt.readthedocs.io/)

## Powiązane

- [ADR-0002](../decyzje/0002-stos-python-pyside6.md)
- [StatusNotifierItem](statusnotifieritem.md)
- [Flatpak](flatpak.md)
