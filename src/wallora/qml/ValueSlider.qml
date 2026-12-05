import QtQuick

// Horizontal slider. Drag or click the track; with keyboard focus, Left and Right move by keyStep.
Item {
    id: root
    property real from: 0
    property real to: 100
    property real step: 1          // values snap to this
    property real keyStep: step
    property real value: 0
    property string label: ""      // what a screen reader announces
    signal moved(real value)       // while dragging, and on every key press
    signal committed(real value)   // when the mouse lets go, and on every key press

    readonly property real fraction: to > from ? Math.max(0, Math.min(1, (value - from) / (to - from))) : 0
    function snap(v) {
        const snapped = step > 0 ? from + Math.round((v - from) / step) * step : v
        return Math.max(from, Math.min(to, snapped))
    }
    function keyMove(direction) {
        const v = snap(value + direction * keyStep)
        moved(v)
        committed(v)
    }

    implicitWidth: 360
    implicitHeight: 32
    activeFocusOnTab: enabled
    Accessible.role: Accessible.Slider
    Accessible.name: label
    Keys.onLeftPressed: keyMove(-1)
    Keys.onRightPressed: keyMove(1)

    Rectangle {
        anchors.fill: parent
        anchors.margins: -6
        radius: Theme.radiusS
        color: "transparent"
        border.width: 2
        border.color: Theme.accentLight
        visible: root.activeFocus
    }
    Rectangle { anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: 6; radius: 3; color: Theme.border }
    Rectangle { anchors.verticalCenter: parent.verticalCenter; width: parent.width * root.fraction; height: 6; radius: 3; color: Theme.accent }
    Rectangle { x: parent.width * root.fraction - width / 2; anchors.verticalCenter: parent.verticalCenter
                width: 22; height: 22; radius: 11; color: Theme.text; border.color: Theme.accentLight; border.width: 2 }
    MouseArea {
        anchors.fill: parent
        enabled: root.enabled
        cursorShape: Qt.PointingHandCursor
        function valueAt(x) { return root.snap(root.from + Math.max(0, Math.min(1, x / width)) * (root.to - root.from)) }
        onPressed: m => { root.forceActiveFocus(); root.moved(valueAt(m.x)) }
        onPositionChanged: m => root.moved(valueAt(m.x))
        onReleased: m => root.committed(valueAt(m.x))
    }
}
