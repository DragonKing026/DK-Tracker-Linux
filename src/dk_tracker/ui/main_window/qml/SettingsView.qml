// Settings as a page of the main window: the Kimai address and token, language, description rule,
// the long-timer reminder, notifications, autostart and the tray. The same form layout as the edit
// window. The logic is in Python (`app.settingsForm`); the fields take its values when it loads them.
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ScrollView {
    id: page
    objectName: "settingsView"
    readonly property var form: app.settingsForm.form
    readonly property int labelWidth: 230  // the settings' labels are longer than the edit window's
    contentWidth: availableWidth
    clip: true
    background: Rectangle { color: app.palette.bg }
    ScrollBar.vertical: Scroller {
        parent: page
        x: page.width - width
        height: page.availableHeight
    }

    function fill() {
        url.text = form.url
        token.text = ""
        language.currentIndex = Math.max(0, language.indexOfValue(form.language))
        theme.currentIndex = Math.max(0, theme.indexOfValue(form.theme))
        minDescription.value = form.minDescription
        longTimer.value = Math.round(form.longTimer * 10)
        dailyNorm.value = Math.round(form.dailyNorm * 10)
        holidayCountry.currentIndex = Math.max(0, holidayCountry.indexOfValue(form.holidayCountry))
        notifyConnection.checked = form.notifyConnection
        notifyMenu.checked = form.notifyMenu
        autostart.checked = form.autostart
        showTray.checked = form.showTray
    }
    function values() {
        return {
            url: url.text, language: language.currentValue, theme: theme.currentValue, minDescription: minDescription.value,
            longTimer: longTimer.value / 10, dailyNorm: dailyNorm.value / 10, holidayCountry: holidayCountry.currentValue,
            notifyConnection: notifyConnection.checked,
            notifyMenu: notifyMenu.checked, autostart: autostart.checked, showTray: showTray.checked
        }
    }
    Component.onCompleted: fill()
    Connections {
        target: app.settingsForm
        function onLoaded() { page.fill() }
    }

    ColumnLayout {
        width: Math.min(page.availableWidth - 48, 680)
        x: 24
        spacing: 12

        PlainLabel {
            Layout.topMargin: 20
            text: app.texts.optTitle || ""
            font.pixelSize: 20
            font.weight: Font.Bold
            color: app.palette.fg
        }
        PlainLabel {
            objectName: "settingsNotConfigured"
            visible: !app.view.configured
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            text: app.texts.notConfigured || ""
            color: app.palette.muted
        }

        component Hint: PlainLabel {
            Layout.fillWidth: true
            Layout.leftMargin: page.labelWidth + 12  // under the field, past the label column
            Layout.topMargin: -6
            wrapMode: Text.Wrap
            font.pixelSize: 12
            color: app.palette.muted
        }

        FormRow {
            labelWidth: page.labelWidth
            label: app.texts.optUrl || ""
            Field {
                id: url
                objectName: "settingsUrl"
                Layout.fillWidth: true
                placeholderText: app.texts.optUrlHint || ""
                onTextEdited: app.settingsForm.urlEdited(text)
            }
        }
        FormRow {
            labelWidth: page.labelWidth
            label: app.texts.optToken || ""
            Field {
                id: token
                objectName: "settingsToken"
                Layout.fillWidth: true
                echoMode: TextInput.Password
                placeholderText: ""  // the hint under the field says where to get one
                // A stored token shows as a fixed mask — never the token, never its length (the
                // token does not come back from the wallet). Typing a new one replaces it.
                Row {
                    objectName: "settingsTokenMask"
                    visible: page.form.hasToken && token.text === "" && !token.activeFocus
                    anchors.left: parent.left
                    anchors.leftMargin: token.leftPadding
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 10
                    PlainLabel { text: "••••••••••••••••"; color: app.palette.fg }
                    PlainLabel { text: app.texts.optTokenStored || ""; color: app.palette.muted; font.pixelSize: 12 }
                }
            }
        }
        Hint { text: app.texts.optTokenHint || "" }
        FormRow {
            labelWidth: page.labelWidth
            label: app.texts.optLang || ""
            Combo {
                id: language
                objectName: "settingsLanguage"
                Layout.preferredWidth: 240
                model: page.form.languages
                textRole: "label"
                valueRole: "code"
            }
            Item { Layout.fillWidth: true }
        }
        FormRow {
            labelWidth: page.labelWidth
            label: app.texts.optTheme || ""
            Combo {
                id: theme
                objectName: "settingsTheme"
                Layout.preferredWidth: 240
                model: page.form.themes
                textRole: "label"
                valueRole: "code"
            }
            Item { Layout.fillWidth: true }
        }
        FormRow {
            labelWidth: page.labelWidth
            label: app.texts.optMinDesc || ""
            Spin {
                id: minDescription
                objectName: "settingsMinDescription"
                from: 0
                to: 200
            }
            Item { Layout.fillWidth: true }
        }
        Hint { text: app.texts.optMinDescHint || "" }
        FormRow {
            labelWidth: page.labelWidth
            label: app.texts.optLongTimer || ""
            Spin {  // tenths of an hour: 0.0–24.0 in steps of 0.5
                id: longTimer
                objectName: "settingsLongTimer"
                from: 0
                to: 240
                stepSize: 5
                textFromValue: function (value, locale) { return Number(value / 10).toLocaleString(locale, "f", 1) }
                valueFromText: function (text, locale) { return Math.round(Number.fromLocaleString(locale, text) * 10) }
            }
            Item { Layout.fillWidth: true }
        }
        Hint { text: app.texts.optLongTimerHint || "" }
        FormRow {
            labelWidth: page.labelWidth
            label: app.texts.optDailyNorm || ""
            Spin {  // tenths of an hour, as the long timer
                id: dailyNorm
                objectName: "settingsDailyNorm"
                from: 0
                to: 240
                stepSize: 5
                textFromValue: function (value, locale) { return Number(value / 10).toLocaleString(locale, "f", 1) }
                valueFromText: function (text, locale) { return Math.round(Number.fromLocaleString(locale, text) * 10) }
            }
            Item { Layout.fillWidth: true }
        }
        Hint { text: app.texts.optDailyNormHint || "" }
        FormRow {
            labelWidth: page.labelWidth
            label: app.texts.optHolidays || ""
            Combo {
                id: holidayCountry
                objectName: "settingsHolidayCountry"
                Layout.preferredWidth: 280
                model: page.form.holidayCountries
                textRole: "label"
                valueRole: "code"
            }
            IconButton {
                objectName: "settingsHolidaySync"
                glyph: "sync"
                tip: app.texts.optHolidaysSync || ""
                // The saved country only: a country just picked is fetched by "Save" (its change is the trigger).
                enabled: !page.form.holidayBusy && page.form.holidayCountry !== ""
                         && holidayCountry.currentValue === page.form.holidayCountry
                onClicked: app.settingsForm.syncHolidays()
            }
            Item { Layout.fillWidth: true }
        }
        Hint { text: app.texts.optHolidaysHint || "" }
        Hint {
            objectName: "settingsHolidayStatus"
            visible: page.form.holidayStatus !== ""
            text: page.form.holidayStatus
            color: page.form.holidayOk ? app.palette.muted : app.palette.danger
        }

        ColumnLayout {
            Layout.leftMargin: page.labelWidth + 12
            Layout.topMargin: 4
            spacing: 6
            Check { id: notifyConnection; objectName: "settingsNotifyConnection"; text: app.texts.optNotifyConnection || "" }
            Check { id: notifyMenu; objectName: "settingsNotifyMenu"; text: app.texts.optNotifyMenu || "" }
            Check { id: autostart; objectName: "settingsAutostart"; text: app.texts.optAutostart || "" }
            Check { id: showTray; objectName: "settingsShowTray"; text: app.texts.optShowTray || "" }
        }

        PlainLabel {
            objectName: "settingsWarning"
            visible: page.form.warning !== ""
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            text: page.form.warning
            color: app.palette.danger
        }
        PlainLabel {
            objectName: "settingsStatus"
            visible: page.form.status !== ""
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            text: page.form.status
            color: page.form.okStatus ? app.palette.start : app.palette.danger
        }

        Rectangle { Layout.fillWidth: true; Layout.topMargin: 4; implicitHeight: 1; color: app.palette.divider }

        RowLayout {
            spacing: 8
            Btn {
                objectName: "settingsTest"
                text: app.texts.optTest || ""
                enabled: !page.form.busy
                onClicked: app.settingsForm.test(url.text, token.text)
            }
            Item { Layout.fillWidth: true }
            Btn {
                objectName: "settingsSave"
                variant: "primary"
                text: app.texts.optSave || ""
                enabled: !page.form.busy
                onClicked: app.settingsForm.save(page.values(), token.text)
            }
        }

        // About (0.10.4): what this is, which version, the licence and where it lives.
        Card {
            objectName: "settingsAbout"
            Layout.fillWidth: true
            Layout.bottomMargin: 24
            implicitHeight: about.implicitHeight + 32
            RowLayout {
                id: about
                x: 16
                y: 16
                width: parent.width - 32
                spacing: 16
                Image {
                    Layout.alignment: Qt.AlignTop
                    source: "image://icons/mark/" + app.palette.fg.toString().slice(1, 7)
                    sourceSize.width: 48
                    sourceSize.height: 48
                    Layout.preferredWidth: 48
                    Layout.preferredHeight: 48
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 4
                    PlainLabel {
                        text: app.texts.optAbout || ""
                        font.pixelSize: 12
                        color: app.palette.muted
                    }
                    RowLayout {
                        spacing: 10
                        PlainLabel {
                            text: app.texts.appName || "DK Tracker"
                            font.pixelSize: 17
                            font.weight: Font.Bold
                            color: app.palette.fg
                        }
                        PlainLabel {
                            objectName: "settingsVersion"
                            Layout.alignment: Qt.AlignBaseline
                            text: (app.texts.optVersion || "{version}").replace("{version}", page.form.version)
                            color: app.palette.muted
                        }
                    }
                    PlainLabel {
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                        text: app.texts.optAboutText || ""
                        color: app.palette.fg
                    }
                    PlainLabel {
                        Layout.fillWidth: true
                        wrapMode: Text.Wrap
                        text: app.texts.optLicense || ""
                        font.pixelSize: 12
                        color: app.palette.muted
                    }
                    Btn {
                        objectName: "settingsHomepage"
                        Layout.topMargin: 6
                        variant: "flat"
                        leftPadding: 0
                        glyph: "external"
                        text: app.texts.optHomepage || ""
                        onClicked: Qt.openUrlExternally(page.form.homepage)
                    }
                }
            }
        }
    }
}
