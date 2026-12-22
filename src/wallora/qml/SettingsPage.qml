import QtQuick

// "Settings" tab: renderer options per screen (applied with "Apply") plus app-wide options
Rectangle {
    id: root
    radius: Theme.radiusL
    color: Theme.panel
    border.color: Theme.border

    // Working copy; reloaded from app.options when the screen changes or after applying
    property bool sound
    property int volume
    property int fps
    property string scaling
    property bool fullscreenPause
    function load() {
        const o = app.options
        sound = o.sound; volume = o.volume; fps = o.fps; scaling = o.scaling; fullscreenPause = o.fullscreen_pause
    }
    Component.onCompleted: load()
    Connections {
        target: app
        function onConfigChanged() { root.load() }
        function onMonitorChanged() { root.load() }
    }

    component Segmented: Rectangle {
        id: segmented
        property var choices: []   // [[value, label], ...]
        property var value
        signal chosen(var value)
        width: segments.implicitWidth + 8; height: 44; radius: Theme.radiusM
        color: Theme.card; border.color: Theme.border
        Row {
            id: segments
            anchors.centerIn: parent
            spacing: 4
            Repeater {
                model: segmented.choices
                delegate: Rectangle {
                    id: segment
                    required property var modelData
                    readonly property bool active: segmented.value === modelData[0]
                    width: segmentLabel.implicitWidth + 32; height: 36; radius: Theme.radiusS
                    color: active ? Theme.borderHover : segmentMouse.containsMouse ? Theme.cardHover : "transparent"
                    Text { id: segmentLabel; anchors.centerIn: parent; text: segment.modelData[1]; font.pixelSize: 17
                           color: segment.active ? Theme.text : Theme.muted }
                    Clickable { id: segmentMouse; label: segment.modelData[1]; checkable: true; checked: segment.active; anchors.fill: parent; hoverEnabled: true
                                onClicked: segmented.chosen(segment.modelData[0]) }
                }
            }
        }
    }

    component SettingRow: Item {
        id: settingRow
        property string title
        property string hint
        default property alias control: slot.data
        width: parent.width
        height: 76
        Text { y: 12; text: settingRow.title; color: Theme.text; font.pixelSize: 20 }
        Text { y: 42; text: settingRow.hint; color: Theme.muted; font.pixelSize: 15 }
        Item { id: slot; x: 420; width: parent.width - 420; height: parent.height }
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.border }
    }

    Text { x: 32; y: 28; text: app.t["Settings"]; color: Theme.text; font.pixelSize: 30; font.weight: Font.Bold }
    Row {
        x: 32; y: 72
        spacing: 8
        Text { text: app.t["Applies to"]; color: Theme.textSoft; font.pixelSize: 19 }
        Text {
            text: (app.monitors.find(m => m.name === app.monitor) || { label: app.monitor }).label
            color: Theme.text; font.pixelSize: 19; font.weight: Font.DemiBold
        }
        Text { text: app.t["·  pick another screen on the left"]; color: Theme.textSoft; font.pixelSize: 19 }
    }

    Column {
        x: 32; y: 150
        width: Math.min(root.width - 192, 1000)
        spacing: 0

        SettingRow {
            title: app.t["Sound"]
            hint: app.t["Play the wallpaper's own music or sounds"]
            Toggle { anchors.verticalCenter: parent.verticalCenter; checked: root.sound; label: app.t["Sound"]; onToggled: root.sound = !root.sound }
        }
        SettingRow {
            title: app.t["Volume"]
            hint: app.t["Only when sound is on"]
            opacity: root.sound ? 1 : 0.4
            ValueSlider {
                anchors.verticalCenter: parent.verticalCenter
                width: 360
                enabled: root.sound
                keyStep: 5
                value: root.volume
                label: app.t["Volume"]
                onMoved: v => root.volume = v
            }
            Text { x: 380; anchors.verticalCenter: parent.verticalCenter; text: root.volume + " %"; color: Theme.text; font.pixelSize: 18 }
        }
        SettingRow {
            title: app.t["Frame rate (FPS)"]
            hint: app.t["More FPS = smoother, but more GPU load"]
            Segmented {
                anchors.verticalCenter: parent.verticalCenter
                choices: [[30, app.t["30 (default)"]], [60, "60"], [120, "120"]]
                value: root.fps
                onChosen: v => root.fps = v
            }
        }
        SettingRow {
            title: app.t["Scaling"]
            hint: app.t["How the wallpaper is fitted to the screen"]
            Segmented {
                anchors.verticalCenter: parent.verticalCenter
                choices: [["fill", app.t["Fill"]], ["fit", app.t["Fit"]], ["stretch", app.t["Stretch"]]]
                value: root.scaling
                onChosen: v => root.scaling = v
            }
        }
        SettingRow {
            title: app.t["Pause for fullscreen apps"]
            hint: app.kdeAvailable && !app.kdeIntegration ? app.t["Only works with “Keep desktop icons visible” (below)"]
                                                         : app.t["Saves power while a game or video runs fullscreen"]
            Toggle { anchors.verticalCenter: parent.verticalCenter; checked: root.fullscreenPause; label: app.t["Pause for fullscreen apps"]
                     onToggled: root.fullscreenPause = !root.fullscreenPause }
        }

        // App-wide and immediate (not part of "Apply", which only covers the renderer options above)
        Item { width: 1; height: 36 }
        SettingRow {
            title: app.t["Language"]
            hint: app.t["Applies to the whole app right away"]
            Segmented {
                anchors.verticalCenter: parent.verticalCenter
                choices: [["en", "English"], ["de", "Deutsch"]]   // language names in their own language on purpose
                value: app.language
                onChosen: v => app.language = v
            }
        }
        SettingRow {
            visible: app.kdeAvailable
            title: app.t["Keep desktop icons visible"]
            hint: app.t["Changes Plasma's wallpaper, restarts the panel once"]
            Toggle { anchors.verticalCenter: parent.verticalCenter; checked: app.kdeIntegration; label: app.t["Keep desktop icons visible"]
                     enabled: !app.busy; opacity: enabled ? 1 : 0.4; onToggled: app.kdeIntegration = !app.kdeIntegration }
        }
    }

    Text {
        anchors.left: parent.left
        anchors.leftMargin: 32
        anchors.verticalCenter: applyButton.verticalCenter
        text: "Wallora  ·  " + app.t["Version %1"].arg(app.version) + "  ·  " + app.t["Renderer: %1"].arg(app.renderer)
        color: Theme.muted
        font.pixelSize: 15
    }

    ActionButton {
        id: applyButton
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 28
        width: 210
        text: app.busy ? app.t["Checking…"] : app.t["Apply"]
        filled: true
        active: !app.busy
        onClicked: app.applyOptions({ sound: root.sound, volume: root.volume, fps: root.fps,
                                      scaling: root.scaling, fullscreen_pause: root.fullscreenPause })
    }
}
