import QtQuick
import org.kde.plasma.plasmoid

// Draws nothing and makes Plasma's desktop window transparent: the wallpaper runs in its own window below it.
WallpaperItem {
    id: root
    readonly property var host: root.Window.window
    readonly property bool onDesktop: !!host && String(host).includes("DesktopView")   // not in the settings preview

    Binding {
        target: root.onDesktop ? root.host : null
        property: "color"
        value: "transparent"
        when: root.onDesktop
        restoreMode: Binding.RestoreBindingOrValue
    }
}
