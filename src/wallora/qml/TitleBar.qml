import QtQuick

// Top strip: logo, name and window buttons. Draggable. Navigation lives in the sidebar.
Item {
    id: root
    property var window
    implicitHeight: 60

    DragHandler {
        target: null
        onActiveChanged: if (active) root.window.startSystemMove()
    }
    TapHandler {
        onDoubleTapped: root.window.visibility === Window.Maximized ? root.window.showNormal() : root.window.showMaximized()
    }

    Row {
        anchors.left: parent.left
        anchors.leftMargin: 20
        anchors.verticalCenter: parent.verticalCenter
        spacing: 12
        Image {
            width: 36; height: 36
            anchors.verticalCenter: parent.verticalCenter
            source: assetsUrl + "/wallora-128.png"
            sourceSize: Qt.size(72, 72)
            smooth: true
        }
        Text {
            text: "Wallora"
            color: Theme.text
            font.pixelSize: 20
            font.weight: Font.Bold
            anchors.verticalCenter: parent.verticalCenter
        }
    }

    Row {
        anchors.right: parent.right
        anchors.rightMargin: 16
        anchors.verticalCenter: parent.verticalCenter
        spacing: 4
        Repeater {
            model: ["minimize", "maximize", "close"]
            delegate: Rectangle {
                id: windowButton
                required property string modelData
                width: 46; height: 36; radius: Theme.radiusS
                color: buttonMouse.containsMouse ? (modelData === "close" ? Theme.danger : Theme.cardHover) : "transparent"
                SvgIcon { anchors.centerIn: parent; name: windowButton.modelData; size: 20; color: Theme.textSoft }
                Clickable { label: modelData === "minimize" ? app.t["Minimize"] : modelData === "maximize" ? app.t["Maximize"] : app.t["Close"];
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
