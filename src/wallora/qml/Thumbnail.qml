import QtQuick

// Rounded preview: animated for .gif, still image otherwise.
// Corners deliberately WITHOUT a layer/MultiEffect mask: that stayed blank in list rows created
// while scrolling. Instead a border in the background colour covers the corners.
Item {
    id: root
    property string source
    property int radius: 10
    property bool playing: true
    property color cornerColor: Theme.card   // colour directly behind the thumbnail
    readonly property bool animated: source.toLowerCase().endsWith(".gif")

    Rectangle { anchors.fill: parent; radius: root.radius; color: Theme.card }

    AnimatedImage {
        anchors.fill: parent
        visible: root.animated
        source: root.animated ? root.source : ""
        fillMode: Image.PreserveAspectCrop
        playing: root.animated && root.playing && root.visible
        asynchronous: true
    }
    Image {
        anchors.fill: parent
        visible: !root.animated
        source: root.animated ? "" : root.source
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
        sourceSize.width: root.width * 2
    }

    // Inner edge = rounded image rectangle. The border extends `overlap` outwards so its outer arc
    // reliably covers the sharp image corners (needs overlap ≥ radius·(√2−1)).
    Rectangle {
        readonly property int overlap: Math.ceil(root.radius * 0.42) + 1
        anchors.fill: parent
        anchors.margins: -overlap
        radius: root.radius + overlap
        color: "transparent"
        border.width: overlap
        border.color: root.cornerColor
    }
}
