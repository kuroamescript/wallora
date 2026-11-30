import QtQuick

// Status word as plain text. Colour only for real states (NEW, CURRENT, 4K); type labels stay grey.
Text {
    id: root
    property string kind: "Scene"
    text: app.t[kind] || kind
    color: kind === "NEW" ? Theme.newText
         : kind === "CURRENT" ? Theme.accentLight
         : kind === "4K" ? Theme.warnText : Theme.muted
    font.pixelSize: 14
    font.weight: Font.DemiBold
}
