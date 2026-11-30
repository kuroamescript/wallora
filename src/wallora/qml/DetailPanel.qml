import QtQuick
import QtQuick.Controls

// Selected wallpaper: preview left, facts and actions as text on the right. No card around it.
Item {
    id: root
    property var item: null
    property bool live: false
    property string monitorLabel
    signal deleteClicked()

    Thumbnail {
        id: preview
        height: root.height
        width: height * 16 / 9
        visible: root.item !== null
        radius: Theme.radiusM
        source: root.item ? root.item.preview : ""
        cornerColor: Theme.background
    }
    // Ring around the preview only while it plays on the desktop
    Rectangle {
        visible: root.live
        x: preview.x - 3
        y: preview.y - 3
        width: preview.width + 6
        height: preview.height + 6
        radius: Theme.radiusM + 3
        color: "transparent"
        border.width: 2
        border.color: Theme.accent
    }

    Item {
        id: info
        x: preview.width + 40
        width: root.width - x
        height: root.height
        visible: root.item !== null

        Text {
            id: title
            width: parent.width
            text: root.item ? root.item.title : ""
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: 34
            font.weight: Font.Bold
            elide: Text.ElideRight
        }
        Text {
            id: status
            anchors.top: title.bottom
            anchors.topMargin: 10
            visible: root.live
            text: app.t["LIVE ON %1"].arg(root.monitorLabel)
            color: Theme.live
            font.pixelSize: 16
            font.weight: Font.Bold
        }

        Column {
            id: facts
            anchors.top: status.visible ? status.bottom : title.bottom
            anchors.topMargin: 22
            width: parent.width
            spacing: 8
            Repeater {
                model: {
                    const e = root.item
                    if (!e) return []
                    const rows = [[app.t["Type:"], app.t[e.type] || e.type, ""],
                                  [app.t["Resolution:"], e.resolution, ""]]
                    if (e.type === "Video") rows.push([app.t["Length:"], e.lengthText, ""])
                    rows.push([app.t["Size:"], e.sizeText, ""])
                    if (app.problems[e.id] !== undefined) rows.push([app.t["Note:"], app.t["May look wrong on Linux"], "problem"])
                    else if (e.puppet) rows.push([app.t["Note:"], app.t["Character may look distorted on Linux"], "warning"])
                    return rows
                }
                delegate: Row {
                    id: row
                    required property var modelData
                    readonly property bool problem: modelData[2] === "problem"
                    readonly property bool warning: modelData[2] !== ""
                    spacing: 16
                    Text {
                        width: 150
                        text: row.modelData[0]
                        color: Theme.muted
                        font.pixelSize: 17
                    }
                    Text {
                        width: info.width - 166 - (reportLink.visible ? reportLink.width + 16 : 0)
                        text: row.modelData[1]
                        textFormat: Text.PlainText
                        wrapMode: Text.WordWrap
                        color: row.warning ? Theme.warnSoft : Theme.text
                        font.pixelSize: 17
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
                    }
                    Text {
                        id: reportLink
                        visible: row.problem
                        text: app.t["Report problem"] + " ›"
                        color: Theme.accentLight
                        font.pixelSize: 17
                        font.underline: reportMouse.containsMouse
                        Clickable { label: app.t["Report problem"];
                            id: reportMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: app.reportProblem(root.item.id)
                        }
                    }
                }
            }
        }

        // Actions as text, not boxes
        Row {
            anchors.bottom: parent.bottom
            spacing: 32
            Text {
                readonly property bool favorite: root.item !== null && app.favorites.indexOf(root.item.id) >= 0
                text: favorite ? app.t["Favorite ✓"] : app.t["Favorite"]
                color: favMouse.containsMouse ? Theme.text : Theme.textSoft
                font.pixelSize: 18
                font.weight: Font.DemiBold
                font.underline: favMouse.containsMouse
                Clickable { label: app.t["Favorite"];
                    id: favMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: app.toggleFavorite(root.item.id)
                }
            }
            Text {
                text: app.t["Workshop"]
                color: workshopMouse.containsMouse ? Theme.text : Theme.textSoft
                font.pixelSize: 18
                font.weight: Font.DemiBold
                font.underline: workshopMouse.containsMouse
                Clickable { label: app.t["Workshop"];
                    id: workshopMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: app.openWorkshopPage(root.item.id)
                }
            }
            Text {
                text: app.t["Delete"]
                color: Theme.error
                font.pixelSize: 18
                font.weight: Font.DemiBold
                font.underline: deleteMouse.containsMouse
                Clickable { label: app.t["Delete"];
                    id: deleteMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.deleteClicked()
                }
            }
        }
    }

    Text {
        anchors.verticalCenter: parent.verticalCenter
        visible: root.item === null
        text: app.t["Click a wallpaper – it plays on your desktop right away"]
        color: Theme.muted
        font.pixelSize: 18
    }
}
