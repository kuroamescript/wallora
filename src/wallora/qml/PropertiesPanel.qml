import QtQuick
import QtQuick.Controls
import QtQuick.Dialogs

// The settings a wallpaper brings along (switches, sliders, colours, choices, text), tried out on the live preview
Rectangle {
    id: root
    signal closeRequested()

    // Read once here: every row reads these instead of asking the backend again
    readonly property var items: app.propertyItems
    readonly property var states: app.propertyState
    // While the list switches to another wallpaper, a row may briefly have no state yet: show its default
    function current(entry) { return states[entry.key] !== undefined ? states[entry.key].value : entry.value }
    function shown(key) { return states[key] === undefined || states[key].visible }

    // Keyboard focus inside the list scrolls the focused row into view
    function reveal(item) {
        const top = item.mapToItem(rows, 0, 0).y
        if (top < scroller.contentY)
            scroller.contentY = top
        else if (top + item.height > scroller.contentY + scroller.height)
            scroller.contentY = top + item.height - scroller.height
    }

    function pickColor(entry) {
        colorDialog.key = entry.key
        colorDialog.title = app.t["Color for “%1”"].arg(entry.label)
        colorDialog.selectedColor = current(entry)
        colorDialog.open()
    }

    // A label on the left that wraps, the control on the right
    component Labelled: Item {
        id: labelled
        property string text
        property real controlWidth
        default property alias control: slot.data
        height: Math.max(56, label.implicitHeight + 24)
        Text {
            id: label
            width: parent.width - labelled.controlWidth - 16
            anchors.verticalCenter: parent.verticalCenter
            text: labelled.text
            textFormat: Text.PlainText
            wrapMode: Text.WordWrap
            color: Theme.text
            font.pixelSize: 17
        }
        Item { id: slot; anchors.right: parent.right; width: labelled.controlWidth; height: parent.height }
    }

    radius: Theme.radiusL
    color: Theme.panel
    border.color: Theme.border
    Keys.onEscapePressed: root.closeRequested()

    Text {
        id: title
        x: 24; y: 20
        text: app.t["Customize"]
        color: Theme.text
        font.pixelSize: 24
        font.weight: Font.Bold
    }
    Text {
        anchors.right: parent.right
        anchors.rightMargin: 24
        anchors.verticalCenter: title.verticalCenter
        text: app.t["Close"]
        color: closeMouse.containsMouse ? Theme.text : Theme.textSoft
        font.pixelSize: 17
        font.underline: closeMouse.containsMouse
        Clickable { id: closeMouse; label: app.t["Close"]; anchors.fill: parent; onClicked: root.closeRequested() }
    }
    Text {
        id: hint
        x: 24
        anchors.top: title.bottom
        anchors.topMargin: 6
        width: parent.width - 48
        wrapMode: Text.WordWrap
        text: app.t["Changes play on your desktop right away. Apply keeps them, Cancel undoes them."]
        color: Theme.muted
        font.pixelSize: 15
    }
    // Music and sound settings stay silent while the screen's sound is off (Settings page): say so and offer the switch here
    Flow {
        id: soundNote
        x: 24
        anchors.top: hint.bottom
        anchors.topMargin: visible ? 10 : 0
        width: parent.width - 48
        height: visible ? implicitHeight : 0
        visible: root.items.length > 0 && !app.options.sound
        spacing: 12
        Text {
            text: app.t["Sound is off on this screen."]
            color: Theme.textSoft
            font.pixelSize: 15
        }
        Text {
            text: app.t["Turn sound on"]
            color: soundMouse.containsMouse ? Theme.text : Theme.accentLight
            font.pixelSize: 15
            font.underline: soundMouse.containsMouse
            opacity: app.busy ? 0.45 : 1
            Clickable { id: soundMouse; enabled: !app.busy; label: app.t["Turn sound on"]; anchors.fill: parent
                        onClicked: app.applyOptions({ sound: true }) }
        }
    }

    Flickable {
        id: scroller
        anchors.top: soundNote.bottom
        anchors.topMargin: 12
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: resetAction.top
        anchors.bottomMargin: 12
        contentHeight: rows.height
        clip: true
        boundsBehavior: Flickable.StopAtBounds
        enabled: !app.busy   // while Apply checks the wallpaper
        opacity: enabled ? 1 : 0.45
        ScrollBar.vertical: ScrollBar {
            id: scrollBar
            contentItem: Rectangle { implicitWidth: 4; radius: 2; color: Theme.scrollbar; visible: scrollBar.size < 1 }
        }

        Column {
            id: rows
            x: 24
            width: scroller.width - 48
            bottomPadding: 8

            Repeater {
                model: root.items
                delegate: FocusScope {
                    id: row
                    required property var modelData
                    readonly property var value: root.current(modelData)
                    width: rows.width
                    height: loader.height
                    visible: root.shown(modelData.key)
                    onActiveFocusChanged: if (activeFocus) root.reveal(row)

                    Loader {
                        id: loader
                        width: parent.width
                        sourceComponent: ({ group: heading, text: note, bool: switchRow, slider: sliderRow,
                                            color: colorRow, combo: comboRow, textinput: textRow })[row.modelData.type]
                    }

                    Component {
                        id: heading
                        Text {
                            topPadding: 20
                            bottomPadding: 4
                            text: row.modelData.label
                            textFormat: Text.PlainText
                            wrapMode: Text.WordWrap
                            color: Theme.text
                            font.pixelSize: 19
                            font.weight: Font.DemiBold
                        }
                    }
                    Component {
                        id: note
                        Text {
                            topPadding: 6
                            bottomPadding: 6
                            text: row.modelData.label
                            textFormat: Text.PlainText
                            wrapMode: Text.WordWrap
                            color: Theme.muted
                            font.pixelSize: 15
                        }
                    }
                    Component {
                        id: switchRow
                        Labelled {
                            text: row.modelData.label
                            controlWidth: 58
                            Toggle {
                                anchors.verticalCenter: parent.verticalCenter
                                checked: row.value === true
                                label: row.modelData.label
                                onToggled: app.setPropertyValue(row.modelData.key, row.value !== true)
                            }
                        }
                    }
                    Component {
                        id: sliderRow
                        Item {
                            id: sliderItem
                            property var dragged: undefined   // shown while the mouse is down, sent on release
                            readonly property real shownValue: dragged !== undefined ? dragged : row.value
                            height: sliderLabel.implicitHeight + 52
                            Text {
                                id: sliderLabel
                                y: 12
                                width: parent.width - valueText.width - 16
                                text: row.modelData.label
                                textFormat: Text.PlainText
                                wrapMode: Text.WordWrap
                                color: Theme.text
                                font.pixelSize: 17
                            }
                            Text {
                                id: valueText
                                anchors.right: parent.right
                                y: 12
                                text: Number(sliderItem.shownValue).toFixed(row.modelData.decimals)
                                color: Theme.textSoft
                                font.pixelSize: 17
                            }
                            ValueSlider {
                                anchors.bottom: parent.bottom
                                anchors.bottomMargin: 4
                                width: parent.width
                                from: row.modelData.min
                                to: row.modelData.max
                                step: row.modelData.step
                                value: sliderItem.shownValue
                                label: row.modelData.label
                                onMoved: v => sliderItem.dragged = v
                                onCommitted: v => { app.setPropertyValue(row.modelData.key, v); sliderItem.dragged = undefined }
                            }
                        }
                    }
                    Component {
                        id: colorRow
                        Labelled {
                            text: row.modelData.label
                            controlWidth: 64
                            Rectangle {
                                anchors.verticalCenter: parent.verticalCenter
                                width: 64; height: 34
                                radius: Theme.radiusS
                                color: row.value || "transparent"
                                // the border keeps a dark colour visible on the dark panel (3:1)
                                border.width: swatchMouse.containsMouse ? 2 : 1
                                border.color: swatchMouse.containsMouse ? Theme.text : Theme.muted
                                Clickable {
                                    id: swatchMouse
                                    anchors.fill: parent
                                    label: row.modelData.label + ": " + row.value
                                    onClicked: root.pickColor(row.modelData)
                                }
                            }
                        }
                    }
                    // Choices as words, the chosen one bold and underlined (like List / Grid above); no popup
                    Component {
                        id: comboRow
                        Item {
                            height: choiceLabel.implicitHeight + choices.height + 30
                            Text {
                                id: choiceLabel
                                y: 12
                                width: parent.width
                                text: row.modelData.label
                                textFormat: Text.PlainText
                                wrapMode: Text.WordWrap
                                color: Theme.text
                                font.pixelSize: 17
                            }
                            Flow {
                                id: choices
                                anchors.top: choiceLabel.bottom
                                anchors.topMargin: 10
                                width: parent.width
                                spacing: 22
                                Repeater {
                                    model: row.modelData.options
                                    delegate: Text {
                                        id: choice
                                        required property var modelData
                                        readonly property bool chosen: modelData.value === row.value
                                        width: Math.min(implicitWidth, choices.width)
                                        text: modelData.label
                                        textFormat: Text.PlainText
                                        wrapMode: Text.WordWrap
                                        font.pixelSize: 17
                                        font.weight: chosen ? Font.DemiBold : Font.Normal
                                        font.underline: chosen
                                        color: chosen || choiceMouse.containsMouse ? Theme.text : Theme.muted
                                        Clickable {
                                            id: choiceMouse
                                            anchors.fill: parent
                                            label: row.modelData.label + ": " + choice.modelData.label
                                            checkable: true
                                            checked: choice.chosen
                                            onClicked: app.setPropertyValue(row.modelData.key, choice.modelData.value)
                                        }
                                    }
                                }
                            }
                        }
                    }
                    Component {
                        id: textRow
                        Item {
                            height: textLabel.implicitHeight + 64
                            Text {
                                id: textLabel
                                y: 12
                                width: parent.width
                                text: row.modelData.label
                                textFormat: Text.PlainText
                                wrapMode: Text.WordWrap
                                color: Theme.text
                                font.pixelSize: 17
                            }
                            TextInput {
                                id: field
                                anchors.bottom: underline.top
                                anchors.bottomMargin: 6
                                width: parent.width
                                text: row.value || ""
                                color: Theme.text
                                font.pixelSize: 17
                                clip: true
                                selectByMouse: true
                                maximumLength: 1000
                                activeFocusOnTab: true
                                Accessible.name: row.modelData.label
                                onEditingFinished: if (text !== row.value) app.setPropertyValue(row.modelData.key, text)
                            }
                            Rectangle {
                                id: underline
                                anchors.bottom: parent.bottom
                                anchors.bottomMargin: 8
                                width: parent.width
                                height: field.activeFocus ? 2 : 1
                                color: field.activeFocus ? Theme.accent : Theme.muted   // an empty field has only this line
                            }
                        }
                    }
                }
            }
        }
    }

    Text {
        anchors.top: hint.bottom
        anchors.topMargin: 24
        x: 24
        width: parent.width - 48
        visible: root.items.length === 0
        wrapMode: Text.WordWrap
        text: app.t["This wallpaper has no settings Wallora can change."]
        color: Theme.textSoft
        font.pixelSize: 17
    }

    Text {
        id: resetAction
        anchors.left: parent.left
        anchors.leftMargin: 24
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 20
        visible: root.items.length > 0
        opacity: app.busy ? 0.45 : 1
        text: app.t["Reset to defaults"]
        color: resetMouse.containsMouse ? Theme.text : Theme.textSoft
        font.pixelSize: 17
        font.underline: resetMouse.containsMouse
        Clickable { id: resetMouse; enabled: !app.busy; label: app.t["Reset to defaults"]; anchors.fill: parent; onClicked: app.resetProperties() }
    }

    ColorDialog {
        id: colorDialog
        property string key
        onAccepted: app.setPropertyValue(key, selectedColor.toString())
    }
}
