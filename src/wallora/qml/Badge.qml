import QtQuick

// Small tag: "NEW", "CURRENT", "4K", or a neutral type label ("Scene", "Video", "Web").
// Colour is reserved for real states; plain type labels stay neutral.
Rectangle {
    id: root
    property string kind: "Scene"
    readonly property color foreground: kind === "4K" ? Theme.warnText
                                      : kind === "NEW" ? Theme.newText
                                      : kind === "CURRENT" ? Theme.accentText : Theme.textSoft
    implicitHeight: 26
    implicitWidth: content.implicitWidth + 20
    radius: Theme.radiusS
    color: kind === "4K" ? Theme.warnBackground : kind === "NEW" ? Theme.newBackground
         : kind === "CURRENT" ? Theme.accent : Theme.card
    border.width: 1
    border.color: kind === "4K" ? Theme.warnBorder : kind === "CURRENT" ? Theme.accentLight : Theme.border

    Row {
        id: content
        anchors.centerIn: parent
        spacing: 5
        SvgIcon {
            visible: root.kind === "CURRENT" || root.kind === "Video"
            name: root.kind === "CURRENT" ? "check" : "play"
            size: 13
            color: root.foreground
            anchors.verticalCenter: parent.verticalCenter
        }
        Text {
            text: app.t[root.kind] || root.kind
            color: root.foreground
            font.pixelSize: 15
            font.weight: Font.DemiBold
            anchors.verticalCenter: parent.verticalCenter
        }
    }
}
