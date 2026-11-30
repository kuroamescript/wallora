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

    // Groups of items per row: a pair (2 + 1 wide) followed by a row of three (1 + 1 + 1)
    readonly property var gridRows: {
        const pattern = [[2, 1], [1, 1, 1]]
        const rows = []
        let i = 0
        let k = 0
        while (i < root.items.length) {
            const spans = pattern[k++ % pattern.length]
            const row = []
            for (const span of spans) {
                if (i >= root.items.length) break
                row.push({ item: root.items[i], span: span })
                i++
            }
            rows.push(row)
        }
        return rows
    }

    // Renderer errors seen during a preview, or a puppet character the official renderer can't animate
    component WarningSign: Item {
        required property var item
        readonly property bool problem: app.problems[item.id] !== undefined
        visible: problem || item.puppet
        width: 24; height: 24
        SvgIcon { anchors.centerIn: parent; name: "warning"; size: 18; color: Theme.warnText }
        MouseArea { id: warningMouse; anchors.fill: parent; hoverEnabled: true }
        ToolTip.visible: warningMouse.containsMouse
        ToolTip.delay: 300
        ToolTip.text: problem ? app.t["May look wrong on Linux"] : app.t["Character may look distorted on Linux"]
    }

    component FavoriteToggle: Item {
        id: toggle
        required property var item
        readonly property bool favorite: app.favorites.indexOf(item.id) >= 0
        width: 36; height: 36
        SvgIcon {
            anchors.centerIn: parent
            size: 26
            name: toggle.favorite ? "heart-filled" : "heart"
            color: toggle.favorite ? Theme.favorite : Theme.textSoft
        }
        Clickable { label: app.t["Favorite"];
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: app.toggleFavorite(toggle.item.id)
        }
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
        Clickable { label: card.item.title;
            id: cardMouse
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: app.select(card.item.id)
        }
    }

    // One tile of the grid: image, title, status words under it
    component Tile: Item {
        id: tile
        required property var item
        readonly property bool selected: item.id === root.selectedId
        readonly property bool live: selected && app.previewActive
        height: width * 9 / 16 + 74
        opacity: app.pendingDeletes.indexOf(item.id) >= 0 ? 0.4 : 1

        Clickable { label: tile.item.title;
            anchors.fill: parent
            cursorShape: Qt.PointingHandCursor
            onClicked: app.select(tile.item.id)
        }
        Thumbnail {
            id: image
            width: parent.width
            height: width * 9 / 16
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
            width: parent.width - 40
            text: tile.item.title
            textFormat: Text.PlainText
            color: Theme.text
            font.pixelSize: 17
            font.weight: tile.selected ? Font.DemiBold : Font.Normal
            elide: Text.ElideRight
        }
        Row {
            anchors.top: tileTitle.bottom
            anchors.topMargin: 4
            spacing: 14
            LiveBadge { visible: tile.live }
            Badge { visible: tile.item.id === root.currentId; kind: "CURRENT" }
            Badge { visible: tile.item.isNew; kind: "NEW" }
            WarningSign { item: tile.item }
        }
        FavoriteToggle {
            item: tile.item
            anchors.right: parent.right
            anchors.top: tileTitle.top
            anchors.topMargin: -6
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
                    spacing: 14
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

    // Tile grid: rows built from gridRows, each row shares the full width
    Flickable {
        id: gridView
        anchors.fill: parent
        visible: root.grid
        clip: true
        contentHeight: gridColumn.height
        ScrollBar.vertical: ScrollBar {
            contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Theme.scrollbar }
        }
        Column {
            id: gridColumn
            width: gridView.width - 16
            spacing: 32
            Repeater {
                model: root.grid ? root.gridRows : []
                delegate: Row {
                    id: rowItem
                    required property var modelData
                    readonly property real spanSum: modelData.reduce((sum, cell) => sum + cell.span, 0)
                    width: gridColumn.width
                    spacing: 22
                    Repeater {
                        model: rowItem.modelData
                        delegate: Tile {
                            required property var modelData
                            item: modelData.item
                            width: (rowItem.width - rowItem.spacing * (rowItem.modelData.length - 1))
                                   * modelData.span / rowItem.spanSum
                        }
                    }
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
