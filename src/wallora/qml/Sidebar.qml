import QtQuick
import QtQuick.Effects

// Left column: the screens (which one am I choosing for?) and "Get more wallpapers" at the bottom
Item {
    id: root
    property var previewItem: null   // wallpaper currently previewed live (shown on the active screen's card)

    function find(id) { return app.wallpapers.find(w => w.id === id) || null }

    component SectionTitle: Text {
        color: Theme.muted
        font.pixelSize: 14
        font.weight: Font.DemiBold
        font.letterSpacing: 1.2
    }

    Column {
        id: screens
        anchors.top: parent.top
        anchors.topMargin: 14
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 18
        anchors.rightMargin: 14
        spacing: 12

        SectionTitle { text: app.t["SCREENS"] }

        Repeater {
            model: app.monitors
            delegate: Item {
                id: card
                required property var modelData
                readonly property bool selected: app.monitor === modelData.name
                readonly property bool live: selected && app.previewActive
                readonly property var item: live && root.previewItem ? root.previewItem
                                                                     : root.find(app.currentByMonitor[modelData.name] || "")
                width: screens.width
                height: 172

                RectangularShadow {
                    anchors.fill: cardBackground; visible: card.selected; radius: cardBackground.radius; blur: 22
                    color: card.live ? Qt.rgba(1, 0.3, 0.5, 0.45) : Qt.rgba(0.5, 0.38, 1, 0.5)
                }
                Rectangle {
                    id: cardBackground
                    anchors.fill: parent
                    radius: 14
                    color: card.selected ? "#231c52" : cardMouse.containsMouse ? Theme.cardHover : Theme.card
                    border.width: card.selected ? 2 : 1
                    border.color: card.live ? Theme.live : card.selected ? Theme.accentLight : Theme.border
                }
                Thumbnail {
                    id: thumbnail
                    x: 10; y: 10
                    width: parent.width - 20
                    height: 108
                    radius: 9
                    source: card.item ? card.item.preview : ""
                    cornerColor: cardBackground.color
                }
                LiveBadge {
                    visible: card.live
                    anchors.left: thumbnail.left
                    anchors.top: thumbnail.top
                    anchors.margins: 8
                }
                Text {
                    x: 12; y: 126
                    width: parent.width - 24
                    text: card.modelData.label
                    color: Theme.text
                    font.pixelSize: 17
                    font.weight: card.selected ? Font.DemiBold : Font.Normal
                    elide: Text.ElideRight
                }
                Text {
                    x: 12; y: 148
                    width: parent.width - 24
                    text: card.modelData.width + " × " + card.modelData.height
                          + (card.item ? "  ·  " + card.item.title : "")
                    textFormat: Text.PlainText
                    color: Theme.muted
                    font.pixelSize: 13
                    elide: Text.ElideRight
                }
                MouseArea {
                    id: cardMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: app.monitor = card.modelData.name
                }
            }
        }
    }

    Item {
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 18
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: 18
        anchors.rightMargin: 14
        height: 64
        RectangularShadow { anchors.fill: workshopButton; radius: workshopButton.radius; blur: 16; color: Qt.rgba(0.55, 0.35, 1, 0.35) }
        Rectangle {
            id: workshopButton
            anchors.fill: parent
            radius: 12
            color: workshopMouse.containsMouse ? "#1f1940" : Theme.background
            border.width: 2
            border.color: Theme.accentLight
            Row {
                anchors.centerIn: parent
                spacing: 14
                SvgIcon { name: "upload"; size: 26; anchors.verticalCenter: parent.verticalCenter }
                Column {
                    anchors.verticalCenter: parent.verticalCenter
                    Text { text: app.t["Get more wallpapers"]; color: Theme.text; font.pixelSize: 18 }
                    Text { text: app.t["Subscribe in the Steam Workshop"]; color: Theme.muted; font.pixelSize: 13 }
                }
            }
            MouseArea { id: workshopMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        onClicked: app.openWorkshop() }
        }
    }
}
