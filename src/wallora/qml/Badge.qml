import QtQuick

// Small pill: "4K", "Scene", "Video", "Web", "NEW", "CURRENT" (kind doubles as translation key)
Rectangle {
    id: root
    property string kind: "Scene"
    readonly property color foreground: kind === "4K" ? Theme.warnText : kind === "Video" ? Theme.videoText
                                      : kind === "NEW" ? Theme.newText : kind === "CURRENT" ? Theme.text : Theme.sceneText
    implicitHeight: 26
    implicitWidth: content.implicitWidth + 20
    radius: height / 2
    color: kind === "4K" ? Theme.warnBackground : kind === "Video" ? Theme.videoBackground
         : kind === "NEW" ? Theme.newBackground : kind === "CURRENT" ? Theme.accent : Theme.sceneBackground
    border.width: 1
    border.color: kind === "4K" ? Theme.warnBorder : kind === "CURRENT" ? Theme.accentLight : Qt.darker(foreground, 1.6)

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
