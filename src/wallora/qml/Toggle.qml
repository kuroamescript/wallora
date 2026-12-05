import QtQuick

// On/off switch. label is what a screen reader announces.
Rectangle {
    id: toggle
    property bool checked
    property string label: ""
    signal toggled()
    width: 58; height: 32; radius: 16
    color: checked ? Theme.accent : Theme.border
    border.color: checked ? Theme.accentLight : Theme.border
    Rectangle {
        width: 24; height: 24; radius: 12; y: 4
        x: toggle.checked ? toggle.width - width - 4 : 4
        color: Theme.text
        Behavior on x { NumberAnimation { duration: 120 } }
    }
    Clickable { label: toggle.label; checkable: true; checked: toggle.checked; anchors.fill: parent; onClicked: toggle.toggled() }
}
