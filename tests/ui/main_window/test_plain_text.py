"""Texts that come from Kimai or Nager.Date are shown as written: never read as markup, nothing fetched."""

import re
from dataclasses import replace
from datetime import date

import pytest
from PySide6.QtCore import QObject, QUrl
from PySide6.QtNetwork import QHostAddress, QTcpServer
from PySide6.QtQml import QQmlComponent, QQmlEngine

from dk_tracker.core.entry_list import build_rows
from dk_tracker.core.i18n import Translator
from dk_tracker.core.tracker import Snapshot
from dk_tracker.ui.main_window.bridge import MainBridge
from dk_tracker.ui.main_window.window import QML_DIR, MainWindow
from dk_tracker.ui.theme import MAIN_DARK

from ...core.fakes import NOW, FakeClient
from .test_window import WARSAW, entry, visual_child

PL = Translator("pl")


@pytest.fixture
def server(qapp):
    made = QTcpServer()
    assert made.listen(QHostAddress.SpecialAddress.LocalHost)
    yield made
    made.close()


def test_a_name_with_markup_is_text_and_causes_no_request(server, qtbot):
    markup = f"<img src='http://127.0.0.1:{server.serverPort()}/x'><b>a</b>"
    bridge = MainBridge()
    bridge.set_palette(MAIN_DARK)
    bridge.render(Snapshot(user=FakeClient().user), configured=True, t=PL, now=NOW, tz=WARSAW)
    row = entry(9, 1, description=markup, project_name=markup, activity_name=markup)
    bridge.set_projects([replace(p, name=markup) for p in FakeClient().projects_list])
    bridge.set_entries(build_rows([row], WARSAW, date(2026, 9, 25), 0, PL), WARSAW)
    window = MainWindow(bridge)
    window.show()
    try:
        content = window.window.contentItem()
        qtbot.waitUntil(lambda: visual_child(content, "rowDescription") is not None)
        assert visual_child(content, "rowDescription").property("text") == markup
        qtbot.wait(500)  # a fetch would reach the local server well within this time
        assert not server.hasPendingConnections()
    finally:
        window.dispose()


def test_every_text_of_the_window_is_plain():
    """A bare Text or Label guesses the format; PlainLabel does not."""
    for path in QML_DIR.glob("*.qml"):
        if path.name != "PlainLabel.qml":
            found = re.findall(r"^.*\b(?:Text|Label) \{.*$", path.read_text(encoding="utf-8"), re.M)
            assert not found, f"{path.name}: use PlainLabel instead of {found}"


def test_attached_tooltips_hold_only_our_own_texts():
    for path in QML_DIR.glob("*.qml"):
        for value in re.findall(r"ToolTip\.text: (.*)", path.read_text(encoding="utf-8")):
            assert "app.texts." in value or value == "tip", f"{path.name}: use PlainTip for {value}"


def test_a_holiday_tooltip_is_plain(server, qtbot):
    engine = QQmlEngine()
    component = QQmlComponent(engine)
    markup = f"<img src='http://127.0.0.1:{server.serverPort()}/x'>"
    source = (
        "import QtQuick\nimport QtQuick.Controls\n"
        "ApplicationWindow { visible: true\n"
        f'PlainTip {{ objectName: "tip"; visible: true; text: "{markup}" }} }}'
    )
    component.setData(source.encode(), QUrl.fromLocalFile(str(QML_DIR / "Test.qml")))
    made = component.create()
    assert made is not None, component.errorString()
    assert made.findChild(QObject, "tip").property("text") == markup
    qtbot.wait(500)
    assert not server.hasPendingConnections()
    made.deleteLater()
