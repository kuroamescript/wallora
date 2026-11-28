import QtQuick
import QtQuick.Effects

// SVG icon from qml/icons, tinted with `color`
Item {
    id: root
    property string name
    property color color: Theme.text
    property int size: 22
    implicitWidth: size
    implicitHeight: size

    Image {
        id: image
        anchors.fill: parent
        source: root.name ? Theme.icon(root.name) : ""
        sourceSize: Qt.size(root.size * 2, root.size * 2)
        visible: false
    }
    MultiEffect {
        anchors.fill: parent
        source: image
        colorization: 1.0
        colorizationColor: root.color
        brightness: 1.0
    }
}
