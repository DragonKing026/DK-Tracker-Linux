// A tooltip for texts that come from a server: the attached ToolTip guesses the format, this one shows
// the text as it is written (PlainLabel). Tips with our own texts keep the attached one.
import QtQuick
import QtQuick.Controls

ToolTip {
    id: tip
    contentItem: PlainLabel {
        text: tip.text
        font: tip.font
        wrapMode: Text.Wrap
        color: tip.palette.toolTipText
    }
}
