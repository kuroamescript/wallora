import QtQuick
import QtQuick.Effects

// Button: filled (purple gradient + glow), outlined, or red for destructive actions
Item {
    id: root
    property string text
    property string icon
    property bool filled: false
    property bool danger: false
    property bool active: true
    property int fontSize: 18
    signal clicked()
    implicitWidth: content.implicitWidth + 56
    implicitHeight: 56
    opacity: active ? 1 : 0.45

    RectangularShadow {
        anchors.fill: background
        visible: root.filled
        radius: background.radius
        blur: 22
        color: root.danger ? Qt.rgba(1, 0.3, 0.4, mouse.containsMouse ? 0.5 : 0.3)
                           : Qt.rgba(0.45, 0.33, 1, mouse.containsMouse ? 0.55 : 0.35)
    }
    Rectangle {
        id: background
        anchors.fill: parent
        radius: 12
        color: root.filled ? "transparent" : mouse.containsMouse ? (root.danger ? "#3a1424" : Theme.cardHover) : Theme.panel
        border.width: root.filled ? 0 : 1
        border.color: root.danger ? (mouse.containsMouse ? Theme.error : "#5a2a3c")
                                  : mouse.containsMouse ? Theme.accent : Theme.border
        gradient: root.filled ? fill : null
        Gradient {
            id: fill
            orientation: Gradient.Horizontal
            GradientStop { position: 0; color: root.danger ? (mouse.pressed ? "#b8324e" : "#e0435f")
                                                          : mouse.pressed ? Theme.accentDark : Theme.accent }
            GradientStop { position: 1; color: root.danger ? (mouse.pressed ? "#8f2238" : "#c22d4b")
                                                          : mouse.pressed ? "#3d2aa3" : "#5a3ee6" }
        }
    }
    Row {
        id: content
        anchors.centerIn: parent
        spacing: 12
        SvgIcon {
            visible: root.icon !== ""
            name: root.icon
            size: 22
            color: root.danger && !root.filled ? "#ff9db0" : Theme.text
            anchors.verticalCenter: parent.verticalCenter
        }
        Text {
            text: root.text
            color: root.danger && !root.filled ? "#ffc2ce" : Theme.text
            font.pixelSize: root.fontSize
            font.weight: root.filled ? Font.DemiBold : Font.Normal
            anchors.verticalCenter: parent.verticalCenter
        }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        enabled: root.active
        cursorShape: Qt.PointingHandCursor
        onClicked: root.clicked()
    }
}
