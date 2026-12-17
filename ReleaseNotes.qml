import QtQuick
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import qs.Commons as Commons
import qs.Ui

BarWidget {
  id: root
  moduleName: "sumoward.release-notes"

  // Financial Times-inspired panel palette: salmon paper, ink text,
  // claret and teal accents, clean rules, Georgia display headings.
  // The bar widget itself stays with the Omarchy theme; theme status
  // colours are kept only for warning semantics (breaking changes).
  readonly property color ftPaper: "#fff1e5"
  readonly property color ftCard: "#fff7ef"
  readonly property color ftInk: "#33302e"
  readonly property color ftMuted: "#66605c"
  readonly property color ftClaret: "#990f3d"
  readonly property color ftTeal: "#0d7680"
  readonly property color ftRule: "#ccc1b7"
  readonly property string ftSerif: "Georgia"

  readonly property string program: decodeURIComponent(Qt.resolvedUrl("omarchy-release-notes").toString().replace(/^file:\/\//, ""))
  readonly property string cachePath: (Quickshell.env("XDG_CACHE_HOME") || Quickshell.env("HOME") + "/.cache") + "/omarchy-release-notes/releases.json"

  property var statusData: null
  property bool popupOpen: false
  property bool refreshPending: false
  property bool busy: false
  property bool hasError: false

  readonly property string installedVersion: statusData && statusData.installed_version ? statusData.installed_version : "unknown"
  readonly property string latestVersion: statusData && statusData.latest_version ? statusData.latest_version : "unknown"
  readonly property int pendingCount: statusData && statusData.pending_count !== undefined ? Number(statusData.pending_count) : 0
  readonly property int breakingCount: statusData && statusData.breaking_count !== undefined ? Number(statusData.breaking_count) : 0
  readonly property bool upToDate: statusData !== null ? Boolean(statusData.up_to_date) : false
  readonly property var breakingList: statusData && statusData.breaking ? statusData.breaking : []
  readonly property var highlightsList: statusData && statusData.highlights ? statusData.highlights : []
  readonly property var fixesList: statusData && statusData.fixes ? statusData.fixes : []

  implicitWidth: button.implicitWidth
  implicitHeight: button.implicitHeight

  function refresh(forceRefresh) {
    if (statusProcess.running) {
      refreshPending = true
      return
    }
    var args = ["status", "--json"]
    if (forceRefresh) args.push("--refresh")
    busy = Boolean(forceRefresh)
    statusProcess.command = [root.program].concat(args)
    statusProcess.running = true
    refreshTimeoutTimer.restart()
  }

  function runAction(args) {
    if (actionProcess.running) return
    actionProcess.command = [root.program].concat(args)
    actionProcess.running = true
  }

  Component.onCompleted: refresh(false)

  FileView {
    path: root.statusData === null ? "" : root.cachePath
    watchChanges: true
    printErrors: false
    onFileChanged: reload()
    onLoaded: root.refresh(false)
  }

  Timer {
    interval: 1800000
    repeat: true
    running: true
    onTriggered: root.refresh(false)
  }

  Timer {
    id: refreshTimeoutTimer
    interval: 20000
    repeat: false
    onTriggered: {
      if (!statusProcess.running) return
      statusProcess.running = false
      root.busy = false
      root.hasError = true
      if (root.refreshPending) {
        root.refreshPending = false
        Qt.callLater(function() { root.refresh(false) })
      }
    }
  }

  Process {
    id: statusProcess
    command: [root.program, "status", "--json"]
    stdout: StdioCollector {
      onStreamFinished: {
        if (!text.trim()) return
        try {
          root.statusData = JSON.parse(text)
          root.hasError = Boolean(root.statusData.error && !root.statusData.latest_version)
        } catch (err) {
          root.hasError = true
        }
      }
    }
    onExited: function(exitCode) {
      refreshTimeoutTimer.stop()
      root.busy = false
      if (exitCode !== 0) root.hasError = true
      if (root.refreshPending) {
        root.refreshPending = false
        Qt.callLater(function() { root.refresh(false) })
      }
    }
  }

  Process {
    id: actionProcess
    onExited: function(exitCode) {
      if (exitCode !== 0) root.hasError = true
    }
  }

  WidgetButton {
    id: button
    anchors.fill: parent
    bar: root.bar
    text: {
      if (root.busy) return "Checking..."
      if (root.statusData && root.statusData.bar_text) return root.statusData.bar_text
      return "Release Notes"
    }
    dimmed: root.upToDate && root.breakingCount === 0
    fixedHeight: vertical ? labelWidth + 16 : -1
    textRotation: vertical ? 90 : 0
    tooltipText: root.statusData && root.statusData.tooltip
      ? root.statusData.tooltip
      : "Omarchy Release Notes. Left-click for summary, right-click to open GitHub Releases."
    onPressed: function(mouseButton) {
      if (mouseButton === Qt.RightButton) {
        root.runAction(["open"])
      } else {
        root.popupOpen = !root.popupOpen
        if (root.popupOpen) root.refresh(false)
      }
    }
  }

  PopupWindow {
    id: popup
    visible: root.popupOpen
    anchor.item: button
    anchor.edges: Edges.Bottom
    anchor.gravity: Edges.Bottom
    implicitWidth: 420
    implicitHeight: Math.min(584, panelContent.implicitHeight + 28)
    color: "transparent"

    Rectangle {
      anchors.fill: parent
      radius: Math.min(Commons.Style.cornerRadius || 2, 3)
      color: root.ftPaper
      border.width: 1
      border.color: root.ftRule

      ColumnLayout {
        id: panelContent
        anchors.fill: parent
        anchors.margins: 14
        spacing: 10

        Rectangle {
          Layout.fillWidth: true
          height: 3
          color: root.ftClaret
        }

        RowLayout {
          Layout.fillWidth: true
          spacing: 8

          Text {
            text: "Omarchy Release Notes"
            color: root.ftInk
            font.family: root.ftSerif
            font.pixelSize: Commons.Style.fontBaseSize + 4
            font.bold: true
            Layout.fillWidth: true
          }

          Rectangle {
            radius: 2
            color: root.breakingCount > 0 ? Commons.Color.warning : (root.upToDate ? root.ftTeal : root.ftClaret)
            border.width: 1
            border.color: root.breakingCount > 0 ? Commons.Color.warning : root.ftRule
            implicitWidth: badgeText.implicitWidth + 14
            implicitHeight: badgeText.implicitHeight + 6

            Text {
              id: badgeText
              anchors.centerIn: parent
              text: root.breakingCount > 0
                ? (root.breakingCount + " config/breaking")
                : (root.upToDate ? "Up to date" : (root.pendingCount + " pending"))
              color: root.breakingCount > 0 ? root.ftInk : root.ftPaper
              font.family: Commons.Style.fontFamily
              font.pixelSize: Commons.Style.fontBaseSize - 2
              font.bold: true
            }
          }
        }

        Rectangle {
          Layout.fillWidth: true
          height: 1
          color: root.ftRule
        }

        Rectangle {
          Layout.fillWidth: true
          implicitHeight: versionGrid.implicitHeight + 14
          radius: 2
          color: root.ftCard
          border.width: 1
          border.color: root.ftRule

          GridLayout {
            id: versionGrid
            anchors.fill: parent
            anchors.margins: 8
            columns: 2
            columnSpacing: 12
            rowSpacing: 4

            Text {
              text: "Installed"
              color: root.ftMuted
              font.family: Commons.Style.fontFamily
              font.pixelSize: Commons.Style.fontBaseSize - 1
            }
            Text {
              text: root.installedVersion
              color: root.ftInk
              font.family: root.ftSerif
              font.pixelSize: Commons.Style.fontBaseSize - 1
              font.bold: true
              horizontalAlignment: Text.AlignRight
              Layout.fillWidth: true
            }

            Text {
              text: "Latest Release"
              color: root.ftMuted
              font.family: Commons.Style.fontFamily
              font.pixelSize: Commons.Style.fontBaseSize - 1
            }
            Text {
              text: root.latestVersion
              color: root.upToDate ? root.ftTeal : root.ftClaret
              font.family: root.ftSerif
              font.pixelSize: Commons.Style.fontBaseSize - 1
              font.bold: true
              horizontalAlignment: Text.AlignRight
              Layout.fillWidth: true
            }
          }
        }

        Rectangle {
          visible: root.breakingList.length > 0
          Layout.fillWidth: true
          implicitHeight: breakingCol.implicitHeight + 14
          radius: 2
          color: root.ftCard
          border.width: 1
          border.color: Commons.Color.warning

          ColumnLayout {
            id: breakingCol
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: 8
            spacing: 4

            Text {
              text: "Breaking & Config-Affecting Changes"
              color: root.ftClaret
              font.family: root.ftSerif
              font.pixelSize: Commons.Style.fontBaseSize
              font.bold: true
            }

            Repeater {
              model: root.breakingList.slice(0, 5)
              Text {
                required property var modelData
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: "• [" + modelData.tag + "] " + modelData.text
                color: root.ftInk
                font.family: Commons.Style.fontFamily
                font.pixelSize: Commons.Style.fontBaseSize - 2
              }
            }
          }
        }

        Text {
          text: root.pendingCount > 0 ? "User-Facing Highlights (Pending)" : "Latest Release Highlights"
          color: root.ftInk
          font.family: root.ftSerif
          font.pixelSize: Commons.Style.fontBaseSize
          font.bold: true
        }

        Rectangle {
          Layout.fillWidth: true
          implicitHeight: Math.max(48, Math.min(180, highlightsCol.implicitHeight + 14))
          radius: 2
          color: root.ftCard
          border.width: 1
          border.color: root.ftRule
          clip: true

          ColumnLayout {
            id: highlightsCol
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: 8
            spacing: 4

            Text {
              visible: root.highlightsList.length === 0 && root.fixesList.length === 0
              text: root.hasError ? "Unable to reach GitHub Releases (offline or rate-limited)." : "No structured bullet items in release notes."
              color: root.hasError ? root.ftClaret : root.ftMuted
              font.family: Commons.Style.fontFamily
              font.pixelSize: Commons.Style.fontBaseSize - 2
              wrapMode: Text.WordWrap
              Layout.fillWidth: true
            }

            Repeater {
              model: root.highlightsList.slice(0, 6)
              Text {
                required property var modelData
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: "• [" + modelData.tag + "] " + modelData.text
                color: root.ftInk
                font.family: Commons.Style.fontFamily
                font.pixelSize: Commons.Style.fontBaseSize - 2
              }
            }

            Repeater {
              model: root.highlightsList.length < 4 ? root.fixesList.slice(0, 3) : []
              Text {
                required property var modelData
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: "• [" + modelData.tag + "] " + modelData.text
                color: root.ftMuted
                font.family: Commons.Style.fontFamily
                font.pixelSize: Commons.Style.fontBaseSize - 2
              }
            }
          }
        }

        RowLayout {
          Layout.fillWidth: true
          spacing: 8

          Rectangle {
            Layout.fillWidth: true
            implicitHeight: 32
            radius: 2
            color: root.ftClaret
            border.width: 1
            border.color: root.ftClaret

            Text {
              anchors.centerIn: parent
              text: "Open Releases"
              color: root.ftPaper
              font.family: Commons.Style.fontFamily
              font.pixelSize: Commons.Style.fontBaseSize - 1
              font.bold: true
            }

            MouseArea {
              anchors.fill: parent
              cursorShape: Qt.PointingHandCursor
              onClicked: root.runAction(["open"])
            }
          }

          Rectangle {
            Layout.fillWidth: true
            implicitHeight: 32
            radius: 2
            color: root.ftCard
            border.width: 1
            border.color: root.ftTeal

            Text {
              anchors.centerIn: parent
              text: "Run Update"
              color: root.ftTeal
              font.family: Commons.Style.fontFamily
              font.pixelSize: Commons.Style.fontBaseSize - 1
            }

            MouseArea {
              anchors.fill: parent
              cursorShape: Qt.PointingHandCursor
              onClicked: {
                root.popupOpen = false
                root.runAction(["update"])
              }
            }
          }

          Rectangle {
            implicitWidth: 74
            implicitHeight: 32
            radius: 2
            color: root.ftCard
            border.width: 1
            border.color: root.ftRule

            Text {
              anchors.centerIn: parent
              text: root.busy ? "..." : "Refresh"
              color: root.busy ? root.ftMuted : root.ftInk
              font.family: Commons.Style.fontFamily
              font.pixelSize: Commons.Style.fontBaseSize - 1
            }

            MouseArea {
              anchors.fill: parent
              enabled: !root.busy
              cursorShape: Qt.PointingHandCursor
              onClicked: root.refresh(true)
            }
          }
        }
      }
    }
  }
}
