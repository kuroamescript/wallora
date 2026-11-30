import QtQuick

// Button: filled (flat accent), outlined, or red for destructive actions. Text only, flat on purpose.
Item {
    id: root
    property string text
    property bool filled: false
    property bool danger: false
    property bool active: true
    property int fontSize: 18
    signal clicked()
    implicitWidth: content.implicitWidth + 56
    implicitHeight: 56
    opacity: active ? 1 : 0.45
    // Press feedback: the button shrinks slightly while held, so it feels like it heard the click
    scale: mouse.pressed ? 0.97 : 1
    Behavior on scale { NumberAnimation { duration: 160; easing.type: Easing.OutCubic } }

    Rectangle {
        id: background
        anchors.fill: parent
        radius: Theme.radiusM
        Behavior on color { ColorAnimation { duration: 150; easing.type: Easing.OutCubic } }
        color: root.filled
               ? (root.danger ? (mouse.pressed ? Theme.dangerPressed : Theme.danger)
                              : (mouse.pressed ? Theme.accentDark : mouse.containsMouse ? Theme.accentHover : Theme.accent))
               : (mouse.containsMouse ? (root.danger ? Theme.errorBackground : Theme.cardHover) : Theme.panel)
        border.width: root.filled ? 0 : 1
        border.color: root.danger ? (mouse.containsMouse ? Theme.error : Theme.errorBorder)
                                  : (mouse.containsMouse ? Theme.borderHover : Theme.border)
    }
    Text {
        id: content
        anchors.centerIn: parent
        text: root.text
        color: root.danger && !root.filled ? Theme.errorText : Theme.text
        font.pixelSize: root.fontSize
        font.weight: root.filled ? Font.DemiBold : Font.Normal
    }
    Clickable {
        id: mouse
        label: root.text
        enabled: root.active
        anchors.fill: parent
        onClicked: root.clicked()
    }
}
