pragma Singleton
import QtQuick

QtObject {
    readonly property color background: "#0b0a1c"
    readonly property color background2: "#120e2a"
    readonly property color panel: "#110e26"
    readonly property color card: "#17142f"
    readonly property color cardHover: "#1d1939"
    readonly property color border: "#272149"
    readonly property color accent: "#7454ff"
    readonly property color accentLight: "#8f72ff"
    readonly property color accentDark: "#4c35c4"
    readonly property color text: "#ffffff"
    readonly property color textSoft: "#d6d2f0"
    readonly property color muted: "#a9a4c9"
    readonly property color error: "#ff5d7a"
    readonly property color live: "#ff4f8b"
    readonly property color newText: "#7dffc4"
    readonly property color newBackground: "#0f3b2c"
    readonly property color warnText: "#ffcb52"
    readonly property color warnBackground: "#2e2410"
    readonly property color warnBorder: "#c79a2c"
    readonly property color sceneText: "#cdbdff"
    readonly property color sceneBackground: "#2a2160"
    readonly property color videoText: "#8fd3ff"
    readonly property color videoBackground: "#11304b"

    readonly property string iconDir: Qt.resolvedUrl("icons/")
    function icon(name) { return iconDir + name + ".svg" }
}
