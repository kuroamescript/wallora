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
    property bool grid: false
    // The layout is designed for this size; smaller windows scale the whole UI down instead of cutting it off.
    readonly property int designWidth: 1672
    readonly property int designHeight: 941
    readonly property real uiScale: Math.min(1, width / designWidth, height / designHeight)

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
            tab: window.tab
            onTabChanged: window.tab = tab
        }

        Sidebar {
            id: sidebar
            anchors.top: titleBar.bottom
            anchors.bottom: parent.bottom
            anchors.left: parent.left
            width: 300
            previewItem: window.liveItem
        }

        StackLayout {
            anchors.top: titleBar.bottom
            anchors.left: sidebar.right
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.leftMargin: 14
            anchors.rightMargin: 10
            anchors.bottomMargin: 10
            currentIndex: window.tab

            // ===== Tab 0: wallpapers =====
            Item {
                Rectangle {
                    id: panel
                    anchors.fill: parent
                    anchors.bottomMargin: 86
                    radius: Theme.radiusL
                    color: Theme.panel
                    border.color: Theme.border

                    Text {
                        id: heading
                        x: 32
                        y: 38 + (46 - height) / 2
                        text: app.t["Wallpapers"]
                        color: Theme.text
                        font.pixelSize: 30
                        font.weight: Font.Bold
                    }

                    Rectangle {
                        id: searchField
                        anchors.left: heading.right
                        anchors.leftMargin: 32
                        anchors.right: favoritesFilter.left
                        anchors.rightMargin: 14
                        y: 38
                        height: 54
                        radius: Theme.radiusM
                        color: Theme.card
                        border.color: searchInput.activeFocus ? Theme.accent : Theme.border
                        SvgIcon { x: 18; anchors.verticalCenter: parent.verticalCenter; name: "search"; size: 24; color: Theme.textSoft }
                        TextInput {
                            id: searchInput
                            x: 58
                            width: parent.width - 76
                            anchors.verticalCenter: parent.verticalCenter
                            color: Theme.text
                            font.pixelSize: 18
                            clip: true
                            selectByMouse: true
                            onTextChanged: window.search = text
                            Text { visible: !searchInput.text; text: app.t["Search wallpapers…"]; color: Theme.muted; font.pixelSize: 18 }
                        }
                    }

                    // Favorites filter: only wallpapers marked with ♡
                    Rectangle {
                        id: favoritesFilter
                        anchors.right: refreshButton.left
                        anchors.rightMargin: 14
                        y: 38
                        width: favoritesLabel.implicitWidth + 32; height: 54; radius: Theme.radiusM
                        color: window.favoritesOnly || favoritesMouse.containsMouse ? Theme.cardHover : Theme.card
                        border.color: window.favoritesOnly || favoritesMouse.containsMouse ? Theme.borderHover : Theme.border
                        Row {
                            id: favoritesLabel
                            anchors.centerIn: parent
                            spacing: 10
                            SvgIcon { name: window.favoritesOnly ? "heart-filled" : "heart"; size: 24
                                      color: window.favoritesOnly ? Theme.favorite : Theme.textSoft; anchors.verticalCenter: parent.verticalCenter }
                            Text { text: app.t["Favorites"]; color: window.favoritesOnly ? Theme.text : Theme.textSoft; font.pixelSize: 17
                                   anchors.verticalCenter: parent.verticalCenter }
                        }
                        MouseArea { id: favoritesMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: window.favoritesOnly = !window.favoritesOnly }
                    }

                    // Refresh: re-read the workshop folder
                    Rectangle {
                        id: refreshButton
                        anchors.right: viewSwitch.left
                        anchors.rightMargin: 24
                        y: 38
                        width: 54; height: 54; radius: Theme.radiusM
                        color: refreshMouse.containsMouse ? Theme.cardHover : Theme.card
                        border.color: refreshMouse.containsMouse ? Theme.borderHover : Theme.border
                        SvgIcon {
                            anchors.centerIn: parent
                            name: "refresh"; size: 26; color: Theme.textSoft
                            RotationAnimation on rotation { id: spin; running: false; from: 0; to: 360; duration: 600 }
                        }
                        MouseArea {
                            id: refreshMouse
                            anchors.fill: parent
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
                        id: viewSwitch
                        anchors.right: parent.right
                        anchors.rightMargin: 22
                        y: 38
                        spacing: 0
                        Repeater {
                            model: [["list", false], ["grid", true]]
                            delegate: Rectangle {
                                id: viewButton
                                required property var modelData
                                readonly property bool active: window.grid === modelData[1]
                                width: 72; height: 54; radius: Theme.radiusM
                                color: active ? Theme.cardHover : "transparent"
                                border.width: active ? 1 : 0
                                border.color: Theme.borderHover
                                SvgIcon { anchors.centerIn: parent; name: viewButton.modelData[0]; size: 28
                                          color: viewButton.active ? Theme.text : Theme.textSoft }
                                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                                            onClicked: window.grid = viewButton.modelData[1] }
                            }
                        }
                    }

                    WallpaperList {
                        id: wallpaperList
                        x: 20
                        y: 122
                        width: Math.round((parent.width - 60) * 0.565)
                        height: parent.height - y - 22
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
                        anchors.left: detailPanel.left
                        anchors.right: detailPanel.right
                        anchors.bottom: detailPanel.top
                        anchors.bottomMargin: 8
                        height: 40; radius: Theme.radiusM
                        color: Theme.errorBackground; border.color: Theme.error
                        Row {
                            anchors.centerIn: parent; spacing: 10
                            SvgIcon { name: "warning"; size: 20; color: Theme.error; anchors.verticalCenter: parent.verticalCenter }
                            Text { text: app.t["This wallpaper doesn't run on Linux."]; color: Theme.errorSoft; font.pixelSize: 16
                                   anchors.verticalCenter: parent.verticalCenter }
                        }
                    }

                    DetailPanel {
                        id: detailPanel
                        anchors.left: wallpaperList.right
                        anchors.leftMargin: 22
                        anchors.right: parent.right
                        anchors.rightMargin: 22
                        y: 122
                        height: parent.height - y - 22
                        item: window.detailItem
                        live: app.previewActive && window.detailItem !== null && window.detailItem.id === app.selectedId
                        monitorLabel: window.monitorInfo.label
                        onDeleteClicked: window.deleteCandidate = window.detailItem
                    }

                    // Waiting for the user to unsubscribe in Steam
                    Rectangle {
                        visible: app.pendingDeletes.length > 0
                        anchors.left: wallpaperList.left
                        anchors.right: wallpaperList.right
                        anchors.rightMargin: 18
                        anchors.bottom: wallpaperList.bottom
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
                                    MouseArea { id: pendingMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                                onClicked: pendingButton.modelData[1] === "open" ? app.openDeletePage() : app.cancelDelete() }
                                }
                            }
                        }
                    }
                }

                Rectangle {
                    id: liveBar
                    visible: window.liveItem !== null
                    anchors.left: parent.left
                    anchors.right: actions.left
                    anchors.rightMargin: 24
                    anchors.bottom: parent.bottom
                    anchors.bottomMargin: 6
                    height: 56
                    radius: Theme.radiusM
                    color: Theme.liveBackground
                    border.color: Theme.live
                    LiveBadge { id: liveBadge; x: 14; anchors.verticalCenter: parent.verticalCenter }
                    Column {
                        anchors.left: liveBadge.right
                        anchors.leftMargin: 14
                        anchors.right: parent.right
                        anchors.rightMargin: 14
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 2
                        Text {
                            width: parent.width
                            textFormat: Text.PlainText
                            elide: Text.ElideRight
                            color: Theme.liveText
                            font.pixelSize: 17
                            font.weight: Font.DemiBold
                            text: window.liveItem ? app.t["“%1” is now playing on %2"].arg(window.liveItem.title).arg(window.monitorInfo.label) : ""
                        }
                        Text {
                            width: parent.width
                            textFormat: Text.PlainText
                            elide: Text.ElideRight
                            color: Theme.liveMuted
                            font.pixelSize: 14
                            text: window.previousItem ? app.t["Apply keeps it  ·  Cancel restores “%1”"].arg(window.previousItem.title)
                                                      : app.t["Apply keeps it  ·  Cancel restores the previous one"]
                        }
                    }
                }

                Row {
                    id: actions
                    anchors.right: parent.right
                    anchors.rightMargin: 16
                    anchors.bottom: parent.bottom
                    anchors.bottomMargin: 6
                    spacing: 24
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
                    anchors.bottomMargin: 86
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
