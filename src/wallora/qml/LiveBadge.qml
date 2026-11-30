import QtQuick

// "● LIVE": the wallpaper is playing on the desktop right now. The state is the signal, so the dot does not pulse.
Rectangle {
    id: root
    property string text: app.t["LIVE"]
    property bool large: false
    implicitWidth: content.implicitWidth + (large ? 26 : 18)
    implicitHeight: large ? 34 : 24
    radius: Theme.radiusS
    color: Theme.liveBackground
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
        }
        Text {
            text: root.text
            color: Theme.liveText
            font.pixelSize: root.large ? 16 : 13
            font.weight: Font.Bold
            font.letterSpacing: 0.5
            anchors.verticalCenter: parent.verticalCenter
        }
    }
}
