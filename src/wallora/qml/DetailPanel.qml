import QtQuick
import QtQuick.Controls

// Right column: large preview, title, details, actions
Item {
    id: root
    property var item: null
    property bool live: false
    property string monitorLabel
    signal deleteClicked()

    Column {
        anchors.fill: parent
        spacing: 0
        visible: root.item !== null

        Item {
            width: parent.width
            height: width * 0.52
            Thumbnail {
                anchors.fill: parent
                radius: Theme.radiusM
                source: root.item ? root.item.preview : ""
                cornerColor: Theme.panel
            }
            Rectangle {
                anchors.fill: parent
                anchors.margins: root.live ? -3 : -1
                radius: root.live ? Theme.radiusM + 3 : Theme.radiusM + 1
                color: "transparent"
                border.width: root.live ? 3 : 1
                border.color: root.live ? Theme.live : Theme.border
            }
            LiveBadge {
                visible: root.live
                large: true
                text: app.t["LIVE ON %1"].arg(root.monitorLabel).toUpperCase()
                anchors.top: parent.top
                anchors.left: parent.left
                anchors.margins: 14
            }
            Badge {
                visible: root.item !== null && root.item.isNew
                kind: "NEW"
                anchors.top: parent.top
                anchors.right: parent.right
                anchors.margins: 14
            }
        }

        Item { width: 1; height: 22 }
        Text {
            width: parent.width
            text: root.item ? root.item.title : ""
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: 29
            font.weight: Font.Bold
            elide: Text.ElideRight
        }
        Item { width: 1; height: 22 }

        Repeater {
            // Length only for videos; at most one note (renderer errors before the puppet hint)
            model: {
                const e = root.item
                if (!e) return []
                const rows = [["image", app.t["Type:"], ""], ["monitor", app.t["Resolution:"], e.resolution]]
                if (e.type === "Video") rows.push(["clock", app.t["Length:"], e.lengthText])
                rows.push(["file", app.t["Size:"], e.sizeText])
                if (app.problems[e.id] !== undefined) rows.push(["problem", app.t["Note:"], app.t["May look wrong on Linux"]])
                else if (e.puppet) rows.push(["warning", app.t["Note:"], app.t["Character may look distorted on Linux"]])
                return rows
            }
            delegate: Item {
                id: row
                required property var modelData
                required property int index
                readonly property bool problem: modelData[0] === "problem"
                readonly property bool warning: modelData[0] === "warning" || problem
                width: root.width
                height: 39
                SvgIcon { y: 6; name: row.warning ? "warning" : row.modelData[0]; size: 24; color: row.warning ? Theme.warnText : Theme.textSoft }
                Text { x: 42; y: 6; text: row.modelData[1]; color: row.warning ? Theme.warnText : Theme.textSoft; font.pixelSize: 18 }
                Badge { x: 158; y: 2; visible: row.index === 0; kind: root.item ? root.item.type : "Scene" }
                Text {
                    x: 158; y: 6
                    width: root.width - 158 - (row.problem ? reportLink.width + 12 : 0)
                    visible: row.index > 0
                    elide: Text.ElideRight
                    color: row.warning ? Theme.warnSoft : Theme.text
                    font.pixelSize: 18
                    text: row.modelData[2]
                }
                MouseArea {
                    id: noteMouse
                    anchors.fill: parent
                    visible: row.warning
                    hoverEnabled: true
                }
                ToolTip.visible: row.warning && noteMouse.containsMouse
                ToolTip.delay: 300
                ToolTip.text: row.problem
                    ? app.t["The renderer reported errors for this wallpaper during the preview.\nReport it so it can be fixed."]
                    : app.t["Wallpaper Engine moves this character with an animated skeleton.\nThe official linux-wallpaperengine can't do that yet – with wallora-renderer it appears animated."]
                Text {
                    id: reportLink
                    visible: row.problem
                    anchors.right: parent.right
                    y: 6
                    text: app.t["Report problem"] + " ›"
                    color: Theme.accentLight
                    font.pixelSize: 18
                    font.underline: reportMouse.containsMouse
                    MouseArea {
                        id: reportMouse
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: app.reportProblem(root.item.id)
                    }
                }
            }
        }

        Item { width: 1; height: 18 }
        Rectangle { width: parent.width; height: 1; color: Theme.border }
        Item { width: 1; height: 18 }

        Row {
            spacing: 14
            ActionButton {
                readonly property bool favorite: root.item !== null && app.favorites.indexOf(root.item.id) >= 0
                text: favorite ? app.t["Favorite ✓"] : app.t["Favorite"]
                icon: favorite ? "heart-filled" : "heart"
                width: (root.width - 28) / 3
                fontSize: 17
                onClicked: app.toggleFavorite(root.item.id)
            }
            ActionButton {
                text: app.t["Workshop"]
                icon: "external"
                width: (root.width - 28) / 3
                fontSize: 17
                onClicked: app.openWorkshopPage(root.item.id)
            }
            ActionButton {
                text: app.t["Delete"]
                icon: "trash"
                danger: true
                width: (root.width - 28) / 3
                fontSize: 17
                onClicked: root.deleteClicked()
            }
        }
    }

    Text {
        anchors.centerIn: parent
        visible: root.item === null
        text: app.t["Click a wallpaper – it plays on your desktop right away"]
        color: Theme.muted
        font.pixelSize: 18
    }
}
