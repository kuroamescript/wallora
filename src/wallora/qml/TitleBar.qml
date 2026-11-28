import QtQuick
import QtQuick.Effects

// Custom title bar: logo, name, tabs, window buttons – draggable
Item {
    id: root
    property var window
    property int tab: 0
    implicitHeight: 82

    DragHandler {
        target: null
        onActiveChanged: if (active) root.window.startSystemMove()
    }
    TapHandler {
        onDoubleTapped: root.window.visibility === Window.Maximized ? root.window.showNormal() : root.window.showMaximized()
    }

    Row {
        anchors.left: parent.left
        anchors.leftMargin: 22
        anchors.verticalCenter: parent.verticalCenter
        spacing: 14
        SvgIcon { name: "minimize"; size: 16; color: Theme.muted; anchors.verticalCenter: parent.verticalCenter }
        Image {
            width: 50; height: 50
            anchors.verticalCenter: parent.verticalCenter
            source: assetsUrl + "/wallora-128.png"
            sourceSize: Qt.size(100, 100)
            smooth: true
        }
        Text {
            text: "Wallora"
            color: Theme.text
            font.pixelSize: 24
            font.weight: Font.Bold
            anchors.verticalCenter: parent.verticalCenter
        }
    }

    Row {
        anchors.left: parent.left
        anchors.leftMargin: 426
        anchors.verticalCenter: parent.verticalCenter
        spacing: 20
        Repeater {
            model: [["image", app.t["Wallpapers"]], ["gear", app.t["Settings"]]]
            delegate: Item {
                id: tabItem
                required property var modelData
                required property int index
                readonly property bool active: root.tab === index
                width: label.implicitWidth + 64
                height: 58
                RectangularShadow {
                    anchors.fill: tabBackground; visible: tabItem.active; radius: tabBackground.radius; blur: 18
                    color: Qt.rgba(0.45, 0.33, 1, 0.45)
                }
                Rectangle {
                    id: tabBackground
                    anchors.fill: parent
                    radius: 12
                    visible: tabItem.active || tabMouse.containsMouse
                    color: tabItem.active ? "#4a36b8" : Theme.card
                    border.width: tabItem.active ? 1 : 0
                    border.color: Theme.accentLight
                }
                Row {
                    id: label
                    anchors.centerIn: parent
                    spacing: 14
                    SvgIcon { name: tabItem.modelData[0]; size: 28; anchors.verticalCenter: parent.verticalCenter
                              color: tabItem.active ? Theme.text : Theme.textSoft }
                    Text { text: tabItem.modelData[1]; font.pixelSize: 20; anchors.verticalCenter: parent.verticalCenter
                           color: tabItem.active ? Theme.text : Theme.textSoft }
                }
                MouseArea { id: tabMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: root.tab = tabItem.index }
            }
        }
    }

    Row {
        anchors.right: parent.right
        anchors.rightMargin: 22
        anchors.verticalCenter: parent.verticalCenter
        spacing: 6
        Repeater {
            model: ["minimize", "maximize", "close"]
            delegate: Rectangle {
                id: windowButton
                required property string modelData
                width: 46; height: 40; radius: 8
                color: buttonMouse.containsMouse ? (modelData === "close" ? "#c4304e" : Theme.cardHover) : "transparent"
                SvgIcon { anchors.centerIn: parent; name: windowButton.modelData; size: 20; color: Theme.textSoft }
                MouseArea {
                    id: buttonMouse
                    anchors.fill: parent
                    hoverEnabled: true
                    onClicked: {
                        if (windowButton.modelData === "minimize") root.window.showMinimized()
                        else if (windowButton.modelData === "maximize")
                            root.window.visibility === Window.Maximized ? root.window.showNormal() : root.window.showMaximized()
                        else root.window.close()
                    }
                }
            }
        }
    }
}
