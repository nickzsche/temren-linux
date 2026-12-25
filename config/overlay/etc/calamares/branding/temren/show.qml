import QtQuick

Rectangle {
    id: p
    color: "#07090D"
    property int idx: 0
    function onActivate() { idx = 0; timer.start() }
    function onLeave() { timer.stop() }
    readonly property bool tr: Qt.locale().name.substring(0, 2) === "tr"
    property var items: [
        { img: "slide-1.png", t: tr ? "Dövülüyor" : "Being forged",
          d: tr ? "Sistem diske kopyalanıyor. Tam araç seti büyük olduğu için bu adım zaman alır." : "The system is being copied to disk. The full tool set is large, so this step takes a while." },
        { img: "slide-2.png", t: tr ? "Araçların hazır" : "Your tools, ready",
          d: tr ? "Keşif, web, parola, kablosuz, tersine mühendislik ve adli bilişim araçları menüde kategorilere ayrılmış durumda." : "Recon, web, password, wireless, reversing and forensics tools are sorted by category in the menu." },
        { img: "slide-3.png", t: tr ? "İzin al, sonra test et" : "Get permission, then test",
          d: tr ? "Bu araçları yalnızca sana ait ya da yazılı izin aldığın sistemlerde kullan." : "Use these tools only on systems you own or have written permission to test." },
        { img: "slide-4.png", t: tr ? "Sessiz başlar" : "Quiet by default",
          d: tr ? "Ağ servisleri kapalı gelir. İhtiyacın olanı systemctl ile kendin açarsın." : "Network services ship disabled. Turn on what you need with systemctl." }
    ]
    Timer { id: timer; interval: 12000; repeat: true; onTriggered: p.idx = (p.idx + 1) % p.items.length }
    Repeater {
        model: p.items
        Image {
            anchors.fill: parent; source: modelData.img; fillMode: Image.PreserveAspectCrop
            opacity: index === p.idx ? 1 : 0
            Behavior on opacity { NumberAnimation { duration: 700 } }
        }
    }
    Column {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 32 }
        spacing: 8
        Text { text: p.items[p.idx].t; color: "#FFFFFF"; font.pixelSize: 26; font.weight: Font.DemiBold }
        Text { text: p.items[p.idx].d; color: "#C3CBD4"; font.pixelSize: 15; wrapMode: Text.WordWrap; width: Math.min(parent.width, 640) }
    }
}
