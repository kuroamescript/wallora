import QtQuick

// Overlay that makes its parent a control a keyboard and a screen reader can operate.
// Tab reaches it, Enter or Space activates it, and a focus ring shows where focus is.
Item {
    id: root
    property string label: ""            // what a screen reader announces
    property bool checkable: false
    property bool checked: false
    property alias hoverEnabled: area.hoverEnabled
    property alias cursorShape: area.cursorShape
    readonly property bool containsMouse: area.containsMouse
    readonly property bool pressed: area.pressed
    signal clicked()

    activeFocusOnTab: enabled
    Accessible.role: Accessible.Button
    Accessible.name: label
    Accessible.checkable: checkable
    Accessible.checked: checked
    Accessible.onPressAction: root.clicked()
    Keys.onReturnPressed: root.clicked()
    Keys.onEnterPressed: root.clicked()
    Keys.onSpacePressed: root.clicked()

    Rectangle {
        anchors.fill: parent
        anchors.margins: -4
        radius: Theme.radiusS
        color: "transparent"
        border.width: 2
        border.color: Theme.accentLight
        visible: root.activeFocus
    }
    MouseArea {
        id: area
        anchors.fill: parent
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        onClicked: { root.forceActiveFocus(); root.clicked() }
    }
}
