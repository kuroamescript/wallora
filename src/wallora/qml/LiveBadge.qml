import QtQuick

// "LIVE" as a word: the wallpaper is playing on the desktop right now
Text {
    property bool large: false
    text: app.t["LIVE"]
    color: Theme.live
    font.pixelSize: large ? 16 : 14
    font.weight: Font.Bold
    font.letterSpacing: 0.5
}
