"""KDE tezkor tugmalari: o'qish, bandligini tekshirish, yozish (Tizim sozlamalaridagi bilan bir xil joy)."""
import dbus

DASTUR = "ekran-tarjima.desktop"
AMALLAR = {"_launch": ("Ochish va yopish", "Pastdagi panel chiqadi, yana bossangiz dastur yopiladi"),
           "asl": ("Darhol tarjima qilish", "Dasturni ochib, ekranni birdan tarjima qiladi. "
                                            "Yana bossangiz asl matn qaytadi"),
           "matn": ("Matn tarjimasi", "Matn yozib yoki joylab tarjima qilinadigan oynani ochadi")}
XATO = dbus.exceptions.DBusException


def _x():
    return dbus.Interface(dbus.SessionBus().get_object("org.kde.kglobalaccel", "/kglobalaccel"),
                          "org.kde.KGlobalAccel")


def _id(amal):
    nom = AMALLAR[amal][0] if amal != "_launch" else "Ekran tarjimoni"
    return dbus.Array([DASTUR, amal, "Ekran tarjimoni", nom], signature="s")


def _ketma(k):
    return dbus.Struct([dbus.Array([k, 0, 0, 0], signature="i")], signature="ai")


def oqi(amal):
    """Hozirgi tugma (Qt kodi) yoki 0."""
    j = _x().shortcutKeys(_id(amal), timeout=3)
    return int(j[0][0][0]) if j and j[0][0] else 0


def band(k):
    """Tugma boshqa dasturniki bo'lsa, o'sha amalning nomi."""
    for i in _x().globalShortcutsByKey(_ketma(k), dbus.Struct([0], signature="i"), timeout=3):
        if DASTUR not in i[:6]:
            return tuple(map(str, i[:6]))
    return None


def yoz(amal, k):
    """k=0: tugmani olib tashlash. KDE qabul qilmasa ValueError."""
    x = _x()
    x.doRegister(_id(amal), timeout=3)
    # setForeignShortcutKeys yozadi-yu, tugmani faollashtirmaydi: shuning uchun SetPresent | NoAutoloading
    j = x.setShortcutKeys(_id(amal), dbus.Array([_ketma(k)] if k else [], signature="(ai)"),
                          dbus.UInt32(6), timeout=3)
    if k and (not j or int(j[0][0][0]) != k):
        raise ValueError("KDE bu tugmani qabul qilmadi")
