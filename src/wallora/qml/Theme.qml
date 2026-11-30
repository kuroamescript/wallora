pragma Singleton
import QtQuick

// One neutral base, one accent (the violet of the app icon), and semantic status colours.
// Use these tokens; never write hex values in the other QML files.
QtObject {
    readonly property color background: "#0e0e13"
    readonly property color panel: "#15151c"
    readonly property color card: "#1b1b24"
    readonly property color cardHover: "#242431"
    readonly property color border: "#2b2b38"
    readonly property color borderHover: "#44445a"
    readonly property color scrollbar: "#3a3a52"
    readonly property color scrim: Qt.rgba(0.02, 0.02, 0.03, 0.72)

    readonly property color accent: "#7454ff"
    readonly property color accentHover: "#8464ff"
    readonly property color accentDark: "#5a3ee6"
    readonly property color accentLight: "#9a85ff"
    readonly property color accentText: "#ffffff"

    readonly property color text: "#f4f4f8"
    readonly property color textSoft: "#c9c9d6"
    readonly property color muted: "#9a9aae"
    readonly property color favorite: "#ff6fa8"

    readonly property color live: "#ff4f8b"
    readonly property color liveBackground: "#2a1420"
    readonly property color liveText: "#ffe1ea"
    readonly property color liveMuted: "#e7b6c8"
    readonly property color newText: "#7dffc4"
    readonly property color newBackground: "#0f3b2c"
    readonly property color warnText: "#ffcb52"
    readonly property color warnBackground: "#2e2410"
    readonly property color warnBorder: "#c79a2c"
    readonly property color warnSoft: "#ffe7b0"
    readonly property color warnMuted: "#d8c38f"
    readonly property color warnHover: "#4a3a18"
    readonly property color error: "#ff5d7a"
    readonly property color errorBackground: "#3a1424"
    readonly property color errorBorder: "#5a2a3c"
    readonly property color errorSoft: "#ffd0da"
    readonly property color errorText: "#ffc2ce"
    readonly property color danger: "#c4304e"
    readonly property color dangerPressed: "#9e2740"

    readonly property int radiusS: 6
    readonly property int radiusM: 10
    readonly property int radiusL: 16

    readonly property string iconDir: Qt.resolvedUrl("icons/")
    function icon(name) { return iconDir + name + ".svg" }
}
