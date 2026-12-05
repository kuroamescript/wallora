import QtQuick
import QtQuick.Controls

// Selected wallpaper as text: title, live state, facts and actions. The image is shown once, in the grid.
Item {
    id: root
    property var item: null
    property bool live: false
    property string monitorLabel
    property bool customizing: false   // the settings panel is open
    signal deleteClicked()
    signal customizeClicked()
    function focusCustomize() { customizeMouse.forceActiveFocus() }

    implicitHeight: column.height

    Column {
        id: column
        width: parent.width
        visible: root.item !== null

        Text {
            width: parent.width
            text: root.item ? root.item.title : ""
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: 40
            font.weight: Font.Bold
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }
        Text {
            visible: root.live
            topPadding: 10
            text: app.t["LIVE ON %1"].arg(root.monitorLabel)
            color: Theme.live
            font.pixelSize: 16
            font.weight: Font.Bold
        }
        Item { width: 1; height: 24 }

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
                    width: 170
                    text: row.modelData[0]
                    color: Theme.muted
                    font.pixelSize: 17
                }
                Text {
                    width: root.width - 186 - (reportLink.visible ? reportLink.width + 16 : 0)
                    text: row.modelData[1]
                    textFormat: Text.PlainText
                    wrapMode: Text.WordWrap
                    color: row.warning ? Theme.warnSoft : Theme.text
                    font.pixelSize: 17
                    ToolTip.visible: row.warning && noteMouse.containsMouse
                    ToolTip.delay: 300
                    ToolTip.text: row.problem
                        ? app.t["The renderer reported errors for this wallpaper during the preview.\nReport it so it can be fixed."]
                        : app.t["Wallpaper Engine moves this character with an animated skeleton.\nThe official linux-wallpaperengine can't do that yet – with wallora-renderer it appears animated."]
                    MouseArea {
                        id: noteMouse
                        anchors.fill: parent
                        visible: row.warning
                        hoverEnabled: true
                    }
                }
                Text {
                    id: reportLink
                    visible: row.problem
                    text: app.t["Report problem"] + " ›"
                    color: reportMouse.containsMouse ? Theme.text : Theme.accentLight
                    font.pixelSize: 17
                    font.underline: reportMouse.containsMouse
                    Clickable {
                        id: reportMouse
                        label: app.t["Report problem"]
                        anchors.fill: parent
                        onClicked: app.reportProblem(root.item.id)
                    }
                }
            }
        }

        Item { width: 1; height: 28 }

        // Actions as text
        Row {
            spacing: 32
            Text {
                readonly property bool favorite: root.item !== null && app.favorites.indexOf(root.item.id) >= 0
                text: favorite ? app.t["Favorite ✓"] : app.t["Favorite"]
                color: favMouse.containsMouse ? Theme.text : Theme.textSoft
                font.pixelSize: 18
                font.weight: Font.DemiBold
                font.underline: favMouse.containsMouse
                Clickable {
                    id: favMouse
                    label: app.t["Favorite"]
                    checkable: true
                    checked: parent.favorite
                    anchors.fill: parent
                    onClicked: app.toggleFavorite(root.item.id)
                }
            }
            // Only wallpapers that bring settings get it; while the panel is open it stays, to close it again
            Text {
                visible: root.customizing || (root.item !== null && root.item.customizable)
                text: app.t["Customize"]
                color: root.customizing || customizeMouse.containsMouse ? Theme.text : Theme.textSoft
                font.pixelSize: 18
                font.weight: Font.DemiBold
                font.underline: root.customizing || customizeMouse.containsMouse
                Clickable {
                    id: customizeMouse
                    label: app.t["Customize"]
                    checkable: true
                    checked: root.customizing
                    anchors.fill: parent
                    onClicked: root.customizeClicked()
                }
            }
            Text {
                text: app.t["Delete"]
                color: deleteMouse.containsMouse ? Theme.text : Theme.error
                font.pixelSize: 18
                font.weight: Font.DemiBold
                font.underline: deleteMouse.containsMouse
                Clickable {
                    id: deleteMouse
                    label: app.t["Delete"]
                    anchors.fill: parent
                    onClicked: root.deleteClicked()
                }
            }
        }
    }

    Text {
        anchors.left: parent.left
        anchors.top: parent.top
        visible: root.item === null
        text: app.t["Click a wallpaper – it plays on your desktop right away"]
        color: Theme.muted
        font.pixelSize: 18
    }
}
