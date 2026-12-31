// SPDX-License-Identifier: MIT
// Original sample window for the classic look recordings. Drag it by its title bar.
import QtQuick
import Quickshell
ShellRoot { FloatingWindow {
  id: w
  readonly property string label: Quickshell.env("NIRIFX_LABEL")
  readonly property color hue: Quickshell.env("NIRIFX_COLOR")
  title: label; implicitWidth: 520; implicitHeight: 360; color: "#1c1f33"
  Rectangle { id: bar; width: parent.width; height: 38; color: "#2b2f4c"
    Row { x: 14; anchors.verticalCenter: parent.verticalCenter; spacing: 8
      Repeater { model: ["#ff7a6b","#ffc857","#5fd38d"]; Rectangle { required property string modelData; width: 12; height: 12; radius: 6; color: modelData } } }
    Text { anchors.centerIn: parent; text: w.label; color: "#dfe3ff"; font.pixelSize: 14 }
    MouseArea { anchors.fill: parent; onPressed: w.startSystemMove() } }
  Column { x: 16; y: 56; width: 96; spacing: 18
    Repeater { model: 6; Row { required property int index; spacing: 9
      Rectangle { width: 13; height: 13; radius: 4; color: ["#8f9bff","#ff9f7a","#5fd38d","#ffc857","#6cc7ff","#e48bd0"][parent.index] }
      Rectangle { y: 4; width: 56 - parent.index * 5; height: 5; radius: 3; color: "#565c86" } } } }
  Rectangle { x: 128; y: 54; width: parent.width - 144; height: (parent.height - 54) * 0.56; clip: true; radius: 10
    gradient: Gradient { orientation: Gradient.Horizontal; GradientStop { position: 0; color: Qt.darker(w.hue, 1.7) } GradientStop { position: 1; color: Qt.lighter(w.hue, 1.25) } }
    Rectangle { x: parent.width * .72; y: parent.height * .16; width: 54; height: 54; radius: 27; color: "#ffe3a3" }
    Repeater { model: 4; Rectangle { required property int index; width: 230; height: 230; rotation: 45; x: -60 + index * parent.width * .3; y: parent.height * .62 + (index % 2) * 26; color: Qt.darker(w.hue, 2.2 + index * .2) } }
    Text { x: 18; y: 14; text: "Golden hour"; color: "white"; font.pixelSize: 24; font.bold: true } }
  Row { x: 128; y: 54 + (parent.height - 54) * 0.56 + 14; spacing: 12
    Repeater { model: ["#1f8a83","#3d6fd6","#c2528b"]; Rectangle { required property string modelData; width: (w.width - 168) / 3; height: 62; radius: 9; color: modelData
      Rectangle { x: 12; y: 16; width: parent.width * .5; height: 6; radius: 3; color: "#e8ffffff" } Rectangle { x: 12; y: 32; width: parent.width * .34; height: 5; radius: 3; color: "#90ffffff" } } } }
  Column { x: 128; anchors.bottom: parent.bottom; anchors.bottomMargin: 12; spacing: 8
    Repeater { model: ["#9aa5ff","#5fd38d"]; Rectangle { required property string modelData; required property int index; width: (w.width - 150) * (.8 - index * .25); height: 6; radius: 3; color: modelData } } }
} }
