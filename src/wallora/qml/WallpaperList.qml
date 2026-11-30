import QtQuick
import QtQuick.Controls

// Wallpapers as a list, or as a tile grid with rhythm: rows alternate a large+small pair with a row of three
Item {
    id: root
    property var items: []
    property bool grid: false
    property string selectedId
    property string currentId
    property string emptyText: app.t["No wallpapers found"]

    // Tiles keep the preview's native size: the Workshop previews are small, so wider tiles would blur
    readonly property int columns: Math.max(3, Math.round(width / 280))

    // Favorite as a word, not an icon
    component FavoriteToggle: Item {
        id: toggle
        required property var item
        readonly property bool favorite: app.favorites.indexOf(item.id) >= 0
        width: favoriteText.implicitWidth
        height: favoriteText.implicitHeight
        Text {
            id: favoriteText
            text: toggle.favorite ? app.t["Favorite ✓"] : app.t["Favorite"]
            color: toggle.favorite || favoriteClick.containsMouse ? Theme.text : Theme.muted
            font.pixelSize: 15
            font.weight: Font.DemiBold
            font.underline: favoriteClick.containsMouse
        }
        Clickable {
            id: favoriteClick
            label: app.t["Favorite"]
            checkable: true
            checked: toggle.favorite
            anchors.fill: parent
            onClicked: app.toggleFavorite(toggle.item.id)
        }
    }

    // Renderer errors seen during a preview, or a puppet character the official renderer can't animate
    component WarningSign: Item {
        required property var item
        readonly property bool problem: app.problems[item.id] !== undefined
        visible: problem || item.puppet
        width: noteText.implicitWidth
        height: noteText.implicitHeight
        Text {
            id: noteText
            text: app.t["Note:"]
            color: Theme.warnText
            font.pixelSize: 15
            font.weight: Font.DemiBold
        }
        MouseArea { id: warningMouse; anchors.fill: parent; hoverEnabled: true }
        ToolTip.visible: warningMouse.containsMouse
        ToolTip.delay: 300
        ToolTip.text: problem ? app.t["May look wrong on Linux"] : app.t["Character may look distorted on Linux"]
    }

    // One row of the list
    component Card: Item {
        id: card
        required property var item
        readonly property bool selected: item.id === root.selectedId
        readonly property bool live: selected && app.previewActive
        readonly property color fill: selected || cardMouse.containsMouse ? Theme.cardHover : Theme.card
        opacity: app.pendingDeletes.indexOf(item.id) >= 0 ? 0.4 : 1
        Rectangle {
            id: cardBackground
            anchors.fill: parent
            radius: Theme.radiusM
            color: card.fill
            border.width: card.selected ? 2 : 1
            border.color: card.live ? Theme.live : card.selected ? Theme.accent : Theme.border
        }
        Clickable {
            id: cardMouse
            label: card.item.title
            checkable: true
            checked: card.selected
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: app.select(card.item.id)
        }
    }

    // One tile of the grid: image, title, then status words under it
    component Tile: Item {
        id: tile
        required property var item
        readonly property bool selected: item.id === root.selectedId
        readonly property bool live: selected && app.previewActive
        height: width + 104
        opacity: app.pendingDeletes.indexOf(item.id) >= 0 ? 0.4 : 1

        Thumbnail {
            id: image
            width: parent.width
            height: width
            radius: Theme.radiusS
            source: tile.item.preview
            cornerColor: Theme.background
        }
        // Selection: a thin accent ring around the image
        Rectangle {
            visible: tile.selected
            anchors.fill: image
            anchors.margins: -4
            radius: Theme.radiusS + 4
            color: "transparent"
            border.width: 2
            border.color: Theme.accent
        }
        Text {
            id: tileTitle
            anchors.top: image.bottom
            anchors.topMargin: 14
            width: parent.width
            text: tile.item.title
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: 17
            font.weight: tile.selected ? Font.DemiBold : Font.Normal
            wrapMode: Text.WordWrap
            maximumLineCount: 2
            elide: Text.ElideRight
        }
        Row {
            anchors.top: tileTitle.bottom
            anchors.topMargin: 6
            spacing: 16
            LiveBadge { visible: tile.live }
            Badge { visible: tile.item.id === root.currentId; kind: "CURRENT" }
            Badge { visible: tile.item.isNew; kind: "NEW" }
            WarningSign { item: tile.item }
            FavoriteToggle { item: tile.item }
        }
        // Clicking anywhere on the tile selects it; the favorite word sits above this area
        Clickable {
            label: tile.item.title
            checkable: true
            checked: tile.selected
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: app.select(tile.item.id)
            z: -1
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
            contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Theme.scrollbar }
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
                radius: Theme.radiusS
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
                    spacing: 16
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

    // Tile grid: equal columns, square tiles
    GridView {
        id: gridView
        anchors.fill: parent
        visible: root.grid
        clip: true
        cellWidth: Math.floor(width / root.columns)
        cellHeight: cellWidth + 108
        model: root.grid ? root.items : []
        ScrollBar.vertical: ScrollBar {
            contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Theme.scrollbar }
        }
        delegate: Item {
            required property var modelData
            width: gridView.cellWidth
            height: gridView.cellHeight
            Tile {
                item: modelData
                x: 12
                width: parent.width - 24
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
