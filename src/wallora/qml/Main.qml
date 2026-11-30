import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: window
    width: Math.max(minimumWidth, Math.min(designWidth, Math.round(Screen.desktopAvailableWidth * 0.92)))
    height: Math.max(minimumHeight, Math.min(designHeight, Math.round(Screen.desktopAvailableHeight * 0.92)))
    minimumWidth: 1200
    minimumHeight: 675
    visible: true
    title: "Wallora"
    flags: Qt.Window | Qt.FramelessWindowHint
    color: "transparent"

    property int tab: 0
    property bool favoritesOnly: false
    property var deleteCandidate: null   // item whose delete confirmation is open
    property string search: ""
    property bool grid: true   // tile grid by default; the list is one click away
    // The layout is designed for this size; smaller windows scale the whole UI down instead of cutting it off.
    readonly property int designWidth: 1672
    readonly property int designHeight: 941
    readonly property real uiScale: Math.min(1, width / designWidth, height / designHeight)
    readonly property int sidebarWidth: 260
    readonly property int pad: 32

    readonly property var filteredItems: {
        const query = search.trim().toLowerCase()
        const favorites = favoritesOnly ? app.favorites : []
        return app.wallpapers.filter(w =>
            (!favoritesOnly || favorites.indexOf(w.id) >= 0) && (query === "" || w.title.toLowerCase().indexOf(query) >= 0))
    }
    function find(id) { return app.wallpapers.find(w => w.id === id) || null }
    readonly property var detailItem: find(app.selectedId || app.currentId)
    readonly property var monitorInfo: app.monitors.find(m => m.name === app.monitor) || ({ label: app.monitor })
    readonly property var liveItem: app.previewActive ? find(app.selectedId) : null
    readonly property var previousItem: find(app.currentId)

    onClosing: close => { close.accepted = !app.busy; app.cancel() }
    Connections {
        target: app
        function onCloseRequested() { Qt.quit() }
        function onMessage(text) { toast.show(text) }
    }

    // --- background with rounded corners ---
    Rectangle {
        id: background
        anchors.fill: parent
        radius: window.visibility === Window.Maximized ? 0 : Theme.radiusL
        border.color: Theme.border
        color: Theme.background
    }

    // --- resize at the edges (frameless window) ---
    MouseArea {
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton
        z: -1
        property int margin: 8
        function edges(x, y) {
            let e = 0
            if (x < margin) e |= Qt.LeftEdge
            if (x > width - margin) e |= Qt.RightEdge
            if (y < margin) e |= Qt.TopEdge
            if (y > height - margin) e |= Qt.BottomEdge
            return e
        }
        cursorShape: {
            const e = edges(mouseX, mouseY)
            if (e === (Qt.LeftEdge | Qt.TopEdge) || e === (Qt.RightEdge | Qt.BottomEdge)) return Qt.SizeFDiagCursor
            if (e === (Qt.RightEdge | Qt.TopEdge) || e === (Qt.LeftEdge | Qt.BottomEdge)) return Qt.SizeBDiagCursor
            if (e & (Qt.LeftEdge | Qt.RightEdge)) return Qt.SizeHorCursor
            if (e & (Qt.TopEdge | Qt.BottomEdge)) return Qt.SizeVerCursor
            return Qt.ArrowCursor
        }
        onPressed: m => { const e = edges(m.x, m.y); if (e) window.startSystemResize(e); else m.accepted = false }
    }

    Item {
        id: content
        objectName: "content"
        width: window.width / window.uiScale
        height: window.height / window.uiScale
        scale: window.uiScale
        transformOrigin: Item.TopLeft

        TitleBar {
            id: titleBar
            anchors.top: parent.top
            anchors.left: parent.left
            anchors.right: parent.right
            window: window
        }

        Sidebar {
            id: sidebar
            anchors.top: titleBar.bottom
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            width: window.sidebarWidth
            tab: window.tab
            previewItem: window.liveItem
            onTabChosen: index => window.tab = index
        }

        StackLayout {
            anchors.top: titleBar.bottom
            anchors.bottom: parent.bottom
            anchors.left: sidebar.right
            anchors.right: parent.right
            currentIndex: window.tab

            // ===== Tab 0: wallpapers =====
            Item {
                Text {
                    id: heading
                    x: window.pad
                    y: 24
                    height: 54
                    verticalAlignment: Text.AlignVCenter
                    text: app.t["Wallpapers"]
                    color: Theme.text
                    font.pixelSize: 32
                    font.weight: Font.Bold
                }

                // Tools as text: search with an underline, filters and view switch
                Row {
                    id: tools
                    anchors.right: parent.right
                    anchors.rightMargin: window.pad
                    y: 24
                    height: 54
                    spacing: 32

                    Item {
                        id: searchField
                        width: 300
                        height: 44
                        anchors.verticalCenter: parent.verticalCenter
                        SvgIcon {
                            id: searchIcon
                            anchors.left: parent.left
                            anchors.verticalCenter: parent.verticalCenter
                            name: "search"; size: 20; color: Theme.muted
                        }
                        TextInput {
                            id: searchInput
                            anchors.left: searchIcon.right
                            anchors.leftMargin: 10
                            anchors.right: parent.right
                            anchors.verticalCenter: parent.verticalCenter
                            color: Theme.text
                            font.pixelSize: 17
                            clip: true
                            selectByMouse: true
                            onTextChanged: window.search = text
                            Text { visible: !searchInput.text; text: app.t["Search wallpapers…"]; color: Theme.muted; font.pixelSize: 17 }
                        }
                        Rectangle {
                            anchors.left: parent.left
                            anchors.right: parent.right
                            anchors.bottom: parent.bottom
                            height: searchInput.activeFocus ? 2 : 1
                            color: searchInput.activeFocus ? Theme.accent : Theme.borderHover
                        }
                    }

                    // Favorites filter: only wallpapers marked with ♡
                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        text: app.t["Favorites"]
                        font.pixelSize: 17
                        font.weight: window.favoritesOnly ? Font.DemiBold : Font.Normal
                        font.underline: window.favoritesOnly
                        color: window.favoritesOnly || favoritesMouse.containsMouse ? Theme.text : Theme.muted
                        Clickable { label: app.t["Favorites"];
                            id: favoritesMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: window.favoritesOnly = !window.favoritesOnly
                        }
                    }

                    // Refresh: re-read the workshop folder
                    SvgIcon {
                        id: refreshIcon
                        anchors.verticalCenter: parent.verticalCenter
                        name: "refresh"; size: 22
                        color: refreshMouse.containsMouse ? Theme.text : Theme.muted
                        RotationAnimation on rotation { id: spin; running: false; from: 0; to: 360; duration: 600 }
                        Clickable { label: app.t["Refresh"];
                            id: refreshMouse
                            anchors.fill: parent
                            anchors.margins: -8
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                spin.restart()
                                app.reload()
                                const n = app.wallpapers.filter(w => w.isNew).length
                                toast.show(n === 1 ? app.t["List refreshed – %1 new wallpaper"].arg(n)
                                           : n > 1 ? app.t["List refreshed – %1 new wallpapers"].arg(n)
                                           : app.t["List refreshed – nothing new"])
                            }
                        }
                        ToolTip.visible: refreshMouse.containsMouse
                        ToolTip.text: app.t["Refresh"]
                    }

                    // List / grid
                    Row {
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 18
                        Repeater {
                            model: [["list", false], ["grid", true]]
                            delegate: SvgIcon {
                                required property var modelData
                                name: modelData[0]; size: 26
                                color: window.grid === modelData[1] ? Theme.text : Theme.muted
                                Clickable { label: modelData[1] ? app.t["Grid view"] : app.t["List view"];
                                    anchors.fill: parent
                                    anchors.margins: -6
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: window.grid = modelData[1]
                                }
                            }
                        }
                    }
                }

                // Detail of the selected wallpaper (text, no card)
                DetailPanel {
                    id: detailPanel
                    x: window.pad
                    y: 104
                    width: parent.width - 2 * window.pad
                    height: 292
                    item: window.detailItem
                    live: app.previewActive && window.detailItem !== null && window.detailItem.id === app.selectedId
                    monitorLabel: window.monitorInfo.label
                    onDeleteClicked: window.deleteCandidate = window.detailItem
                }

                // Tile grid (or list) of all wallpapers
                WallpaperList {
                    id: wallpaperList
                    x: window.pad
                    y: 440
                    width: parent.width - 2 * window.pad
                    height: parent.height - y - 100
                    items: window.filteredItems
                    emptyText: window.favoritesOnly && window.search === "" ? app.t["No favorites yet – click ♡ on a wallpaper"]
                                                                            : app.t["No wallpapers found"]
                    grid: window.grid
                    selectedId: app.selectedId
                    currentId: app.currentId
                }

                // Shown when the preview process dies on its own
                Rectangle {
                    visible: app.previewFailed
                    x: window.pad
                    y: 440
                    height: 40; radius: Theme.radiusM
                    width: failedText.implicitWidth + 32
                    color: Theme.errorBackground; border.color: Theme.error
                    Text {
                        id: failedText
                        anchors.centerIn: parent
                        text: app.t["This wallpaper doesn't run on Linux."]
                        color: Theme.errorSoft
                        font.pixelSize: 16
                    }
                }

                // Waiting for the user to unsubscribe in Steam
                Rectangle {
                    visible: app.pendingDeletes.length > 0
                    x: window.pad
                    width: parent.width - 2 * window.pad
                    anchors.bottom: parent.bottom
                    anchors.bottomMargin: 100
                    height: 64
                    radius: Theme.radiusM
                    color: Theme.warnBackground
                    border.color: Theme.warnBorder
                    SvgIcon { id: pendingIcon; x: 16; anchors.verticalCenter: parent.verticalCenter; name: "trash"; size: 24; color: Theme.warnText }
                    Column {
                        anchors.left: pendingIcon.right
                        anchors.leftMargin: 14
                        anchors.right: pendingButtons.left
                        anchors.rightMargin: 12
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 2
                        Text {
                            width: parent.width
                            elide: Text.ElideRight
                            textFormat: Text.PlainText
                            color: Theme.warnSoft; font.pixelSize: 16; font.weight: Font.DemiBold
                            text: app.pendingDeletes.length === 1
                                  ? app.t["Unsubscribe from “%1” in Steam"].arg((window.find(app.pendingDeletes[0]) || { title: "" }).title)
                                  : app.t["Unsubscribe from %1 wallpapers in Steam"].arg(app.pendingDeletes.length)
                        }
                        Text {
                            width: parent.width; elide: Text.ElideRight
                            text: app.t["Click “Subscribed” there – it will then be deleted."]
                            color: Theme.warnMuted; font.pixelSize: 14
                        }
                    }
                    Row {
                        id: pendingButtons
                        anchors.right: parent.right
                        anchors.rightMargin: 12
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 6
                        Repeater {
                            model: [[app.t["Steam page"], "open"], [app.t["Cancel"], "cancel"]]
                            delegate: Rectangle {
                                id: pendingButton
                                required property var modelData
                                width: pendingLabel.implicitWidth + 24; height: 36; radius: Theme.radiusS
                                color: pendingMouse.containsMouse ? Theme.warnHover : "transparent"
                                border.color: Theme.warnBorder
                                Text { id: pendingLabel; anchors.centerIn: parent; text: pendingButton.modelData[0]; color: Theme.warnSoft; font.pixelSize: 15 }
                                Clickable { label: pendingButton.modelData[0]; id: pendingMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                            onClicked: pendingButton.modelData[1] === "open" ? app.openDeletePage() : app.cancelDelete() }
                            }
                        }
                    }
                }

                // Footer: live status as text (left), apply and cancel (right)
                Item {
                    id: liveBar
                    visible: window.liveItem !== null
                    anchors.left: parent.left
                    anchors.leftMargin: window.pad
                    anchors.right: actions.left
                    anchors.rightMargin: 24
                    anchors.bottom: parent.bottom
                    anchors.bottomMargin: 24
                    height: 56
                    Row {
                        anchors.verticalCenter: parent.verticalCenter
                        width: parent.width
                        spacing: 16
                        LiveBadge { id: liveBadge; anchors.verticalCenter: parent.verticalCenter; large: true }
                        Column {
                            width: parent.width - liveBadge.width - 16
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 2
                            Text {
                                width: parent.width
                                textFormat: Text.PlainText
                                elide: Text.ElideRight
                                color: Theme.text
                                font.pixelSize: 17
                                font.weight: Font.DemiBold
                                text: window.liveItem ? app.t["“%1” is now playing on %2"].arg(window.liveItem.title).arg(window.monitorInfo.label) : ""
                            }
                            Text {
                                width: parent.width
                                textFormat: Text.PlainText
                                elide: Text.ElideRight
                                color: Theme.muted
                                font.pixelSize: 14
                                text: window.previousItem ? app.t["Apply keeps it  ·  Cancel restores “%1”"].arg(window.previousItem.title)
                                                          : app.t["Apply keeps it  ·  Cancel restores the previous one"]
                            }
                        }
                    }
                }

                Row {
                    id: actions
                    anchors.right: parent.right
                    anchors.rightMargin: window.pad
                    anchors.bottom: parent.bottom
                    anchors.bottomMargin: 24
                    spacing: 16
                    ActionButton {
                        text: app.busy ? app.t["Checking…"] : app.t["Apply"]
                        icon: app.busy ? "" : "check"
                        filled: true
                        active: !app.busy
                        width: 200
                        fontSize: 20
                        onClicked: app.apply()
                    }
                    ActionButton { text: app.t["Cancel"]; icon: "close"; width: 172; fontSize: 20; active: !app.busy
                                   onClicked: app.cancel() }
                }
            }

            // ===== Tab 1: settings =====
            Item {
                SettingsPage {
                    anchors.fill: parent
                    anchors.margins: window.pad
                }
            }
        }

        // Delete confirmation
        Rectangle {
            anchors.fill: parent
            visible: window.deleteCandidate !== null
            color: Theme.scrim
            radius: background.radius
            z: 50
            onVisibleChanged: if (visible) forceActiveFocus()
            Keys.onEscapePressed: window.deleteCandidate = null
            MouseArea { anchors.fill: parent; onClicked: window.deleteCandidate = null }   // click outside = cancel
            Rectangle {
                anchors.centerIn: parent
                width: 620
                height: dialog.implicitHeight + 64
                radius: Theme.radiusL
                color: Theme.panel
                border.color: Theme.errorBorder
                MouseArea { anchors.fill: parent }   // swallow clicks inside the dialog
                Column {
                    id: dialog
                    x: 32; y: 32
                    width: parent.width - 64
                    spacing: 18
                    Row {
                        spacing: 18
                        Thumbnail {
                            width: 150; height: 84; radius: Theme.radiusS; cornerColor: Theme.panel
                            source: window.deleteCandidate ? window.deleteCandidate.preview : ""
                        }
                        Column {
                            width: dialog.width - 168
                            anchors.verticalCenter: parent.verticalCenter
                            spacing: 6
                            Text { text: app.t["Delete wallpaper?"]; color: Theme.text; font.pixelSize: 24; font.weight: Font.Bold }
                            Text {
                                width: parent.width
                                text: window.deleteCandidate ? window.deleteCandidate.title : ""
                                textFormat: Text.PlainText
                                elide: Text.ElideRight
                                color: Theme.muted; font.pixelSize: 17
                            }
                        }
                    }
                    Text {
                        width: parent.width
                        wrapMode: Text.WordWrap
                        color: Theme.textSoft
                        font.pixelSize: 16
                        lineHeight: 1.2
                        text: app.t["Steam will open the Workshop page. Click “Subscribed” there to unsubscribe – Wallora then removes the wallpaper from your PC automatically."]
                    }
                    Row {
                        anchors.right: parent.right
                        spacing: 14
                        ActionButton { text: app.t["Cancel"]; width: 160; onClicked: window.deleteCandidate = null }
                        ActionButton {
                            text: app.t["Delete"]; icon: "trash"; filled: true; danger: true; width: 180
                            onClicked: { app.deleteWallpaper(window.deleteCandidate.id); window.deleteCandidate = null }
                        }
                    }
                }
            }
        }

        // Short message at the bottom
        Rectangle {
            id: toast
            function show(text) { toastText.text = text; opacity = 1; toastTimer.restart() }
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 110
            width: toastText.implicitWidth + 48
            height: 50
            radius: Theme.radiusM
            color: Theme.cardHover
            border.color: Theme.borderHover
            opacity: 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: 200 } }
            Text { id: toastText; anchors.centerIn: parent; color: Theme.text; font.pixelSize: 17; textFormat: Text.PlainText }
            Timer { id: toastTimer; interval: 4500; onTriggered: toast.opacity = 0 }
        }
    }
}
