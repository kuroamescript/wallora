import QtQuick

// "● LIVE" with a pulsing dot: the wallpaper is playing on the desktop right now
Rectangle {
    id: root
    property string text: app.t["LIVE"]
    property bool large: false
    implicitWidth: content.implicitWidth + (large ? 26 : 18)
    implicitHeight: large ? 34 : 24
    radius: height / 2
    color: Qt.rgba(0.08, 0.04, 0.12, 0.82)
    border.width: 1
    border.color: Theme.live

    Row {
        id: content
        anchors.centerIn: parent
        spacing: root.large ? 9 : 6
        Rectangle {
            width: root.large ? 11 : 8; height: width; radius: width / 2
            color: Theme.live
            anchors.verticalCenter: parent.verticalCenter
            SequentialAnimation on opacity {
                loops: Animation.Infinite
                running: root.visible
                NumberAnimation { to: 0.25; duration: 700; easing.type: Easing.InOutQuad }
                NumberAnimation { to: 1.0; duration: 700; easing.type: Easing.InOutQuad }
            }
        }
        Text {
            text: root.text
            color: "#ffe1ea"
            font.pixelSize: root.large ? 16 : 13
            font.weight: Font.Bold
            font.letterSpacing: 1
            anchors.verticalCenter: parent.verticalCenter
        }
    }
}
