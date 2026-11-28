import QtQuick
import QtQuick.Controls
import QtQuick.Effects

// Wallpaper list or grid in the middle column
Item {
    id: root
    property var items: []
    property bool grid: false
    property string selectedId
    property string currentId
    property string emptyText: app.t["No wallpapers found"]

    // renderer errors seen during a preview, or a puppet character the official renderer can't animate
    component WarningSign: Item {
        required property var item
        readonly property bool problem: app.problems[item.id] !== undefined
        visible: problem || item.puppet
        width: 26; height: 26
        SvgIcon { anchors.centerIn: parent; name: "warning"; size: 20; color: Theme.warnText }
        MouseArea { id: warningMouse; anchors.fill: parent; hoverEnabled: true }
        ToolTip.visible: warningMouse.containsMouse
        ToolTip.delay: 300
        ToolTip.text: problem ? app.t["May look wrong on Linux"] : app.t["Character may look distorted on Linux"]
    }

    component FavoriteToggle: Item {
        id: toggle
        required property var item
        readonly property bool favorite: app.favorites.indexOf(item.id) >= 0
        width: 40; height: 40
        SvgIcon {
            anchors.centerIn: parent
            size: 30
            name: toggle.favorite ? "heart-filled" : "heart"
            color: toggle.favorite ? "#ff6fa8" : "#cfcae8"
        }
        MouseArea {
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: app.toggleFavorite(toggle.item.id)
        }
    }

    component Card: Item {
        id: card
        required property var item
        readonly property bool selected: item.id === root.selectedId
        readonly property bool live: selected && app.previewActive
        readonly property color fill: selected ? "#2f2482" : cardMouse.containsMouse ? Theme.cardHover : Theme.card
        opacity: app.pendingDeletes.indexOf(item.id) >= 0 ? 0.4 : 1
        RectangularShadow {
            anchors.fill: cardBackground; visible: card.selected; radius: cardBackground.radius; blur: 24; spread: 1
            color: card.live ? Qt.rgba(1, 0.31, 0.55, 0.55) : Qt.rgba(0.5, 0.38, 1, 0.6)
        }
        Rectangle {
            id: cardBackground
            anchors.fill: parent
            radius: 12
            color: card.fill
            border.width: card.selected ? 2 : 1
            border.color: card.live ? Theme.live : card.selected ? Theme.accentLight : "#1f1a3d"
        }
        MouseArea {
            id: cardMouse
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: app.select(card.item.id)
        }
    }

    ListView {
        id: list
        anchors.fill: parent
        visible: !root.grid
        model: root.grid ? [] : root.items
        spacing: 8
        clip: true
        reuseItems: false   // reused rows kept showing the previous row's thumbnail
        rightMargin: 18
        ScrollBar.vertical: ScrollBar {
            policy: ScrollBar.AsNeeded
            contentItem: Rectangle { implicitWidth: 5; radius: 3; color: "#4a3fa0" }
        }
        delegate: Card {
            id: row
            required property var modelData
            item: modelData
            width: list.width - list.rightMargin
            height: 88
            Thumbnail {
                x: 10; y: 6
                width: 166; height: 76
                radius: 8
                source: row.item.preview
                cornerColor: row.fill
            }
            Column {
                x: 196
                anchors.verticalCenter: parent.verticalCenter
                spacing: 9
                Text {
                    text: row.item.title
                    textFormat: Text.PlainText
                    color: Theme.text
                    font.pixelSize: 19
                    elide: Text.ElideRight
                    width: list.width - 300
                }
                Row {
                    spacing: 10
                    LiveBadge { visible: row.live; anchors.verticalCenter: parent.verticalCenter }
                    Badge { visible: row.item.id === root.currentId; kind: "CURRENT" }
                    Badge { visible: row.item.isNew; kind: "NEW" }
                    WarningSign { item: row.item; anchors.verticalCenter: parent.verticalCenter }
                }
            }
            FavoriteToggle {
                item: row.item
                anchors.right: parent.right
                anchors.rightMargin: 16
                anchors.verticalCenter: parent.verticalCenter
            }
        }
    }

    GridView {
        id: gridView
        anchors.fill: parent
        visible: root.grid
        model: root.grid ? root.items : []
        clip: true
        reuseItems: false   // reused cells kept showing the previous cell's thumbnail
        cellWidth: Math.floor((width - 18) / 3)
        cellHeight: cellWidth * 0.62 + 64
        ScrollBar.vertical: ScrollBar {
            contentItem: Rectangle { implicitWidth: 5; radius: 3; color: "#4a3fa0" }
        }
        delegate: Item {
            id: cell
            required property var modelData
            width: gridView.cellWidth
            height: gridView.cellHeight
            Card {
                id: tile
                item: cell.modelData
                anchors.fill: parent
                anchors.margins: 6
                Thumbnail {
                    x: 8; y: 8
                    width: parent.width - 16
                    height: width * 0.56
                    radius: 8
                    source: tile.item.preview
                    cornerColor: tile.fill
                }
                Text {
                    x: 12
                    anchors.bottom: parent.bottom
                    anchors.bottomMargin: 30
                    width: parent.width - 60
                    text: tile.item.title
                    textFormat: Text.PlainText
                    color: Theme.text
                    font.pixelSize: 16
                    elide: Text.ElideRight
                }
                Row {
                    x: 12
                    anchors.bottom: parent.bottom
                    anchors.bottomMargin: 6
                    spacing: 6
                    LiveBadge { visible: tile.live; scale: 0.85; transformOrigin: Item.Left }
                    Badge { visible: tile.item.id === root.currentId; kind: "CURRENT"; scale: 0.85; transformOrigin: Item.Left }
                    Badge { visible: tile.item.isNew; kind: "NEW"; scale: 0.85; transformOrigin: Item.Left }
                    WarningSign { item: tile.item; anchors.verticalCenter: parent.verticalCenter }
                }
                FavoriteToggle {
                    item: tile.item
                    anchors.right: parent.right
                    anchors.bottom: parent.bottom
                    anchors.margins: 4
                }
            }
        }
    }

    Text {
        anchors.centerIn: parent
        visible: root.items.length === 0
        text: root.emptyText
        color: Theme.muted
        font.pixelSize: 18
    }
}
