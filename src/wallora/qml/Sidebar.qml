import QtQuick

// Left column, text only: navigation, the screens to choose from, and the Workshop link
Rectangle {
    id: root
    property var previewItem: null   // wallpaper currently previewed live (shown on the active screen)
    property int tab: 0
    signal tabChosen(int index)

    color: Theme.panel

    function find(id) { return app.wallpapers.find(w => w.id === id) || null }

    // Hairline divider on the right edge
    Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Theme.border }

    Column {
        id: nav
        anchors.top: parent.top
        anchors.topMargin: 28
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 32
        anchors.rightMargin: 24
        spacing: 14

        Repeater {
            model: [[app.t["Wallpapers"], 0], [app.t["Settings"], 1]]
            delegate: Text {
                id: navItem
                required property var modelData
                readonly property bool active: root.tab === modelData[1]
                text: modelData[0]
                font.pixelSize: 20
                font.weight: active ? Font.DemiBold : Font.Normal
                color: active ? Theme.text : navMouse.containsMouse ? Theme.textSoft : Theme.muted
                Clickable { label: navItem.modelData[0];
                    id: navMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.tabChosen(navItem.modelData[1])
                }
            }
        }
    }

    Column {
        id: screens
        anchors.top: nav.bottom
        anchors.topMargin: 48
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 32
        anchors.rightMargin: 24
        spacing: 22

        Repeater {
            model: app.monitors
            delegate: Item {
                id: screen
                required property var modelData
                readonly property bool selected: app.monitor === modelData.name
                readonly property bool live: selected && app.previewActive
                readonly property var item: live && root.previewItem ? root.previewItem
                                                                     : root.find(app.currentByMonitor[modelData.name] || "")
                width: screens.width
                height: 56

                Thumbnail {
                    id: thumb
                    width: 72; height: 44
                    radius: Theme.radiusS
                    source: screen.item ? screen.item.preview : ""
                    cornerColor: Theme.panel
                }
                Column {
                    anchors.left: thumb.right
                    anchors.leftMargin: 14
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 3
                    Row {
                        spacing: 10
                        Text {
                            text: screen.modelData.label
                            color: screen.selected ? Theme.text : Theme.textSoft
                            font.pixelSize: 16
                            font.weight: screen.selected ? Font.DemiBold : Font.Normal
                        }
                        Text {
                            visible: screen.live
                            text: app.t["LIVE"]
                            color: Theme.live
                            font.pixelSize: 13
                            font.weight: Font.Bold
                        }
                    }
                    Text {
                        width: parent.width
                        elide: Text.ElideRight
                        textFormat: Text.PlainText
                        text: screen.item ? screen.item.title : ""
                        color: Theme.muted
                        font.pixelSize: 14
                    }
                }
                Clickable { label: screen.modelData.label;
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: app.monitor = screen.modelData.name
                }
            }
        }
    }

    Column {
        anchors.bottom: versionText.top
        anchors.bottomMargin: 14
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 32
        anchors.rightMargin: 24
        spacing: 4

        Text {
            text: app.t["Get more wallpapers"]
            color: workshopMouse.containsMouse ? Theme.text : Theme.accentLight
            font.pixelSize: 17
            font.underline: workshopMouse.containsMouse
            Clickable { label: app.t["Get more wallpapers"];
                id: workshopMouse
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                onClicked: app.openWorkshop()
            }
        }
        Text {
            width: parent.width
            elide: Text.ElideRight
            text: app.t["Subscribe in the Steam Workshop"]
            color: Theme.muted
            font.pixelSize: 14
        }
    }

    // Which build is running: a test build from git shows the commit (e.g. 0.4.1-3-g81bb072)
    Text {
        id: versionText
        anchors.left: parent.left
        anchors.leftMargin: 32
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 12
        text: "v" + app.version
        color: Theme.muted
        font.pixelSize: 12
    }
}
