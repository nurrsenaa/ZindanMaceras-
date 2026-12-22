import io
import json
import math
import os
import random
import struct
import sys
import zipfile
import pygame

pygame.init()
try:
    pygame.mixer.init(frequency=22050, size=-16, channels=1, buffer=512)
    SES_AKTIF = True
except Exception:
    SES_AKTIF = False

GENISLIK, YUKSEKLIK = 1024, 640
EKRAN = pygame.display.set_mode((GENISLIK, YUKSEKLIK))
pygame.display.set_caption("Zindan Macerası - Altın Madeni")
SAAT = pygame.time.Clock()
FPS = 60

PANEL_RENGI = (24, 20, 44)
YAZI_RENGI = (248, 250, 255)
YUMUSAK_YAZI = (205, 212, 240)
ALTIN_ACIK = (255, 225, 75)
ALTIN_KOYU = (195, 138, 18)
YESIL_RENGI = (52, 199, 108)
TURUNCU_RENGI = (255, 152, 46)
KIRMIZI_RENGI = (235, 68, 72)
MAVI_RENGI = (56, 168, 255)
MOR_RENGI = (162, 92, 245)
KILIT_RENGI = (72, 68, 98)

FONT_YOLU = "assets/font/Kenney Future.ttf"
KAYIT_DOSYASI = "save.json"
DUNGEON_ZIP = "kenney_tiny-dungeon.zip"
UI_ZIP = "kenney_ui-pack.zip"


def dalga_sesi_olustur(frekanslar, sure_sn, ses_siddeti=0.22, tip="sinus"):
    if not SES_AKTIF:
        return None
    sr = 22050
    n = int(sr * sure_sn)
    buf = bytearray()
    for i in range(n):
        t = i / sr
        progress = i / max(1, n)
        f = frekanslar[min(len(frekanslar) - 1, int(progress * len(frekanslar)))]
        faz = 2.0 * math.pi * f * t
        if tip == "kare":
            val = 1.0 if math.sin(faz) >= 0 else -1.0
        elif tip == "gurultu":
            val = random.uniform(-1.0, 1.0)
        else:
            val = math.sin(faz)
        zarf = math.sin(math.pi * progress) * ses_siddeti
        sample = int(max(-32767, min(32767, val * zarf * 32767)))
        buf.extend(struct.pack("<h", sample))
    return pygame.mixer.Sound(buffer=bytes(buf))


def muzik_dongusu_olustur(blok_no=1):
    if not SES_AKTIF:
        return None
    rng = random.Random(7000 + blok_no * 313)
    sr = 22050
    blok_gamlar = {
        1: [220.0, 261.63, 293.66, 329.63, 392.0, 440.0],
        2: [196.0, 246.94, 293.66, 329.63, 392.0, 493.88],
        3: [174.61, 220.0, 261.63, 349.23, 392.0, 440.0],
        4: [261.63, 329.63, 392.0, 523.25, 440.0, 392.0],
    }
    gam = blok_gamlar.get(blok_no, blok_gamlar[1])
    nota_sure = 0.28 + (blok_no % 2) * 0.04
    notalar = [gam[i % len(gam)] for i in range(8)] + [rng.choice(gam) for _ in range(4)]

    toplam_n = int(sr * nota_sure * len(notalar))
    buf = bytearray()
    for i in range(toplam_n):
        idx = int((i / sr) / nota_sure) % len(notalar)
        f = notalar[idx]
        local_t = (i % int(sr * nota_sure)) / (sr * nota_sure)
        zarf = math.sin(math.pi * local_t) * 0.065
        t = i / sr
        val = (
            math.sin(2.0 * math.pi * f * t) * 0.55
            + math.sin(2.0 * math.pi * (f * 0.5) * t) * 0.30
            + math.sin(2.0 * math.pi * (f * 1.5) * t) * 0.15
        )
        sample = int(max(-32767, min(32767, val * zarf * 32767)))
        buf.extend(struct.pack("<h", sample))
    return pygame.mixer.Sound(buffer=bytes(buf))


SESLER = {
    "kilic": dalga_sesi_olustur([520, 340, 200], 0.11, 0.22, "gurultu"),
    "yumruk": dalga_sesi_olustur([220, 130], 0.08, 0.18, "sinus"),
    "ok": dalga_sesi_olustur([720, 540, 360], 0.09, 0.19, "sinus"),
    "hasar": dalga_sesi_olustur([200, 140, 95], 0.17, 0.24, "sinus"),
    "al": dalga_sesi_olustur([660, 880, 1175], 0.12, 0.18, "sinus"),
    "zipla": dalga_sesi_olustur([290, 470], 0.10, 0.15, "sinus"),
    "kazan": dalga_sesi_olustur([523, 659, 784, 1046], 0.42, 0.22, "sinus"),
    "kaybet": dalga_sesi_olustur([330, 262, 196, 146], 0.45, 0.20, "sinus"),
    "muzik": None,
    "muzik_blok": None,
}
SESSIZ = False


def muzik_blok_no(bolum_no):
    if bolum_no <= 3:
        return 1
    if bolum_no <= 6:
        return 2
    if bolum_no <= 9:
        return 3
    return 4


def ses_cal(ad):
    if not SES_AKTIF or SESSIZ:
        return
    s = SESLER.get(ad)
    if s:
        s.play()


def muzik_ayarla_bolum(bolum_no=1):
    if not SES_AKTIF:
        return
    blok = muzik_blok_no(bolum_no)
    dosya_adaylari = [
        f"assets/music/bolum_{blok}.ogg",
        f"assets/music/bolum_{blok}.mp3",
        "assets/music/tema.ogg",
        "assets/music/tema.mp3",
    ]
    if SESSIZ:
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass
        if SESLER.get("muzik"):
            SESLER["muzik"].stop()
        return

    for yol in dosya_adaylari:
        if os.path.exists(yol):
            if SESLER.get("muzik"):
                SESLER["muzik"].stop()
            if SESLER.get("muzik_blok") != f"file:{blok}":
                try:
                    pygame.mixer.music.load(yol)
                    pygame.mixer.music.set_volume(0.35)
                    pygame.mixer.music.play(-1)
                    SESLER["muzik_blok"] = f"file:{blok}"
                    return
                except Exception:
                    pass

    if SESLER.get("muzik_blok") != blok or SESLER.get("muzik") is None:
        if SESLER.get("muzik"):
            SESLER["muzik"].stop()
        SESLER["muzik"] = muzik_dongusu_olustur(blok)
        SESLER["muzik_blok"] = blok
        if SESLER["muzik"]:
            SESLER["muzik"].set_volume(0.35)
            SESLER["muzik"].play(loops=-1)
    elif not SESSIZ and SESLER.get("muzik"):
        SESLER["muzik"].set_volume(0.35)
        SESLER["muzik"].play(loops=-1)


def font_yukle(boyut, bold=True):
    if os.path.exists(FONT_YOLU):
        return pygame.font.Font(FONT_YOLU, boyut)
    for ad in ("Trebuchet MS", "Segoe UI", "Arial"):
        f = pygame.font.SysFont(ad, boyut, bold=bold)
        if f:
            return f
    return pygame.font.Font(None, boyut)


FONT_BASLIK = font_yukle(54)
FONT_ALT_BASLIK = font_yukle(28)
FONT_BUTON = font_yukle(20)
FONT_SAYI = font_yukle(23)
FONT_KUCUK = font_yukle(15)
FONT_YAKINDA = font_yukle(22)


def seviye_hesapla(altin):
    esikler = [0, 150, 350, 650, 1100, 1700, 2500, 3500, 4800, 6500]
    seviye = 1
    for i, esik in enumerate(esikler, start=1):
        if altin >= esik:
            seviye = i
    return seviye


KARAKTERLER = [
    {"ad": "Çırak", "fiyat": 0, "tile": 98, "can": 8, "hiz": 4.4, "hasar": 3, "bekleme": 16},
    {"ad": "Okçu", "fiyat": 120, "tile": 99, "can": 10, "hiz": 5.0, "hasar": 4, "bekleme": 13},
    {"ad": "Büyücü", "fiyat": 240, "tile": 84, "can": 11, "hiz": 5.4, "hasar": 5, "bekleme": 11},
    {"ad": "Şövalye", "fiyat": 400, "tile": 97, "can": 16, "hiz": 5.7, "hasar": 6, "bekleme": 10},
    {"ad": "Ninja", "fiyat": 650, "tile": 96, "can": 18, "hiz": 6.4, "hasar": 7, "bekleme": 9},
]

SILAHLAR = [
    {"ad": "Hançer", "fiyat": 0, "tile": 103, "hasar_ek": 3, "menzil": 88, "bekleme_ek": -2, "itme": 15},
    {"ad": "Kılıç", "fiyat": 160, "tile": 104, "hasar_ek": 5, "menzil": 108, "bekleme_ek": 0, "itme": 24},
    {"ad": "Balta", "fiyat": 320, "tile": 118, "hasar_ek": 8, "menzil": 124, "bekleme_ek": 3, "itme": 34},
    {"ad": "Çekiç", "fiyat": 420, "tile": 119, "hasar_ek": 11, "menzil": 116, "bekleme_ek": 4, "itme": 44},
]

YAYLAR = [
    {"ad": "Kısa Yay", "fiyat": 90, "tile": 105, "hasar": 4, "hiz": 11.5, "bekleme": 22},
    {"ad": "Avcı Yayı", "fiyat": 210, "tile": 106, "hasar": 7, "hiz": 13.5, "bekleme": 18},
    {"ad": "Uzun Yay", "fiyat": 360, "tile": 107, "hasar": 10, "hiz": 15.5, "bekleme": 15},
]

ESYALAR = [
    {"ad": "Ok Paketi", "fiyat": 45, "tile": 115, "aciklama": "+12 Ok"},
    {"ad": "Hızlı Ateş", "fiyat": 90, "tile": 116, "aciklama": "Daha hızlı darbe"},
    {"ad": "Kalkan", "fiyat": 120, "tile": 117, "aciklama": "2 darbe engeller"},
]

BOLUM_ISIMLERI = {
    1: "Giriş Evi",
    2: "Taş Kıvrım",
    3: "Uzun Kale",
    4: "İkiz Odalar",
    5: "Labirent Avlu",
    6: "Kapı Mahzeni",
    7: "Kızıl Koridor",
    8: "Gölge Surları",
    9: "Kadim Mahzen",
    10: "Kara Büyücü Odası",
}

BOLUM_HIKAYELERI = {
    1: "Mühür kırıldı; ilk koridoru aş ve feneri yak.",
    2: "Taşlar kıvrıldı; tek duvarların arasından geç.",
    3: "Uzun kale uyandı; sütunların ardını yokla.",
    4: "İkiz odalarda ganimet ve pusu bir arada.",
    5: "Labirent avlu daralıyor; muhafızları devir.",
    6: "Kapı mahzeni kilitli; nöbetçiler yerinden ayrılmıyor.",
    7: "Kızıl koridor ısındı; tuzak ritmini bozma.",
    8: "Gölge surları yükseldi; siperleri akıllı kullan.",
    9: "Kadim mahzenin son kapısı mühürlü.",
    10: "Kapıdan Kara Büyücü'nün kare odasına gir (3 şans), onu yen ve sandıkları yağmala!",
}


def varsayilan_yukseltme():
    return {"can": 1, "dayaniklilik": 1, "guc": 1}


def varsayilan_kayit():
    return {
        "altin": 0,
        "acik_bolum": 1,
        "secili_karakter": "Çırak",
        "sahip_karakterler": ["Çırak"],
        "karakter_yukseltmeleri": {k["ad"]: varsayilan_yukseltme() for k in KARAKTERLER},
        "secili_silah": "Hançer",
        "sahip_silahlar": ["Hançer"],
        "secili_yay": None,
        "sahip_yaylar": [],
        "ok_sayisi": 12,
        "bomba_gucu": 1,
        "esyalar": {"Ok Paketi": 0, "Hızlı Ateş": 0, "Kalkan": 0},
        "seviye": 1,
    }


def kayit_yukle():
    veri = varsayilan_kayit()
    if os.path.exists(KAYIT_DOSYASI):
        try:
            with open(KAYIT_DOSYASI, "r", encoding="utf-8") as f:
                okunan = json.load(f)
                for k in veri:
                    if k in okunan:
                        veri[k] = okunan[k]
        except Exception:
            pass
    veri["acik_bolum"] = max(1, min(10, int(veri.get("acik_bolum", 1))))
    veri["altin"] = max(0, int(veri.get("altin", 0)))
    veri["ok_sayisi"] = max(0, int(veri.get("ok_sayisi", 12)))
    veri["bomba_gucu"] = max(1, int(veri.get("bomba_gucu", 1)))
    if not veri.get("sahip_karakterler"):
        veri["sahip_karakterler"] = ["Çırak"]
    if veri.get("secili_karakter") not in veri["sahip_karakterler"]:
        veri["secili_karakter"] = veri["sahip_karakterler"][0]
    if not veri.get("sahip_silahlar"):
        veri["sahip_silahlar"] = ["Hançer"]
    if veri.get("secili_silah") not in veri["sahip_silahlar"]:
        veri["secili_silah"] = veri["sahip_silahlar"][0]
    sahip_yay = [y for y in veri.get("sahip_yaylar", []) if any(t["ad"] == y for t in YAYLAR)]
    veri["sahip_yaylar"] = sahip_yay
    if veri.get("secili_yay") not in sahip_yay:
        veri["secili_yay"] = sahip_yay[0] if sahip_yay else None
    yuks = veri.get("karakter_yukseltmeleri", {})
    for k in KARAKTERLER:
        ad = k["ad"]
        if ad not in yuks or not isinstance(yuks[ad], dict):
            yuks[ad] = varsayilan_yukseltme()
        else:
            yuks[ad]["can"] = max(1, min(5, int(yuks[ad].get("can", 1))))
            yuks[ad]["dayaniklilik"] = max(1, min(5, int(yuks[ad].get("dayaniklilik", 1))))
            yuks[ad]["guc"] = max(1, min(5, int(yuks[ad].get("guc", 1))))
    veri["karakter_yukseltmeleri"] = yuks
    veri["seviye"] = seviye_hesapla(veri["altin"])
    return veri


def kayit_kaydet(veri):
    veri["seviye"] = seviye_hesapla(veri["altin"])
    with open(KAYIT_DOSYASI, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=2)


def tile_yukle(numara, boyut=96):
    dosya_adi = f"tile_{numara:04d}.png"
    klasor_yolu = os.path.join("assets", "dungeon", "Tiles", dosya_adi)
    surf = None
    if os.path.exists(klasor_yolu):
        surf = pygame.image.load(klasor_yolu).convert_alpha()
    elif os.path.exists(DUNGEON_ZIP):
        try:
            with zipfile.ZipFile(DUNGEON_ZIP, "r") as zf:
                for ad in (f"Tiles/{dosya_adi}", dosya_adi):
                    if ad in zf.namelist():
                        surf = pygame.image.load(io.BytesIO(zf.read(ad)), dosya_adi).convert_alpha()
                        break
        except Exception:
            pass
    return pygame.transform.scale(surf, (boyut, boyut)) if surf is not None else None


def kara_buyucu_sprite_olustur(taban_sprite, boyut=112):
    if taban_sprite is None:
        surf = pygame.Surface((boyut, boyut), pygame.SRCALPHA)
        pygame.draw.circle(surf, (18, 14, 28), (boyut // 2, boyut // 2), boyut // 2 - 4)
        pygame.draw.circle(surf, MOR_RENGI, (boyut // 2, boyut // 2), boyut // 2 - 4, 4)
        return surf
    sp = pygame.transform.scale(taban_sprite, (boyut, boyut)).copy()
    siyah_maske = pygame.Surface((boyut, boyut), pygame.SRCALPHA)
    siyah_maske.fill((12, 10, 18, 228))
    sp.blit(siyah_maske, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    pygame.draw.circle(sp, (140, 60, 255), (boyut // 2 - 14, boyut // 2 - 6), 5)
    pygame.draw.circle(sp, (140, 60, 255), (boyut // 2 + 14, boyut // 2 - 6), 5)
    return sp


def ui_yildiz_yukle(boyut=34):
    for y in ("assets/ui/star.png", "assets/ui/PNG/star.png"):
        if os.path.exists(y):
            try:
                return pygame.transform.scale(pygame.image.load(y).convert_alpha(), (boyut, boyut))
            except Exception:
                pass
    if os.path.exists(UI_ZIP):
        try:
            with zipfile.ZipFile(UI_ZIP, "r") as zf:
                for ad in zf.namelist():
                    if "star" in ad.lower() and ad.lower().endswith(".png"):
                        img = pygame.image.load(io.BytesIO(zf.read(ad)), ad).convert_alpha()
                        return pygame.transform.scale(img, (boyut, boyut))
        except Exception:
            pass
    return None


UI_YILDIZ = ui_yildiz_yukle(34)


def ev_ikonu_ciz(yuzey, rect):
    pygame.draw.rect(yuzey, (52, 46, 86), rect, border_radius=10)
    pygame.draw.rect(yuzey, ALTIN_ACIK, rect, width=2, border_radius=10)
    cx, cy = rect.centerx, rect.centery
    pygame.draw.polygon(yuzey, ALTIN_ACIK, [(cx - 14, cy - 1), (cx, cy - 13), (cx + 14, cy - 1)])
    pygame.draw.rect(yuzey, YAZI_RENGI, (cx - 10, cy - 1, 20, 12), border_radius=2)
    pygame.draw.rect(yuzey, PANEL_RENGI, (cx - 3, cy + 4, 6, 7))


def altin_ciz(yuzey, x, y, yaricap=14):
    pygame.draw.circle(yuzey, ALTIN_KOYU, (x, y), yaricap)
    pygame.draw.circle(yuzey, ALTIN_ACIK, (x, y), yaricap - 3)
    sembol = FONT_KUCUK.render("G", True, ALTIN_KOYU)
    yuzey.blit(sembol, sembol.get_rect(center=(x, y + 1)))


def kalp_ciz(yuzey, cx, cy, boyut=14, renk=(245, 58, 74)):
    r = max(5, boyut // 2)
    pygame.draw.circle(yuzey, renk, (cx - r // 2, cy - r // 3), r // 2 + 1)
    pygame.draw.circle(yuzey, renk, (cx + r // 2, cy - r // 3), r // 2 + 1)
    pygame.draw.polygon(yuzey, renk, [(cx - r - 1, cy - r // 4), (cx + r + 1, cy - r // 4), (cx, cy + r + 2)])


def yildiz_ciz(yuzey, cx, cy, dis_yaricap, dolu, ic_metin=None):
    if UI_YILDIZ is not None and ic_metin is None:
        sp = pygame.transform.scale(UI_YILDIZ, (dis_yaricap * 2, dis_yaricap * 2))
        if not dolu:
            sp = sp.copy()
            sp.fill((75, 70, 102, 255), special_flags=pygame.BLEND_RGBA_MULT)
        yuzey.blit(sp, sp.get_rect(center=(cx, cy)))
        return
    noktalar = []
    for i in range(10):
        aci = -math.pi / 2 + i * math.pi / 5
        r = dis_yaricap if i % 2 == 0 else dis_yaricap * 0.45
        noktalar.append((cx + math.cos(aci) * r, cy + math.sin(aci) * r))
    pygame.draw.polygon(yuzey, ALTIN_ACIK if dolu else (62, 58, 86), noktalar)
    pygame.draw.polygon(yuzey, (255, 245, 175) if dolu else (135, 130, 165), noktalar, 2)
    if ic_metin:
        y = FONT_KUCUK.render(str(ic_metin), True, (28, 22, 48) if dolu else YAZI_RENGI)
        yuzey.blit(y, y.get_rect(center=(cx, cy + 1)))


def kademe_bar_ciz(yuzey, x, y, seviye, renk):
    for i in range(4):
        kutu = pygame.Rect(x + i * 26, y, 22, 18)
        dolu = seviye > i
        pygame.draw.rect(yuzey, renk if dolu else (52, 48, 78), kutu, border_radius=4)
        pygame.draw.rect(yuzey, YAZI_RENGI, kutu, width=1, border_radius=4)
    yildiz_ciz(yuzey, x + 4 * 26 + 15, y + 9, 15, seviye >= 5, ic_metin="5")


def kilit_ciz(yuzey, x, y):
    pygame.draw.rect(yuzey, (235, 240, 255), (x - 12, y - 2, 24, 20), border_radius=4)
    pygame.draw.arc(yuzey, (235, 240, 255), (x - 9, y - 15, 18, 22), 0, 3.14, 4)


def ortam_turu(sayfa_no):
    return "zindan" if sayfa_no == 0 else ("orman" if sayfa_no == 1 else "col")


def ortam_yuzeyi_olustur(genislik, yukseklik, tur):
    surf = pygame.Surface((genislik, yukseklik))
    if tur == "zindan":
        gok_ust, gok_alt, zemin, detay = ((54, 28, 98), (118, 52, 156), (44, 68, 102), (78, 36, 114))
    elif tur == "orman":
        gok_ust, gok_alt, zemin, detay = ((32, 118, 86), (92, 188, 116), (42, 118, 62), (24, 78, 48))
    else:
        gok_ust, gok_alt, zemin, detay = ((218, 136, 48), (252, 206, 108), (228, 162, 68), (182, 112, 38))
    for y in range(yukseklik):
        t = y / max(1, yukseklik - 1)
        pygame.draw.line(
            surf,
            (
                int(gok_ust[0] + (gok_alt[0] - gok_ust[0]) * t),
                int(gok_ust[1] + (gok_alt[1] - gok_ust[1]) * t),
                int(gok_ust[2] + (gok_alt[2] - gok_ust[2]) * t),
            ),
            (0, y),
            (genislik, y),
        )
    ufuk = int(yukseklik * 0.60)
    for i in range(0, genislik + 32, 36):
        tepe = ufuk - ((i * 23) % 34)
        pygame.draw.polygon(surf, detay, [(i - 22, ufuk + 10), (i, tepe), (i + 22, ufuk + 10)])
    pygame.draw.rect(surf, zemin, (0, ufuk, genislik, yukseklik - ufuk))
    return surf


def ana_menu_arkaplani_olustur(dekor_gorseller):
    bg = ortam_yuzeyi_olustur(GENISLIK, YUKSEKLIK, "zindan")
    yerler = [(80, 480), (235, 505), (745, 505), (890, 480), (280, 210), (690, 210)]
    for (x, y), gorsel in zip(yerler, dekor_gorseller):
        if gorsel is not None:
            bg.blit(gorsel, (x, y))
    return bg


class Buton:
    def __init__(self, x, y, genislik, yukseklik, metin, renk=MAVI_RENGI, hover=(102, 192, 255), aktif=True):
        self.rect = pygame.Rect(x, y, genislik, yukseklik)
        self.metin = metin
        self.renk = renk
        self.hover = hover
        self.aktif = aktif

    def ciz(self, yuzey, fare_pos):
        uzerinde = self.aktif and self.rect.collidepoint(fare_pos)
        arka = KILIT_RENGI if not self.aktif else (self.hover if uzerinde else self.renk)

        pygame.draw.rect(yuzey, (10, 8, 20), self.rect.move(0, 6), border_radius=12)
        dis_kutu = self.rect.inflate(10, 10)
        pygame.draw.rect(yuzey, (34, 28, 54), dis_kutu, border_radius=15)
        pygame.draw.rect(yuzey, (118, 96, 56) if self.aktif else (72, 68, 90), dis_kutu, width=2, border_radius=15)

        pygame.draw.rect(yuzey, arka, self.rect, border_radius=11)

        ust = pygame.Rect(self.rect.x + 5, self.rect.y + 4, max(8, self.rect.w - 10), max(6, self.rect.h // 3))
        cam = pygame.Surface(ust.size, pygame.SRCALPHA)
        cam.fill((255, 245, 210, 65 if uzerinde else 26))
        yuzey.blit(cam, ust.topleft)

        pygame.draw.line(yuzey, (25, 20, 38), (self.rect.left + 16, self.rect.top + 6), (self.rect.left + 16, self.rect.bottom - 6), 2)
        pygame.draw.line(yuzey, (25, 20, 38), (self.rect.right - 16, self.rect.top + 6), (self.rect.right - 16, self.rect.bottom - 6), 2)

        kenar = ALTIN_ACIK if uzerinde else ((215, 184, 96) if self.aktif else (110, 105, 135))
        pygame.draw.rect(yuzey, kenar, self.rect, width=2, border_radius=11)

        for px, py in (
            (dis_kutu.left + 7, dis_kutu.top + 7),
            (dis_kutu.right - 7, dis_kutu.top + 7),
            (dis_kutu.left + 7, dis_kutu.bottom - 7),
            (dis_kutu.right - 7, dis_kutu.bottom - 7),
        ):
            pygame.draw.circle(yuzey, ALTIN_ACIK if uzerinde else (188, 158, 86), (px, py), 3)

        if self.metin:
            merkez = self.rect.center
            golge = FONT_BUTON.render(self.metin, True, (14, 10, 24))
            yazi = FONT_BUTON.render(self.metin, True, YAZI_RENGI if self.aktif else YUMUSAK_YAZI)
            yuzey.blit(golge, golge.get_rect(center=(merkez[0], merkez[1] + 2)))
            yuzey.blit(yazi, yazi.get_rect(center=merkez))

    def tiklandi_mi(self, event):
        return self.aktif and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and self.rect.collidepoint(event.pos)


def bolum_ayarlari(bolum_no):
    ad = BOLUM_ISIMLERI.get(bolum_no, f"Bölüm {bolum_no}")
    if bolum_no == 1:
        return ad, 1900, 5, 2, 6, 1.30, 70, (48, 42, 76)
    if bolum_no == 2:
        return ad, 2600, 7, 2, 10, 1.65, 120, (56, 44, 72)
    if bolum_no == 3:
        return ad, 3350, 10, 3, 15, 1.98, 190, (38, 56, 72)
    if bolum_no == 4:
        return ad, 4000, 12, 3, 21, 2.28, 270, (58, 38, 72)
    if bolum_no == 5:
        return ad, 4600, 15, 4, 28, 2.58, 365, (44, 62, 58)
    if bolum_no == 6:
        return ad, 4750, 17, 4, 36, 2.85, 465, (68, 36, 54)
    if bolum_no == 7:
        return ad, 4900, 19, 4, 45, 3.05, 575, (78, 34, 46)
    if bolum_no == 8:
        return ad, 5050, 21, 5, 54, 3.22, 690, (42, 34, 66)
    if bolum_no == 9:
        return ad, 5200, 23, 5, 64, 3.38, 820, (54, 42, 58)
    return ad, 5400, 12, 4, 110, 3.55, 1200, (52, 36, 78)


def mekan_olustur(bolum_no, dunya_genisligi, rng):
    alan = pygame.Rect(32, 80, dunya_genisligi - 64, YUKSEKLIK - 114)
    duvarlar, tas_kumeleri, kutular, tuzaklar, evler, altin_yiginlar = [], [], [], [], [], []
    kalin = 20

    duvarlar.extend([
        pygame.Rect(alan.left, alan.top, alan.w, kalin),
        pygame.Rect(alan.left, alan.bottom - kalin, alan.w, kalin),
        pygame.Rect(alan.left, alan.top, kalin, alan.h // 2 - 66),
        pygame.Rect(alan.left, alan.centery + 66, kalin, alan.h // 2 - 66),
        pygame.Rect(alan.right - kalin, alan.top, kalin, alan.h // 2 - 76),
        pygame.Rect(alan.right - kalin, alan.centery + 76, kalin, alan.h // 2 - 76),
    ])

    korumali = [
        pygame.Rect(alan.left + 14, alan.centery - 95, 185, 190),
        pygame.Rect(alan.right - 310, alan.centery - 125, 290, 250),
    ]

    def bos_mu(r, pad=14):
        g = r.inflate(pad * 2, pad * 2)
        return not (
            any(g.colliderect(b) for b in korumali)
            or any(g.colliderect(d) for d in duvarlar)
            or any(g.colliderect(t) for t in tas_kumeleri)
            or any(g.colliderect(e) for e in evler)
        )

    def oda_ekle(x, y, w=198, h=134, tip="merkez"):
        oda = pygame.Rect(x, y, w, h)
        if not alan.contains(oda) or not bos_mu(oda, 14):
            return
        evler.append(oda)
        k = 18
        gap = 46
        if tip == "merkez":
            duvarlar.extend([
                pygame.Rect(x, y, w, k),
                pygame.Rect(x, y + h - k, w, k),
                pygame.Rect(x, y, k, h),
                pygame.Rect(x + w - k, y, k, h // 2 - 34),
                pygame.Rect(x + w - k, y + h // 2 + 34, k, h // 2 - 34),
            ])
        else:
            duvarlar.extend([
                pygame.Rect(x, y, w // 2 - gap, k),
                pygame.Rect(x + w // 2 + gap, y, w // 2 - gap, k),
                pygame.Rect(x, y + h - k, w // 2 - gap, k),
                pygame.Rect(x + w // 2 + gap, y + h - k, w // 2 - gap, k),
                pygame.Rect(x, y, k, h // 2 - 28),
                pygame.Rect(x, y + h // 2 + 28, k, h // 2 - 28),
                pygame.Rect(x + w - k, y, k, h // 2 - 28),
                pygame.Rect(x + w - k, y + h // 2 + 28, k, h // 2 - 28),
            ])
        kutu = pygame.Rect(x + w // 2 - 19, y + h // 2 - 19, 38, 38)
        if bos_mu(kutu, 4):
            kutular.append(kutu)

    def tuzak_ekle(x, y, faz, genlik=18):
        r = pygame.Rect(x, y, 64, 42)
        if alan.contains(r) and bos_mu(r, 14):
            tuzaklar.append({"rect": r, "base_y": y, "faz": faz, "genlik": genlik})

    if bolum_no == 1:
        duvarlar.extend([
            pygame.Rect(340, 120, 32, 155),
            pygame.Rect(790, 355, 32, 165),
        ])
        oda_ekle(520, 224, 204, 134, "merkez")
        oda_ekle(1080, 124, 190, 122, "icinden")
        tuzak_ekle(1360, 286, 0.3, 14)
        kutular.extend([pygame.Rect(1480, 150, 38, 38), pygame.Rect(1560, 425, 38, 38)])
    elif bolum_no == 2:
        for i in range(4):
            x = 300 + i * 540
            duvarlar.append(pygame.Rect(x, alan.top + kalin if i % 2 == 0 else alan.bottom - kalin - 148, 38, 148))
            oda_ekle(x + 150, 368 if i % 2 == 0 else 116, 196, 128, "icinden")
            tuzak_ekle(x + 390, 286, i * 1.1, 20)
    elif bolum_no == 3:
        for i in range(5):
            x = 310 + i * 570
            duvarlar.extend([pygame.Rect(x, 128, 40, 126), pygame.Rect(x, 396, 40, 126)])
            oda_ekle(x + 165, 222, 196, 132, "merkez" if i % 2 == 0 else "icinden")
            tuzak_ekle(x + 425, 165 if i % 2 == 0 else 425, i * 0.9, 22)
    elif bolum_no == 4:
        for i in range(4):
            x = 340 + i * 840
            oda_ekle(x, 114, 196, 124, "icinden")
            oda_ekle(x, 394, 196, 124, "merkez")
            duvarlar.append(pygame.Rect(x + 285, 250, 42, 122))
            tuzak_ekle(x + 530, 286, i * 1.2, 24)
    elif bolum_no == 5:
        for i in range(6):
            x = 310 + i * 650
            duvarlar.extend([
                pygame.Rect(x, 118, 36, 180 if i % 2 == 0 else 118),
                pygame.Rect(x + 230, 342 if i % 2 == 0 else 118, 36, 180),
            ])
            oda_ekle(x + 330, 220, 198, 132, "icinden")
            tuzak_ekle(x + 125, 425 if i % 2 == 0 else 160, i * 0.95, 26)
    elif bolum_no == 6:
        for i in range(5):
            x = 320 + i * 780
            oda_ekle(x, 220, 214, 136, "merkez")
            duvarlar.extend([pygame.Rect(x + 340, 116, 40, 132), pygame.Rect(x + 340, 394, 40, 132)])
            tuzak_ekle(x + 530, 286, i * 1.0, 28)
    elif bolum_no == 7:
        for i in range(6):
            x = 300 + i * 700
            tuzak_ekle(x + 120, 245, i * 0.8, 16)
            tuzak_ekle(x + 120, 345, i * 0.8 + 1.5, 16)
            oda_ekle(x + 285, 112 if i % 2 == 0 else 394, 192, 124, "icinden")
            duvarlar.append(pygame.Rect(x + 520, 210, 36, 190))
    elif bolum_no == 8:
        for i in range(6):
            x = 320 + i * 720
            duvarlar.extend([pygame.Rect(x, 122, 52, 158), pygame.Rect(x + 265, 358, 52, 158)])
            oda_ekle(x + 390, 222, 198, 132, "merkez")
    elif bolum_no == 9:
        for i in range(6):
            x = 330 + i * 740
            oda_ekle(x, 114, 196, 124, "merkez")
            oda_ekle(x + 245, 394, 196, 124, "icinden")
            duvarlar.append(pygame.Rect(x + 485, 220, 42, 155))
    else:
        for x in range(360, dunya_genisligi - 1100, 560):
            duvarlar.extend([pygame.Rect(x, 124, 46, 124), pygame.Rect(x, 392, 46, 124)])
            oda_ekle(x + 185, 222, 196, 132, "icinden")
            tuzak_ekle(x + 430, 286, x * 0.01, 22)

    ekstra_x = 260
    sira = 0
    while ekstra_x < alan.right - 360:
        sy_aday = alan.top + 52 if sira % 2 == 0 else alan.bottom - 90
        k_aday = pygame.Rect(ekstra_x, sy_aday, 38, 38)
        if bos_mu(k_aday, 10):
            kutular.append(k_aday)
        ekstra_x += 430
        sira += 1

    return alan, duvarlar, tas_kumeleri, kutular, tuzaklar, evler, altin_yiginlar


def cizgi_duvar_kesiyor_mu(p1, p2, duvarlar):
    dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
    if dist < 1:
        return False
    say = int(dist // 14)
    for i in range(1, say):
        t = i / say
        nokta = pygame.Rect(int(p1[0] + (p2[0] - p1[0]) * t) - 4, int(p1[1] + (p2[1] - p1[1]) * t) - 4, 8, 8)
        if any(nokta.colliderect(d) for d in duvarlar):
            return True
    return False


def ziplama_yuk_orani(ziplama_yuk):
    return ziplama_yuk * 0.5


def kapi_ciz(yuzey, rect, kapi_acik, kapi_sprite=None, zaman=0, altin_maden=False):
    golge = rect.inflate(18, 14).move(0, 6)
    pygame.draw.rect(yuzey, (14, 10, 26), golge, border_radius=16)
    cerceve = ALTIN_ACIK if altin_maden else (YESIL_RENGI if kapi_acik else (175, 82, 92))
    pygame.draw.rect(yuzey, (72, 66, 104), rect.inflate(14, 12), border_radius=16)
    pygame.draw.rect(yuzey, cerceve, rect.inflate(14, 12), width=3, border_radius=16)

    ic_renk = (224, 178, 38) if altin_maden else ((38, 138, 86) if kapi_acik else (78, 34, 48))
    pygame.draw.rect(yuzey, ic_renk, rect, border_radius=10)
    if kapi_sprite:
        sp = pygame.transform.scale(kapi_sprite, (rect.w - 8, rect.h - 8))
        yuzey.blit(sp, (rect.x + 4, rect.y + 4))

    orta_x = rect.centerx
    pygame.draw.line(yuzey, (24, 20, 38), (orta_x, rect.top + 6), (orta_x, rect.bottom - 6), 3)
    for py in (rect.top + 22, rect.centery, rect.bottom - 22):
        pygame.draw.line(yuzey, ALTIN_KOYU, (rect.left + 6, py), (rect.right - 6, py), 3)
        pygame.draw.circle(yuzey, ALTIN_ACIK, (rect.left + 10, py), 3)
        pygame.draw.circle(yuzey, ALTIN_ACIK, (rect.right - 10, py), 3)

    nabiz = int((math.sin(zaman * 0.12) + 1) * 3)
    if kapi_acik or altin_maden:
        pygame.draw.circle(yuzey, ALTIN_ACIK if altin_maden else (120, 255, 175), (rect.centerx, rect.top - 10), 7 + nabiz // 2, 2)
    else:
        pygame.draw.rect(yuzey, KIRMIZI_RENGI, (rect.centerx - 8, rect.top - 16, 16, 12), border_radius=3)
        pygame.draw.arc(yuzey, ALTIN_ACIK, (rect.centerx - 6, rect.top - 23, 12, 14), 0, 3.14, 3)


def oyuncu_ciz(yuzey, rect, sprite, silah_sprite, adim_faz, bakis_yonu, ziplama_yuk, kalkan_sayisi, kalkan_sprite, can_oran, saldiri_aci, saldiri_modu):
    hareketli = adim_faz > 0.01
    ziplama = int(abs(math.sin(adim_faz)) * -5.0) if hareketli else 0
    ziplama -= int(ziplama_yuk)
    egim = math.sin(adim_faz) * 0.07 if hareketli else 0.0

    golge_w = max(16, int(rect.w - ziplama_yuk_orani(ziplama_yuk)))
    pygame.draw.ellipse(yuzey, (10, 8, 20), (rect.centerx - golge_w // 2, rect.bottom - 4, golge_w, 13))

    cx, cy = rect.centerx, rect.centery + ziplama
    aci = saldiri_aci if saldiri_aci is not None else (
        math.atan2(bakis_yonu[1], bakis_yonu[0]) + (math.sin(adim_faz * 1.4) * 0.18 if hareketli else 0.0)
    )
    uzanti = 40 if saldiri_aci is not None else 28
    kol_x = cx + int(math.cos(aci) * uzanti)
    kol_y = cy + int(math.sin(aci) * uzanti)

    if saldiri_modu == "el":
        pygame.draw.line(yuzey, (238, 198, 165), (cx, cy), (kol_x, kol_y), 5)
        pygame.draw.circle(yuzey, (246, 214, 182), (kol_x, kol_y), 7)
    elif silah_sprite is not None:
        donmus = pygame.transform.rotate(silah_sprite, -math.degrees(aci) - 35)
        yuzey.blit(donmus, donmus.get_rect(center=(kol_x, kol_y)))

    govde_rect = rect.move(0, ziplama)
    if sprite:
        scaled = pygame.transform.scale(sprite, govde_rect.size)
        if abs(egim) > 0.01:
            scaled = pygame.transform.rotozoom(scaled, math.degrees(-egim), 1.0)
        yuzey.blit(scaled, scaled.get_rect(center=govde_rect.center))
    else:
        pygame.draw.rect(yuzey, MAVI_RENGI, govde_rect, border_radius=8)

    bar_w = rect.w + 8
    bar_rect = pygame.Rect(rect.x - 4, rect.y - 16, bar_w, 7)
    pygame.draw.rect(yuzey, (28, 16, 28), bar_rect, border_radius=3)
    doluluk = max(0, int(bar_w * max(0.0, min(1.0, can_oran))))
    if doluluk > 0:
        pygame.draw.rect(yuzey, YESIL_RENGI if can_oran > 0.55 else (TURUNCU_RENGI if can_oran > 0.25 else KIRMIZI_RENGI), (bar_rect.x, bar_rect.y, doluluk, bar_rect.h), border_radius=3)

    if kalkan_sayisi > 0:
        pygame.draw.circle(yuzey, (110, 235, 255), rect.center, 34, 2)
        if kalkan_sprite:
            yuzey.blit(pygame.transform.scale(kalkan_sprite, (20, 20)), (rect.right - 8, rect.top - 8))


class OyunBolumu:
    def __init__(self, bolum_no, veri, gorseller):
        self.bolum_no = bolum_no
        self.varyasyon = random.randint(1, 99999)
        rng = random.Random(bolum_no * 100000 + self.varyasyon)
        muzik_ayarla_bolum(bolum_no)

        self.ad, self.dunya_genisligi, sayi, muhafiz_sayisi, canavar_can, canavar_hiz, self.altin_odul, self.zemin_renk = bolum_ayarlari(bolum_no)
        self.alan, self.duvarlar, self.taslar, self.kutular, self.tuzaklar, self.evler, self.altin_yiginlar = mekan_olustur(bolum_no, self.dunya_genisligi, rng)
        self.gorseller = gorseller

        kar = next((k for k in KARAKTERLER if k["ad"] == veri["secili_karakter"]), KARAKTERLER[0])
        self.silah_ad = veri["secili_silah"]
        silah = next((s for s in SILAHLAR if s["ad"] == self.silah_ad), SILAHLAR[0])
        yay = next((y for y in YAYLAR if y["ad"] == veri.get("secili_yay")), None)
        yuks = veri["karakter_yukseltmeleri"].get(kar["ad"], varsayilan_yukseltme())

        ekstra_can = (yuks["can"] - 1) * 3
        hizli_ates = veri["esyalar"].get("Hızlı Ateş", 0)
        self.kalkan_sayisi = veri["esyalar"].get("Kalkan", 0) * 2 + (yuks["dayaniklilik"] - 1)
        self.bomba_gucu = veri["bomba_gucu"]
        self.bomba_hakki = 1

        self.yay_aktif = yay is not None
        self.yay_hasar = (yay["hasar"] if yay else 0) + (yuks["guc"] - 1) * 2
        self.yay_hiz = yay["hiz"] if yay else 11.5
        self.yay_bekleme_max = yay["bekleme"] if yay else 22
        self.yay_bekleme = 0
        self.oklar = []

        self.oyuncu_rect = pygame.Rect(74, 305, 48, 48)
        self.oyuncu_can = kar["can"] + ekstra_can
        self.oyuncu_max_can = self.oyuncu_can
        self.oyuncu_hiz = kar["hiz"] + (yuks["dayaniklilik"] - 1) * 0.15
        self.silah_hasar = kar["hasar"] + silah["hasar_ek"] + (yuks["guc"] - 1) * 2
        self.el_hasar = max(2, kar["hasar"] // 2 + (yuks["guc"] - 1))
        self.kilic_menzil = silah["menzil"] + (yuks["guc"] - 1) * 4
        self.silah_itme = silah["itme"]
        self.oyuncu_bekleme = max(6, kar["bekleme"] + silah["bekleme_ek"] - hizli_ates * 3)

        self.saldiri_sayaci = 0
        self.saldiri_efekti = 0
        self.saldiri_aci = 0.0
        self.saldiri_modu = "silah"
        self.ziplama_sayaci = 0
        self.ziplama_yuk = 0.0
        self.bomba_bekleme = 0
        self.dokunulmazlik = 0
        self.hasar_flasi = 0
        self.sarsinti = 0
        self.bakis_yonu = (1.0, 0.0)
        self.adim_faz = 0.0
        self.kamera_x = 0.0
        self.ayak_izleri = []
        self.bildirimler = []
        self.ag_mermileri = []
        self.sok_dalgalari = []
        self.yavaslama_sayaci = 0
        self.boss_odasi_aktif = False
        self.boss_hakki = 3
        self.boss_odasi_rect = pygame.Rect(142, 118, 740, 460)

        self.kapi_rect = pygame.Rect(self.alan.right - 92, self.alan.centery - 46, 62, 92)
        self.bombalar, self.patlamalar, self.yerdeki_altinlar, self.yerdeki_canlar = [], [], [], []
        self.toplanan_altin = 0
        self.toplam_sandik_altini = 0
        self.ekstra_altin = 0
        self.durum = "devam"
        self.duraklatildi = False
        self.yildiz_sayisi = 0

        self.canavarlar = []
        canavar_sprites = gorseller["canavarlar"]
        havuz_boyu = 2 if bolum_no <= 2 else (4 if bolum_no <= 5 else len(canavar_sprites))
        aktif_sprites = canavar_sprites[:max(1, min(len(canavar_sprites), havuz_boyu))] if canavar_sprites else []
        silah_tipleri = [
            ("el", 0, 56, (235, 195, 165)),
            ("hancer", 0, 66, (215, 225, 240)),
            ("kilic", 1, 78, (140, 215, 255)),
            ("balta", 2, 92, (255, 145, 75)),
        ]

        koridor_w = max(210, (self.kapi_rect.left - 440) // max(1, sayi))
        for i in range(sayi):
            boyut = 46
            tier = min(3, (bolum_no - 1) // 3 + (1 if i % 4 == 0 else 0))
            s_ad, s_ek, s_menzil, s_renk = silah_tipleri[tier]
            tur = "orumcek" if i % 3 == 1 else ("tepegoz" if i % 5 == 4 else "normal")
            min_x = 260 + i * koridor_w
            max_x = min(self.kapi_rect.left - 240, min_x + koridor_w - 20)
            if max_x <= min_x:
                min_x, max_x = 280, self.kapi_rect.left - 260
            r = pygame.Rect(min_x, 260, boyut, boyut)
            for _ in range(45):
                aday = pygame.Rect(rng.randint(min_x, max_x), rng.randint(self.alan.top + 28, self.alan.bottom - boyut - 28), boyut, boyut)
                if not self._carpisma_var_mi(aday, canavar=True):
                    r = aday
                    break
            sp = aktif_sprites[i % len(aktif_sprites)] if aktif_sprites else None
            c_can = int(canavar_can * (1.0 if i % 2 == 0 else 1.15))
            baz_hasar = 1 if bolum_no <= 2 else (2 if bolum_no <= 5 else 3)
            self.canavarlar.append({
                "rect": r, "can": c_can, "max_can": c_can, "hiz": canavar_hiz,
                "hasar": max(1, baz_hasar + s_ek),
                "silah_ad": s_ad, "silah_menzil": s_menzil, "silah_renk": s_renk,
                "vurus_sayac": rng.randint(24, 42), "ozel_sayac": rng.randint(55, 95),
                "vurus_efekt": 0, "bakis": (-1.0, 0.0),
                "adim_faz": rng.uniform(0, 6.28), "sprite": pygame.transform.scale(sp, (boyut, boyut)) if sp else None,
                "boss": False, "tur": tur, "muhafiz": False, "altin_adet": 1,
            })

        for m_idx in range(muhafiz_sayisi):
            boyut = 54
            sira = m_idx // 2
            yon = -1 if m_idx % 2 == 0 else 1
            mx = self.kapi_rect.left - 78 - sira * 52
            my = max(self.alan.top + 28, min(self.alan.bottom - boyut - 28, self.kapi_rect.centery + yon * (48 + sira * 24)))
            sp = canavar_sprites[(m_idx + 2) % len(canavar_sprites)] if canavar_sprites else None
            m_can = int(canavar_can * (1.25 + bolum_no * 0.08))
            self.canavarlar.append({
                "rect": pygame.Rect(mx, my, boyut, boyut), "can": m_can, "max_can": m_can,
                "hiz": canavar_hiz * 0.85, "hasar": max(1, 1 + bolum_no // 3),
                "silah_ad": "balta" if bolum_no >= 4 else "kilic", "silah_menzil": 86, "silah_renk": (255, 195, 70),
                "vurus_sayac": 40 + m_idx * 8, "ozel_sayac": 120, "vurus_efekt": 0, "bakis": (-1.0, 0.0),
                "adim_faz": m_idx * 1.2, "sprite": pygame.transform.scale(sp, (boyut, boyut)) if sp else None,
                "boss": False, "tur": "normal", "muhafiz": True, "altin_adet": 2, "ev_x": mx, "ev_y": my,
            })

    def _kara_buyucu_odasina_gir(self, reset_hak=False):
        self.boss_odasi_aktif = True
        if reset_hak:
            self.boss_hakki = 3
        self.durum = "devam"
        self.kamera_x = 0.0
        self.alan = self.boss_odasi_rect.copy()
        self.duvarlar = []
        self.taslar = []
        self.tuzaklar = []
        self.evler = []
        self.altin_yiginlar = []
        self.ag_mermileri = []
        self.sok_dalgalari = []
        self.bombalar = []
        self.patlamalar = []
        self.dokunulmazlik = 36
        self.hasar_flasi = 0
        self.oyuncu_can = self.oyuncu_max_can
        self.oyuncu_rect = pygame.Rect(self.alan.left + 44, self.alan.centery - 24, 48, 48)
        self.kapi_rect = pygame.Rect(self.alan.right - 76, self.alan.centery - 46, 60, 92)

        self.kutular = [
            pygame.Rect(self.alan.right - 150, self.alan.top + 48, 42, 42),
            pygame.Rect(self.alan.right - 150, self.alan.top + 128, 42, 42),
            pygame.Rect(self.alan.right - 150, self.alan.centery - 21, 42, 42),
            pygame.Rect(self.alan.right - 150, self.alan.bottom - 170, 42, 42),
            pygame.Rect(self.alan.right - 150, self.alan.bottom - 90, 42, 42),
        ]

        boss_can = 520
        self.canavarlar = [{
            "rect": pygame.Rect(self.alan.centerx + 90, self.alan.centery - 56, 112, 112),
            "can": boss_can, "max_can": boss_can, "hiz": 2.05,
            "hasar": 4, "silah_ad": "balta", "silah_menzil": 145, "silah_renk": (180, 90, 255),
            "vurus_sayac": 30, "ozel_sayac": 85, "vurus_efekt": 0, "bakis": (-1.0, 0.0),
            "adim_faz": 0.0, "sprite": self.gorseller.get("kara_buyucu"),
            "boss": True, "tur": "tepegoz", "muhafiz": False, "altin_adet": 14,
        }]
        self._bildirim_ekle(self.oyuncu_rect.centerx + 120, self.oyuncu_rect.top - 24, f"KARA BÜYÜCÜ ({self.boss_hakki} ŞANS)", MOR_RENGI)

    def _carpisma_var_mi(self, rect, canavar=False):
        if not self.alan.contains(rect):
            return True
        if any(rect.colliderect(x) for x in (self.duvarlar + self.taslar + self.kutular)):
            return True
        if canavar and any(rect.colliderect(t["rect"]) for t in self.tuzaklar):
            return True
        return False

    def _bildirim_ekle(self, x, y, metin, renk):
        self.bildirimler.append({"x": float(x), "y": float(y), "metin": metin, "renk": renk, "omur": 48})

    def _sandik_kir(self, k):
        carpan = 3.0 if self.boss_odasi_aktif else 1.2
        para = int(random.choices([25, 45, 70, 100], weights=[20, 35, 25, 20])[0] * carpan)
        self.toplam_sandik_altini += para
        self.yerdeki_altinlar.append({"rect": pygame.Rect(k.x - 6, k.y + 4, 26, 26), "miktar": para})
        if self.boss_odasi_aktif:
            bonus = 120
            self.ekstra_altin += bonus
            self._bildirim_ekle(k.centerx, k.top - 22, f"+{bonus} ALTIN!", ALTIN_ACIK)
        else:
            self.yerdeki_canlar.append({"rect": pygame.Rect(k.x + 18, k.y + 4, 26, 26), "miktar": random.choice([2, 3, 4])})
            if random.random() < 0.65:
                bonus = 35
                self.ekstra_altin += bonus
                self._bildirim_ekle(k.centerx, k.top - 22, f"+{bonus} HAZİNE!", ALTIN_ACIK)
        zar = random.random()
        if zar < 0.55:
            self.bomba_hakki += 1
            self._bildirim_ekle(k.centerx, k.top - 38, "+1 BOMBA", TURUNCU_RENGI)
        elif zar < 0.90:
            self.kalkan_sayisi += 1
            self._bildirim_ekle(k.centerx, k.top - 38, "+1 KALKAN", MAVI_RENGI)

    def _saldiri_yap(self, fare_pos, mod="silah", fare_kullan=False):
        if fare_kullan:
            dunya_fx = fare_pos[0] + self.kamera_x
            dunya_fy = fare_pos[1]
            vx = dunya_fx - self.oyuncu_rect.centerx
            vy = dunya_fy - self.oyuncu_rect.centery
            aci = math.atan2(self.bakis_yonu[1], self.bakis_yonu[0]) if math.hypot(vx, vy) < 6 else math.atan2(vy, vx)
        else:
            aci = math.atan2(self.bakis_yonu[1], self.bakis_yonu[0])

        self.saldiri_aci = aci
        self.saldiri_modu = mod
        self.saldiri_efekti = 11 if mod == "silah" else 8
        self.saldiri_sayaci = self.oyuncu_bekleme if mod == "silah" else max(7, self.oyuncu_bekleme - 4)
        ses_cal("kilic" if mod == "silah" else "yumruk")

        menzil = self.kilic_menzil if mod == "silah" else 58
        hasar = self.silah_hasar if mod == "silah" else self.el_hasar
        itme = self.silah_itme if mod == "silah" else 9
        merkez = (self.oyuncu_rect.centerx + math.cos(aci) * (menzil * 0.55), self.oyuncu_rect.centery + math.sin(aci) * (menzil * 0.55))

        kalan_kutular = []
        for k in self.kutular:
            if math.hypot(k.centerx - merkez[0], k.centery - merkez[1]) <= menzil * 0.72 or self.oyuncu_rect.inflate(44, 44).colliderect(k):
                self._sandik_kir(k)
            else:
                kalan_kutular.append(k)
        self.kutular = kalan_kutular

        for c in self.canavarlar:
            if math.hypot(c["rect"].centerx - merkez[0], c["rect"].centery - merkez[1]) <= menzil * 0.78:
                if cizgi_duvar_kesiyor_mu(self.oyuncu_rect.center, c["rect"].center, self.duvarlar):
                    continue
                c["can"] -= hasar
                self._bildirim_ekle(c["rect"].centerx, c["rect"].top - 14, f"-{hasar}", ALTIN_ACIK if mod == "silah" else YUMUSAK_YAZI)
                it = c["rect"].move(math.cos(aci) * itme, math.sin(aci) * itme)
                if not self._carpisma_var_mi(it, canavar=True):
                    c["rect"] = it

    def _ok_at(self, veri):
        if not self.yay_aktif or self.yay_bekleme > 0 or veri["ok_sayisi"] <= 0:
            return
        veri["ok_sayisi"] -= 1
        self.yay_bekleme = self.yay_bekleme_max
        fare_pos = pygame.mouse.get_pos()
        dunya_fx = fare_pos[0] + self.kamera_x
        dunya_fy = fare_pos[1]
        vx = dunya_fx - self.oyuncu_rect.centerx
        vy = dunya_fy - self.oyuncu_rect.centery
        if math.hypot(vx, vy) < 8:
            aci = math.atan2(self.bakis_yonu[1], self.bakis_yonu[0])
        else:
            aci = math.atan2(vy, vx)
        self.bakis_yonu = (math.cos(aci), math.sin(aci))
        self.oklar.append({
            "x": float(self.oyuncu_rect.centerx), "y": float(self.oyuncu_rect.centery),
            "vx": math.cos(aci) * self.yay_hiz, "vy": math.sin(aci) * self.yay_hiz,
            "hasar": self.yay_hasar, "omur": 68,
        })
        ses_cal("ok")

    def _patlat(self, x, y):
        yaricap = 84 + self.bomba_gucu * 24
        hasar = 8 + self.bomba_gucu * 5
        self.patlamalar.append({"x": x, "y": y, "r": yaricap, "omur": 16})
        ses_cal("kilic")
        kalan_kutular = []
        for k in self.kutular:
            if math.hypot(k.centerx - x, k.centery - y) <= yaricap + 20 and not cizgi_duvar_kesiyor_mu((x, y), k.center, self.duvarlar):
                self._sandik_kir(k)
            else:
                kalan_kutular.append(k)
        self.kutular = kalan_kutular
        for c in self.canavarlar:
            if math.hypot(c["rect"].centerx - x, c["rect"].centery - y) <= yaricap + 24:
                if cizgi_duvar_kesiyor_mu((x, y), c["rect"].center, self.duvarlar):
                    continue
                c["can"] -= hasar
                self._bildirim_ekle(c["rect"].centerx, c["rect"].top - 14, f"-{hasar}", TURUNCU_RENGI)

    def _hasar_al(self, kaynak_rect, miktar=1):
        if self.dokunulmazlik > 0 or self.ziplama_yuk > 14:
            return
        if self.kalkan_sayisi > 0:
            self.kalkan_sayisi -= 1
            self._bildirim_ekle(self.oyuncu_rect.centerx, self.oyuncu_rect.top - 18, "KALKAN!", MAVI_RENGI)
        else:
            self.oyuncu_can -= miktar
            self.hasar_flasi = 20
            self.sarsinti = 9
            self._bildirim_ekle(self.oyuncu_rect.centerx, self.oyuncu_rect.top - 18, f"-{miktar}", KIRMIZI_RENGI)
        ses_cal("hasar")
        self.dokunulmazlik = 42
        vx, vy = self.oyuncu_rect.centerx - kaynak_rect.centerx, self.oyuncu_rect.centery - kaynak_rect.centery
        dist = max(1.0, math.hypot(vx, vy))
        geri = self.oyuncu_rect.move((vx / dist) * 18, (vy / dist) * 18)
        if not self._carpisma_var_mi(geri):
            self.oyuncu_rect = geri

    def guncelle(self, tuslar, fare_pos, fare_basili, bomba_iste, zipla_iste, el_vurus_iste, ok_iste, veri):
        if self.duraklatildi or self.durum != "devam":
            return
        for attr in ("saldiri_sayaci", "saldiri_efekti", "bomba_bekleme", "yay_bekleme", "dokunulmazlik", "hasar_flasi", "sarsinti"):
            v = getattr(self, attr)
            if v > 0:
                setattr(self, attr, v - 1)

        for t in self.tuzaklar:
            t["faz"] += 0.042
            t["rect"].y = max(self.alan.top + 22, min(self.alan.bottom - t["rect"].h - 22, int(t["base_y"] + math.sin(t["faz"]) * t["genlik"])))

        if zipla_iste and self.ziplama_sayaci == 0:
            self.ziplama_sayaci = 26
            ses_cal("zipla")
        if self.ziplama_sayaci > 0:
            self.ziplama_sayaci -= 1
            self.ziplama_yuk = math.sin((1.0 - self.ziplama_sayaci / 26.0) * math.pi) * 28.0
        else:
            self.ziplama_yuk = 0.0

        dx = (1 if tuslar[pygame.K_d] or tuslar[pygame.K_RIGHT] else 0) - (1 if tuslar[pygame.K_a] or tuslar[pygame.K_LEFT] else 0)
        dy = (1 if tuslar[pygame.K_s] or tuslar[pygame.K_DOWN] else 0) - (1 if tuslar[pygame.K_w] or tuslar[pygame.K_UP] else 0)
        hiz_carpan = 1.35 if self.ziplama_yuk > 4 else 1.0
        if self.yavaslama_sayaci > 0:
            self.yavaslama_sayaci -= 1
            hiz_carpan *= 0.52

        if dx != 0 or dy != 0:
            uzunluk = math.hypot(dx, dy)
            nx, ny = dx / uzunluk, dy / uzunluk
            self.bakis_yonu = (nx, ny)
            self.adim_faz += 0.42
            if int(self.adim_faz * 2) % 6 == 0 and self.ziplama_yuk < 4:
                self.ayak_izleri.append({"x": self.oyuncu_rect.centerx, "y": self.oyuncu_rect.bottom - 2, "omur": 16})
            rx = self.oyuncu_rect.move(nx * self.oyuncu_hiz * hiz_carpan, 0)
            if not self._carpisma_var_mi(rx):
                self.oyuncu_rect = rx
            ry = self.oyuncu_rect.move(0, ny * self.oyuncu_hiz * hiz_carpan)
            if not self._carpisma_var_mi(ry):
                self.oyuncu_rect = ry
        else:
            self.adim_faz = 0.0

        self.ayak_izleri = [{"x": iz["x"], "y": iz["y"], "omur": iz["omur"] - 1} for iz in self.ayak_izleri if iz["omur"] > 1]
        if self.boss_odasi_aktif:
            self.kamera_x = 0.0
        else:
            max_kam = max(0.0, float(self.dunya_genisligi - GENISLIK))
            self.kamera_x += (max(0.0, min(max_kam, self.oyuncu_rect.centerx - GENISLIK * 0.35)) - self.kamera_x) * 0.14

        if self.saldiri_sayaci == 0:
            if tuslar[pygame.K_q]:
                self._saldiri_yap(fare_pos, "silah", fare_kullan=False)
            elif fare_basili:
                self._saldiri_yap(fare_pos, "silah", fare_kullan=True)
            elif el_vurus_iste:
                self._saldiri_yap(fare_pos, "el", fare_kullan=False)

        if self.saldiri_efekti > 0:
            kalan_k = []
            for k in self.kutular:
                if self.oyuncu_rect.inflate(44, 44).colliderect(k):
                    self._sandik_kir(k)
                else:
                    kalan_k.append(k)
            self.kutular = kalan_k

        if ok_iste:
            self._ok_at(veri)

        if bomba_iste and self.bomba_bekleme == 0 and self.bomba_hakki > 0:
            self.bomba_hakki -= 1
            self.bombalar.append({"x": float(self.oyuncu_rect.centerx), "y": float(self.oyuncu_rect.centery), "sayac": 52})
            self.bomba_bekleme = 90

        kalan_ok = []
        for o in self.oklar:
            o["x"] += o["vx"]
            o["y"] += o["vy"]
            o["omur"] -= 1
            or_rect = pygame.Rect(int(o["x"]) - 5, int(o["y"]) - 5, 10, 10)
            if o["omur"] <= 0 or any(or_rect.colliderect(d) for d in self.duvarlar):
                continue
            vurdu = False
            for c in self.canavarlar:
                if or_rect.colliderect(c["rect"]):
                    c["can"] -= o["hasar"]
                    self._bildirim_ekle(c["rect"].centerx, c["rect"].top - 14, f"-{o['hasar']}", YESIL_RENGI)
                    vurdu = True
                    break
            if not vurdu:
                kalan_ok.append(o)
        self.oklar = kalan_ok

        kalan_b = []
        for b in self.bombalar:
            b["sayac"] -= 1
            if b["sayac"] <= 0:
                self._patlat(b["x"], b["y"])
            else:
                kalan_b.append(b)
        self.bombalar = kalan_b
        self.patlamalar = [{"x": p["x"], "y": p["y"], "r": p["r"], "omur": p["omur"] - 1} for p in self.patlamalar if p["omur"] > 1]

        kalan_ag = []
        for ag in self.ag_mermileri:
            ag["x"] += ag["vx"]
            ag["y"] += ag["vy"]
            ag["omur"] -= 1
            ag_rect = pygame.Rect(int(ag["x"]) - 7, int(ag["y"]) - 7, 14, 14)
            if ag["omur"] <= 0 or any(ag_rect.colliderect(d) for d in self.duvarlar):
                continue
            if ag_rect.colliderect(self.oyuncu_rect):
                self.yavaslama_sayaci = 110
                self._hasar_al(ag_rect, 1)
                self._bildirim_ekle(self.oyuncu_rect.centerx, self.oyuncu_rect.top - 26, "AĞ! YAVAŞLADIN", (215, 225, 255))
                continue
            kalan_ag.append(ag)
        self.ag_mermileri = kalan_ag

        self.sok_dalgalari = [
            {**s, "r": s["r"] + (s["max_r"] - s["r"]) * 0.22, "omur": s["omur"] - 1}
            for s in self.sok_dalgalari if s["omur"] > 1
        ]

        for t in self.tuzaklar:
            if t["rect"].colliderect(self.oyuncu_rect):
                self._hasar_al(t["rect"], 1)

        for c in list(self.canavarlar):
            if c["can"] <= 0:
                dusen_para = 8 if self.bolum_no <= 2 else (14 if self.bolum_no <= 5 else (65 if c["boss"] else 22))
                for _ in range(c["altin_adet"]):
                    self.yerdeki_altinlar.append({
                        "rect": pygame.Rect(c["rect"].centerx + random.randint(-24, 24), c["rect"].centery + random.randint(-24, 24), 24, 24),
                        "miktar": dusen_para,
                    })
                self.canavarlar.remove(c)
                continue
            if c["vurus_efekt"] > 0:
                c["vurus_efekt"] -= 1
            if c["vurus_sayac"] > 0:
                c["vurus_sayac"] -= 1
            if c["ozel_sayac"] > 0:
                c["ozel_sayac"] -= 1
            vx, vy = self.oyuncu_rect.centerx - c["rect"].centerx, self.oyuncu_rect.centery - c["rect"].centery
            dist = max(1.0, math.hypot(vx, vy))
            nx, ny = vx / dist, vy / dist
            c["bakis"] = (nx, ny)

            if c["muhafiz"]:
                ev_dist = math.hypot(c["ev_x"] - c["rect"].centerx, c["ev_y"] - c["rect"].centery)
                if dist <= 320 and ev_dist <= 260:
                    hedef_x, hedef_y = nx, ny
                else:
                    ev_vx, ev_vy = c["ev_x"] - c["rect"].centerx, c["ev_y"] - c["rect"].centery
                    ev_d = max(1.0, math.hypot(ev_vx, ev_vy))
                    hedef_x, hedef_y = (ev_vx / ev_d, ev_vy / ev_d) if ev_d > 24 else (0.0, 0.0)
                if (hedef_x != 0.0 or hedef_y != 0.0) and dist > 26:
                    c["adim_faz"] += 0.28
                    rx = c["rect"].move(hedef_x * c["hiz"], 0)
                    if not self._carpisma_var_mi(rx, canavar=True):
                        c["rect"] = rx
                    ry = c["rect"].move(0, hedef_y * c["hiz"])
                    if not self._carpisma_var_mi(ry, canavar=True):
                        c["rect"] = ry
            else:
                algilama = 720 if c["boss"] else 500
                if dist <= algilama and dist > 26:
                    c["adim_faz"] += 0.30
                    rx = c["rect"].move(nx * c["hiz"], 0)
                    if not self._carpisma_var_mi(rx, canavar=True):
                        c["rect"] = rx
                    ry = c["rect"].move(0, ny * c["hiz"])
                    if not self._carpisma_var_mi(ry, canavar=True):
                        c["rect"] = ry

            etkin_menzil = max(c["silah_menzil"], c["rect"].w + 52)
            if dist <= etkin_menzil and c["vurus_sayac"] == 0:
                c["vurus_efekt"] = 14
                c["vurus_sayac"] = 30 if c["boss"] else (42 if c["silah_ad"] in ("kilic", "balta") else 30)
                if not cizgi_duvar_kesiyor_mu(c["rect"].center, self.oyuncu_rect.center, self.duvarlar):
                    self._hasar_al(c["rect"], c["hasar"])

            if c["tur"] == "orumcek" and 90 < dist < 390 and c["ozel_sayac"] == 0:
                self.ag_mermileri.append({
                    "x": float(c["rect"].centerx), "y": float(c["rect"].centery),
                    "vx": nx * 5.6, "vy": ny * 5.6, "omur": 80,
                })
                c["ozel_sayac"] = 150

            if c["tur"] == "tepegoz" and dist < (340 if c["boss"] else 185) and c["ozel_sayac"] == 0:
                yaricap = 260 if c["boss"] else 135
                self.sok_dalgalari.append({
                    "x": c["rect"].centerx, "y": c["rect"].centery,
                    "r": 18, "max_r": yaricap, "omur": 28,
                })
                c["ozel_sayac"] = 110 if c["boss"] else 175
                self.sarsinti = 13 if c["boss"] else 7
                self._bildirim_ekle(c["rect"].centerx, c["rect"].top - 24, "ŞOK DALGASI!", TURUNCU_RENGI)
                if dist <= yaricap and not cizgi_duvar_kesiyor_mu(c["rect"].center, self.oyuncu_rect.center, self.duvarlar):
                    self._hasar_al(c["rect"], 3 if c["boss"] else max(1, c["hasar"] // 2 + 1))

        kalan_altin = []
        for a in self.yerdeki_altinlar:
            if a["rect"].colliderect(self.oyuncu_rect):
                self.toplanan_altin += a["miktar"]
                self._bildirim_ekle(a["rect"].centerx, a["rect"].top - 10, f"+{a['miktar']}G", ALTIN_ACIK)
                ses_cal("al")
            else:
                kalan_altin.append(a)
        self.yerdeki_altinlar = kalan_altin

        kalan_can = []
        for h in self.yerdeki_canlar:
            if h["rect"].colliderect(self.oyuncu_rect):
                self.oyuncu_can = min(self.oyuncu_max_can, self.oyuncu_can + h["miktar"])
                self._bildirim_ekle(h["rect"].centerx, h["rect"].top - 10, f"+{h['miktar']}", YESIL_RENGI)
                ses_cal("al")
            else:
                kalan_can.append(h)
        self.yerdeki_canlar = kalan_can
        self.bildirimler = [{"x": b["x"], "y": b["y"] - 1.0, "metin": b["metin"], "renk": b["renk"], "omur": b["omur"] - 1} for b in self.bildirimler if b["omur"] > 1]

        if len(self.canavarlar) == 0 and self.oyuncu_rect.colliderect(self.kapi_rect):
            if self.bolum_no == 10 and not self.boss_odasi_aktif:
                self._kara_buyucu_odasina_gir(reset_hak=True)
            else:
                self.durum = "kazandi"
                tam_temizlik = len(self.yerdeki_altinlar) == 0 and self.toplanan_altin >= max(1, self.toplam_sandik_altini)
                self.ekstra_altin = (500 if self.boss_odasi_aktif else (35 if tam_temizlik else 15)) + self.oyuncu_can * 5
                self.yildiz_sayisi = 3 if (self.boss_odasi_aktif or tam_temizlik) else 2
                ses_cal("kazan")
        elif self.oyuncu_can <= 0 and self.durum == "devam":
            self.oyuncu_can = 0
            if self.boss_odasi_aktif and self.boss_hakki > 1:
                self.boss_hakki -= 1
                self._kara_buyucu_odasina_gir(reset_hak=False)
                ses_cal("hasar")
            else:
                self.boss_hakki = 0
                self.durum = "kaybetti"
                ses_cal("kaybet")

    def ciz(self, yuzey, oyuncu_sprite, silah_sprite, veri):
        sx = random.randint(-self.sarsinti, self.sarsinti) if self.sarsinti > 0 else 0
        sy = random.randint(-self.sarsinti, self.sarsinti) if self.sarsinti > 0 else 0
        ox = -int(self.kamera_x) + sx

        alan_ciz = self.alan.move(ox, sy)
        pygame.draw.rect(yuzey, (26, 16, 44) if self.boss_odasi_aktif else self.zemin_renk, alan_ciz, border_radius=12)
        if self.boss_odasi_aktif:
            pygame.draw.rect(yuzey, MOR_RENGI, alan_ciz, width=5, border_radius=12)
        if self.gorseller.get("zemin"):
            bas_x = max(alan_ciz.left, (alan_ciz.left // 48) * 48)
            for x in range(bas_x, min(GENISLIK + 48, alan_ciz.right), 48):
                for y in range(alan_ciz.top, alan_ciz.bottom - 20, 48):
                    yuzey.blit(pygame.transform.scale(self.gorseller["zemin"], (48, 48)), (x, y + sy))

        for ay in self.altin_yiginlar:
            ar = ay.move(ox, sy)
            if -60 <= ar.right and ar.left <= GENISLIK + 60:
                pygame.draw.ellipse(yuzey, ALTIN_KOYU, ar)
                pygame.draw.ellipse(yuzey, ALTIN_ACIK, ar.inflate(-6, -6))

        for ev in self.evler:
            er = ev.move(ox, sy)
            if -60 <= er.left <= GENISLIK + 60:
                pygame.draw.rect(yuzey, (28, 24, 46), er, border_radius=6)

        for iz in self.ayak_izleri:
            pygame.draw.circle(yuzey, (215, 210, 240), (iz["x"] + ox, iz["y"] + sy), max(2, iz["omur"] // 3), 1)

        for t in self.tuzaklar:
            tr = t["rect"].move(ox, sy)
            if -40 <= tr.right and tr.left <= GENISLIK + 40:
                pygame.draw.rect(yuzey, (72, 26, 42), tr, border_radius=6)
                pygame.draw.rect(yuzey, KIRMIZI_RENGI, tr, width=2, border_radius=6)
                for sx_d in range(tr.x + 8, tr.right - 6, 16):
                    pygame.draw.polygon(yuzey, (238, 242, 255), [(sx_d - 6, tr.bottom - 4), (sx_d + 6, tr.bottom - 4), (sx_d, tr.top + 4)])

        for d in self.duvarlar:
            dr = d.move(ox, sy)
            if -40 <= dr.right and dr.left <= GENISLIK + 40:
                if self.gorseller.get("duvar"):
                    for y in range(dr.top, dr.bottom, 32):
                        yuzey.blit(pygame.transform.scale(self.gorseller["duvar"], (dr.w, min(32, dr.bottom - y))), (dr.x, y))
                pygame.draw.rect(yuzey, (210, 200, 240), dr, width=2, border_radius=6)

        for k in self.kutular:
            kr = k.move(ox, sy)
            if -50 <= kr.right and kr.left <= GENISLIK + 50:
                if self.gorseller.get("kutu"):
                    yuzey.blit(pygame.transform.scale(self.gorseller["kutu"], kr.size), kr.topleft)
                else:
                    pygame.draw.rect(yuzey, (176, 108, 42), kr, border_radius=6)
                pygame.draw.rect(yuzey, ALTIN_ACIK, kr, width=2, border_radius=6)
                pygame.draw.line(yuzey, (255, 240, 160), (kr.left + 4, kr.centery), (kr.right - 4, kr.centery), 2)
                pygame.draw.circle(yuzey, ALTIN_ACIK, (kr.centerx, kr.centery), 4)

        for a in self.yerdeki_altinlar:
            ar = a["rect"].move(ox, sy)
            altin_ciz(yuzey, ar.centerx, ar.centery, 11)
        for h in self.yerdeki_canlar:
            hr = h["rect"].move(ox, sy)
            kalp_ciz(yuzey, hr.centerx, hr.centery, 16, (245, 58, 74))

        kapi_acik = len(self.canavarlar) == 0
        kr = self.kapi_rect.move(ox, sy)
        kapi_ciz(yuzey, kr, kapi_acik, self.gorseller.get("kapi"), pygame.time.get_ticks() // 16, altin_maden=self.boss_odasi_aktif)

        for c in self.canavarlar:
            cr = c["rect"].move(ox, sy)
            c_rect = cr.move(0, int(abs(math.sin(c["adim_faz"])) * -5.0))
            pygame.draw.ellipse(yuzey, (12, 8, 22), (cr.x + 4, cr.bottom - 5, cr.w - 8, 10))
            if c["sprite"]:
                yuzey.blit(c["sprite"], c_rect.topleft)
            if c["vurus_efekt"] > 0:
                bx, by = c["bakis"]
                sx_w, sy_w = c_rect.centerx + int(bx * 26), c_rect.centery + int(by * 26)
                pygame.draw.circle(yuzey, c["silah_renk"], (sx_w, sy_w), 16, 4)
            oran = max(0.0, c["can"] / c["max_can"])
            pygame.draw.rect(yuzey, (40, 20, 30), (c_rect.x, c_rect.y - 10, c_rect.w, 6))
            pygame.draw.rect(yuzey, MOR_RENGI if c["boss"] else KIRMIZI_RENGI, (c_rect.x, c_rect.y - 10, int(c_rect.w * oran), 6))

        for o in self.oklar:
            aci = math.atan2(o["vy"], o["vx"])
            x1, y1 = int(o["x"]) + ox, int(o["y"]) + sy
            x2, y2 = x1 - int(math.cos(aci) * 18), y1 - int(math.sin(aci) * 18)
            pygame.draw.line(yuzey, ALTIN_ACIK, (x2, y2), (x1, y1), 3)

        for b in self.bombalar:
            pygame.draw.circle(yuzey, (30, 30, 38), (int(b["x"]) + ox, int(b["y"]) + sy), 13)
        for p in self.patlamalar:
            pygame.draw.circle(yuzey, (255, 165, 50), (int(p["x"]) + ox, int(p["y"]) + sy), p["r"], 5)

        for ag in self.ag_mermileri:
            ax, ay = int(ag["x"]) + ox, int(ag["y"]) + sy
            pygame.draw.circle(yuzey, (238, 244, 255), (ax, ay), 8, 2)
            pygame.draw.line(yuzey, (210, 225, 255), (ax - 9, ay), (ax + 9, ay), 2)
            pygame.draw.line(yuzey, (210, 225, 255), (ax, ay - 9), (ax, ay + 9), 2)

        for s in self.sok_dalgalari:
            sx_c, sy_c = int(s["x"]) + ox, int(s["y"]) + sy
            pygame.draw.circle(yuzey, (255, 115, 55), (sx_c, sy_c), int(s["r"]), 5)
            if s["r"] > 28:
                pygame.draw.circle(yuzey, ALTIN_ACIK, (sx_c, sy_c), int(s["r"] * 0.65), 2)

        if self.saldiri_efekti > 0:
            p_rect = self.oyuncu_rect.move(ox, sy)
            menzil = self.kilic_menzil if self.saldiri_modu == "silah" else 58
            arc_rect = pygame.Rect(p_rect.centerx - menzil, p_rect.centery - menzil, menzil * 2, menzil * 2)
            pygame.draw.arc(yuzey, (175, 248, 255) if self.saldiri_modu == "silah" else (255, 214, 175), arc_rect, -self.saldiri_aci - 0.65, -self.saldiri_aci + 0.65, 8)

        can_oran = max(0.0, self.oyuncu_can / max(1, self.oyuncu_max_can))
        if self.dokunulmazlik % 8 < 5:
            oyuncu_ciz(yuzey, self.oyuncu_rect.move(ox, sy), oyuncu_sprite, silah_sprite, self.adim_faz, self.bakis_yonu, self.ziplama_yuk, self.kalkan_sayisi, self.gorseller.get("kalkan"), can_oran, self.saldiri_aci if self.saldiri_efekti > 0 else None, self.saldiri_modu)

        for b in self.bildirimler:
            yuzey.blit(FONT_KUCUK.render(b["metin"], True, b["renk"]), (int(b["x"]) + ox - 18, int(b["y"]) + sy))

        if self.hasar_flasi > 0:
            flas = pygame.Surface((GENISLIK, YUKSEKLIK), pygame.SRCALPHA)
            flas.fill((220, 28, 38, min(145, self.hasar_flasi * 8)))
            yuzey.blit(flas, (0, 0))

        boss = next((c for c in self.canavarlar if c["boss"]), None)
        if boss:
            b_bar = pygame.Rect(GENISLIK // 2 - 220, 114, 440, 20)
            pygame.draw.rect(yuzey, (28, 14, 24), b_bar, border_radius=6)
            oran = max(0.0, boss["can"] / max(1, boss["max_can"]))
            pygame.draw.rect(yuzey, MOR_RENGI, (b_bar.x + 2, b_bar.y + 2, int((b_bar.w - 4) * oran), b_bar.h - 4), border_radius=5)
            pygame.draw.rect(yuzey, ALTIN_ACIK, b_bar, width=2, border_radius=6)
            b_yazi = FONT_KUCUK.render(f"KARA BÜYÜCÜ  {max(0, boss['can'])}/{boss['max_can']}  |  ŞANS: {self.boss_hakki}", True, YAZI_RENGI)
            yuzey.blit(b_yazi, b_yazi.get_rect(center=b_bar.center))

        hud_panel = pygame.Rect(24, 74, 390, 34)
        pygame.draw.rect(yuzey, (22, 18, 40), hud_panel, border_radius=8)
        pygame.draw.rect(yuzey, (140, 128, 192), hud_panel, width=2, border_radius=8)
        pygame.draw.rect(yuzey, YESIL_RENGI if can_oran > 0.55 else (TURUNCU_RENGI if can_oran > 0.25 else KIRMIZI_RENGI), (30, 80, int(378 * can_oran), 22), border_radius=6)
        kalp_ciz(yuzey, 48, 91, 14, YAZI_RENGI)
        yuzey.blit(FONT_KUCUK.render(f"{max(0, self.oyuncu_can)}/{self.oyuncu_max_can}", True, YAZI_RENGI), (62, 83))
        if self.gorseller.get("kalkan"):
            yuzey.blit(pygame.transform.scale(self.gorseller["kalkan"], (20, 20)), (120, 81))
        yuzey.blit(FONT_KUCUK.render(f"{self.kalkan_sayisi}", True, YAZI_RENGI), (144, 83))
        pygame.draw.circle(yuzey, TURUNCU_RENGI, (186, 91), 8)
        yuzey.blit(FONT_KUCUK.render(f"{self.bomba_hakki}", True, YAZI_RENGI), (200, 83))
        pygame.draw.line(yuzey, ALTIN_ACIK, (234, 96), (254, 86), 3)
        yuzey.blit(FONT_KUCUK.render(f"{veri['ok_sayisi']}", True, ALTIN_ACIK), (260, 83))
        yuzey.blit(FONT_KUCUK.render(f"x{len(self.canavarlar)}", True, KIRMIZI_RENGI if self.canavarlar else YESIL_RENGI), (345, 83))

        ilerleme = max(0.0, min(1.0, self.oyuncu_rect.centerx / max(1, self.dunya_genisligi)))
        mini_bar = pygame.Rect(GENISLIK - 254, 78, 226, 18)
        pygame.draw.rect(yuzey, (22, 18, 40), mini_bar, border_radius=6)
        pygame.draw.rect(yuzey, ALTIN_ACIK, (mini_bar.x + 2, mini_bar.y + 2, int((mini_bar.w - 4) * ilerleme), mini_bar.h - 4), border_radius=5)
        isaret_x = mini_bar.x + int((mini_bar.w - 8) * ilerleme)
        pygame.draw.circle(yuzey, YAZI_RENGI, (isaret_x + 4, mini_bar.centery), 7)
        yuzey.blit(FONT_KUCUK.render(f"B{self.bolum_no}", True, ALTIN_ACIK), (mini_bar.x - 32, mini_bar.y))

        hikaye_y = FONT_KUCUK.render(BOLUM_HIKAYELERI.get(self.bolum_no, ""), True, YUMUSAK_YAZI)
        yuzey.blit(hikaye_y, (GENISLIK - hikaye_y.get_width() - 28, YUKSEKLIK - 30))

        rozet_x = 24
        for tus, renk in (("Q/Tık", ALTIN_ACIK), ("K", YESIL_RENGI), ("H", MAVI_RENGI), ("E", TURUNCU_RENGI), ("SPACE", MOR_RENGI)):
            r = pygame.Rect(rozet_x, YUKSEKLIK - 34, 66 if tus == "SPACE" else 56, 26)
            pygame.draw.rect(yuzey, (24, 20, 44), r, border_radius=6)
            pygame.draw.rect(yuzey, renk, r, width=2, border_radius=6)
            t = FONT_KUCUK.render(tus, True, YAZI_RENGI)
            yuzey.blit(t, t.get_rect(center=r.center))
            rozet_x += r.w + 8

        if self.duraklatildi and self.durum == "devam":
            perde = pygame.Surface((GENISLIK, YUKSEKLIK), pygame.SRCALPHA)
            perde.fill((12, 10, 24, 195))
            yuzey.blit(perde, (0, 0))
            t = FONT_BASLIK.render("HIZLI MENU", True, ALTIN_ACIK)
            yuzey.blit(t, t.get_rect(center=(GENISLIK // 2, 150)))

        if self.durum != "devam":
            perde = pygame.Surface((GENISLIK, YUKSEKLIK), pygame.SRCALPHA)
            perde.fill((12, 10, 24, 198))
            yuzey.blit(perde, (0, 0))
            final_kazanc = self.durum == "kazandi" and self.bolum_no == 10
            baslik = "KARA BÜYÜCÜ YENİLDİ!" if final_kazanc else (f"{self.ad.upper()}" if self.durum == "kazandi" else "YENILDIN!")
            t1 = FONT_BASLIK.render(baslik, True, ALTIN_ACIK if final_kazanc else (YESIL_RENGI if self.durum == "kazandi" else KIRMIZI_RENGI))
            yuzey.blit(t1, t1.get_rect(center=(GENISLIK // 2, 150)))
            if final_kazanc:
                alt_not = FONT_KUCUK.render("Kara Buyucu dustu ve hazine sandiklari senin!", True, YAZI_RENGI)
                yuzey.blit(alt_not, alt_not.get_rect(center=(GENISLIK // 2, 196)))
            for idx in range(3):
                yildiz_ciz(yuzey, GENISLIK // 2 - 96 + idx * 96, 245, 36, idx < self.yildiz_sayisi)
            if self.durum == "kazandi":
                bonus = FONT_BUTON.render(f"+{self.altin_odul} ODUL  |  +{self.ekstra_altin} BONUS", True, ALTIN_ACIK)
                yuzey.blit(bonus, bonus.get_rect(center=(GENISLIK // 2, 315)))


def ust_bar_ciz(veri, ev_rect=None, altin_goster=True, altin_x=GENISLIK - 170, baslik_ek=None):
    pygame.draw.rect(EKRAN, PANEL_RENGI, (0, 0, GENISLIK, 64))
    pygame.draw.line(EKRAN, (105, 86, 158), (0, 64), (GENISLIK, 64), 2)
    if ev_rect is not None:
        ev_ikonu_ciz(EKRAN, ev_rect)
        EKRAN.blit(FONT_SAYI.render(f"LV.{veri['seviye']}", True, YAZI_RENGI), (92, 18))
    else:
        EKRAN.blit(FONT_SAYI.render(f"LV.{veri['seviye']}", True, YAZI_RENGI), (30, 18))
    if baslik_ek:
        t = FONT_BUTON.render(baslik_ek, True, ALTIN_ACIK)
        EKRAN.blit(t, t.get_rect(center=(GENISLIK // 2, 32)))
    if altin_goster:
        altin_ciz(EKRAN, altin_x, 32, 16)
        EKRAN.blit(FONT_SAYI.render(f"{veri['altin']}", True, ALTIN_ACIK), (altin_x + 26, 18))


def main():
    global SESSIZ
    veri = kayit_yukle()
    muzik_ayarla_bolum(1)
    ekran = "ana_menu"
    bolum_sayfasi = 0
    secili_bolum = veri["acik_bolum"]
    aktif_oyun = None
    hizli_menu_acik = False
    zaman = 0

    figuran_sol = tile_yukle(97, 136) or tile_yukle(98, 136)
    figuran_sag = tile_yukle(84, 136) or tile_yukle(99, 136)
    if figuran_sag:
        figuran_sag = pygame.transform.flip(figuran_sag, True, False)

    karakter_gorselleri = {k["ad"]: tile_yukle(k["tile"], 68) for k in KARAKTERLER}
    silah_gorselleri = {s["ad"]: tile_yukle(s["tile"], 54) for s in SILAHLAR}
    silah_el_gorselleri = {s["ad"]: tile_yukle(s["tile"], 32) for s in SILAHLAR}
    yay_gorselleri = {y["ad"]: tile_yukle(y["tile"], 42) for y in YAYLAR}
    esya_gorselleri = {e["ad"]: tile_yukle(e["tile"], 40) for e in ESYALAR}

    buyucu_baz = tile_yukle(84, 112)
    gorseller = {
        "canavarlar": [g for g in (tile_yukle(i, 46) for i in (108, 109, 110, 121, 122)) if g],
        "kara_buyucu": kara_buyucu_sprite_olustur(buyucu_baz, 112),
        "tas": tile_yukle(42, 44) or tile_yukle(43, 44),
        "kalkan": tile_yukle(117, 24),
        "zemin": tile_yukle(48, 48) or tile_yukle(1, 48),
        "duvar": tile_yukle(16, 48) or tile_yukle(17, 48),
        "kutu": tile_yukle(89, 40) or tile_yukle(90, 40),
        "kapi": tile_yukle(45, 64) or tile_yukle(46, 64),
    }

    menu_bg = ana_menu_arkaplani_olustur([tile_yukle(i, 64) for i in (89, 82, 103, 114, 115, 92)])
    kart_bg = {t: ortam_yuzeyi_olustur(146, 106, t) for t in ("zindan", "orman", "col")}

    ev_rect = pygame.Rect(24, 11, 50, 42)
    btn_basla = Buton(GENISLIK // 2 - 165, 275, 330, 68, "OYUNA BASLA", YESIL_RENGI, (82, 222, 132))
    btn_magaza = Buton(GENISLIK // 2 - 165, 366, 330, 68, "MAGAZA", TURUNCU_RENGI, (255, 178, 76))
    btn_cikis = Buton(GENISLIK // 2 - 165, 457, 330, 62, "CIKIS", KIRMIZI_RENGI, (252, 96, 98))

    btn_cantam = Buton(GENISLIK - 196, 12, 172, 42, "CANTAM", MOR_RENGI, (186, 126, 255))
    btn_magaza_don = Buton(GENISLIK - 196, 12, 172, 42, "MAGAZA", TURUNCU_RENGI, (255, 178, 76))

    btn_sifirla = Buton(GENISLIK - 260, 564, 236, 52, "BOLUMLERI SIFIRLA", KIRMIZI_RENGI, (245, 95, 95))
    btn_onceki = Buton(GENISLIK // 2 - 244, 564, 220, 52, "<- ONCEKI", MAVI_RENGI, (98, 192, 255))
    btn_sonraki = Buton(GENISLIK // 2 + 24, 564, 220, 52, "SONRAKI ->", MAVI_RENGI, (98, 192, 255))

    btn_yuks_can = Buton(56, 578, 285, 44, "CAN +1", YESIL_RENGI, (82, 222, 132))
    btn_yuks_day = Buton(369, 578, 285, 44, "DAYANIKLILIK +1", MAVI_RENGI, (102, 192, 255))
    btn_yuks_guc = Buton(682, 578, 285, 44, "GUC +1", KIRMIZI_RENGI, (248, 98, 98))

    btn_tekrar = Buton(GENISLIK // 2 - 335, 385, 210, 58, "YENIDEN OYNA", TURUNCU_RENGI, (255, 178, 76))
    btn_ilerle = Buton(GENISLIK // 2 - 105, 385, 210, 58, "ILERLE", YESIL_RENGI, (82, 222, 132))
    btn_son_menu = Buton(GENISLIK // 2 + 125, 385, 210, 58, "ANA MENU", MAVI_RENGI, (102, 192, 255))

    btn_h_cantam = Buton(GENISLIK // 2 - 150, 215, 300, 48, "CANTAM", MOR_RENGI, (186, 126, 255))
    btn_h_bolum = Buton(GENISLIK // 2 - 150, 272, 300, 48, "BOLUMLERE CIK", MAVI_RENGI, (102, 192, 255))
    btn_h_yeniden = Buton(GENISLIK // 2 - 150, 329, 300, 48, "YENIDEN BASLAT", TURUNCU_RENGI, (255, 178, 76))
    btn_h_menu = Buton(GENISLIK // 2 - 150, 386, 300, 48, "ANA MENU", (110, 102, 162), (140, 132, 192))
    btn_h_sonlandir = Buton(GENISLIK // 2 - 150, 443, 300, 48, "OYUNU SONLANDIR", KIRMIZI_RENGI, (252, 96, 98))

    while True:
        fare_pos = pygame.mouse.get_pos()
        fare_basili = pygame.mouse.get_pressed()[0]
        tuslar = pygame.key.get_pressed()
        bomba_iste = zipla_iste = el_vurus_iste = ok_iste = False
        zaman += 1

        aktif_kar_ad = veri["secili_karakter"]
        aktif_yuks = veri["karakter_yukseltmeleri"][aktif_kar_ad]

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                kayit_kaydet(veri)
                pygame.quit()
                sys.exit()

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_m:
                    SESSIZ = not SESSIZ
                    muzik_ayarla_bolum(secili_bolum)
                elif ekran == "oyun" and aktif_oyun:
                    if event.key in (pygame.K_ESCAPE, pygame.K_p) and aktif_oyun.durum == "devam":
                        hizli_menu_acik = not hizli_menu_acik
                        aktif_oyun.duraklatildi = hizli_menu_acik
                    elif not aktif_oyun.duraklatildi:
                        if event.key == pygame.K_e:
                            bomba_iste = True
                        elif event.key == pygame.K_SPACE:
                            zipla_iste = True
                        elif event.key == pygame.K_h:
                            el_vurus_iste = True
                        elif event.key == pygame.K_k:
                            ok_iste = True

            if hizli_menu_acik and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if ev_rect.collidepoint(event.pos):
                    hizli_menu_acik = False
                    if aktif_oyun:
                        aktif_oyun.duraklatildi = False
                elif btn_h_cantam.tiklandi_mi(event):
                    hizli_menu_acik = False
                    ekran = "cantam"
                elif btn_h_bolum.tiklandi_mi(event):
                    hizli_menu_acik = False
                    veri["esyalar"]["Kalkan"] = 0
                    kayit_kaydet(veri)
                    ekran = "bolumler"
                elif btn_h_yeniden.tiklandi_mi(event) and aktif_oyun:
                    hizli_menu_acik = False
                    aktif_oyun = OyunBolumu(secili_bolum, veri, gorseller)
                elif btn_h_menu.tiklandi_mi(event):
                    hizli_menu_acik = False
                    veri["esyalar"]["Kalkan"] = 0
                    kayit_kaydet(veri)
                    ekran = "ana_menu"
                elif btn_h_sonlandir.tiklandi_mi(event):
                    kayit_kaydet(veri)
                    pygame.quit()
                    sys.exit()
                continue

            if ekran == "ana_menu":
                if btn_basla.tiklandi_mi(event):
                    ekran = "bolumler"
                    bolum_sayfasi = 0
                elif btn_magaza.tiklandi_mi(event):
                    ekran = "magaza"
                elif btn_cikis.tiklandi_mi(event):
                    kayit_kaydet(veri)
                    pygame.quit()
                    sys.exit()

            elif ekran == "bolumler":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and ev_rect.collidepoint(event.pos):
                    hizli_menu_acik = True
                elif btn_sifirla.tiklandi_mi(event):
                    veri["acik_bolum"] = 1
                    secili_bolum = 1
                    kayit_kaydet(veri)
                elif bolum_sayfasi > 0 and btn_onceki.tiklandi_mi(event):
                    bolum_sayfasi -= 1
                elif bolum_sayfasi < 2 and btn_sonraki.tiklandi_mi(event):
                    bolum_sayfasi += 1
                elif bolum_sayfasi == 0 and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    bas_x = (GENISLIK - (5 * 146 + 4 * 24)) // 2
                    for i in range(10):
                        bno = i + 1
                        rect = pygame.Rect(bas_x + (i % 5) * 170, 192 + (i // 5) * 148, 146, 106)
                        if rect.collidepoint(event.pos):
                            if bno <= veri["acik_bolum"]:
                                secili_bolum = bno
                                aktif_oyun = OyunBolumu(secili_bolum, veri, gorseller)
                                ekran = "oyun"
                            else:
                                ses_cal("hasar")

            elif ekran == "magaza":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and ev_rect.collidepoint(event.pos):
                    hizli_menu_acik = True
                elif btn_cantam.tiklandi_mi(event):
                    ekran = "cantam"
                elif btn_yuks_can.tiklandi_mi(event) and aktif_yuks["can"] < 5 and veri["altin"] >= 70:
                    veri["altin"] -= 70; aktif_yuks["can"] += 1; ses_cal("al"); kayit_kaydet(veri)
                elif btn_yuks_day.tiklandi_mi(event) and aktif_yuks["dayaniklilik"] < 5 and veri["altin"] >= 85:
                    veri["altin"] -= 85; aktif_yuks["dayaniklilik"] += 1; ses_cal("al"); kayit_kaydet(veri)
                elif btn_yuks_guc.tiklandi_mi(event) and aktif_yuks["guc"] < 5 and veri["altin"] >= 100:
                    veri["altin"] -= 100; aktif_yuks["guc"] += 1; ses_cal("al"); kayit_kaydet(veri)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for i, k in enumerate(KARAKTERLER):
                        rect = pygame.Rect(42 + i * 192, 122, 180, 125)
                        if rect.collidepoint(event.pos):
                            if k["ad"] in veri["sahip_karakterler"]:
                                veri["secili_karakter"] = k["ad"]; kayit_kaydet(veri)
                            elif veri["altin"] >= k["fiyat"]:
                                veri["altin"] -= k["fiyat"]; veri["sahip_karakterler"].append(k["ad"]); veri["secili_karakter"] = k["ad"]; ses_cal("al"); kayit_kaydet(veri)
                    for i, s in enumerate(SILAHLAR):
                        rect = pygame.Rect(95 + i * 285, 258, 260, 74)
                        if rect.collidepoint(event.pos):
                            if s["ad"] in veri["sahip_silahlar"]:
                                veri["secili_silah"] = s["ad"]; kayit_kaydet(veri)
                            elif veri["altin"] >= s["fiyat"]:
                                veri["altin"] -= s["fiyat"]; veri["sahip_silahlar"].append(s["ad"]); veri["secili_silah"] = s["ad"]; ses_cal("al"); kayit_kaydet(veri)
                    for i, y in enumerate(YAYLAR):
                        rect = pygame.Rect(95 + i * 285, 342, 260, 72)
                        if rect.collidepoint(event.pos):
                            if y["ad"] in veri["sahip_yaylar"]:
                                veri["secili_yay"] = y["ad"]; kayit_kaydet(veri)
                            elif veri["altin"] >= y["fiyat"]:
                                veri["altin"] -= y["fiyat"]; veri["sahip_yaylar"].append(y["ad"]); veri["secili_yay"] = y["ad"]; ses_cal("al"); kayit_kaydet(veri)
                    for i, e in enumerate(ESYALAR):
                        rect = pygame.Rect(95 + i * 285, 424, 260, 70)
                        if rect.collidepoint(event.pos) and veri["altin"] >= e["fiyat"]:
                            veri["altin"] -= e["fiyat"]
                            if e["ad"] == "Ok Paketi":
                                veri["ok_sayisi"] += 12
                            else:
                                veri["esyalar"][e["ad"]] = veri["esyalar"].get(e["ad"], 0) + 1
                            ses_cal("al"); kayit_kaydet(veri)

            elif ekran == "cantam":
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and ev_rect.collidepoint(event.pos):
                    hizli_menu_acik = True
                elif btn_magaza_don.tiklandi_mi(event):
                    ekran = "magaza"
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for idx, ad in enumerate(veri["sahip_yaylar"]):
                        kutu = pygame.Rect(56 + idx * 204, 466, 188, 76)
                        if kutu.collidepoint(event.pos):
                            veri["secili_yay"] = ad
                            ses_cal("al")
                            kayit_kaydet(veri)

            elif ekran == "oyun" and aktif_oyun:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and ev_rect.collidepoint(event.pos):
                    hizli_menu_acik = True
                    aktif_oyun.duraklatildi = True
                elif aktif_oyun.durum != "devam":
                    if btn_tekrar.tiklandi_mi(event):
                        aktif_oyun = OyunBolumu(secili_bolum, veri, gorseller)
                    elif aktif_oyun.durum == "kazandi" and btn_ilerle.tiklandi_mi(event):
                        veri["altin"] += aktif_oyun.toplanan_altin + aktif_oyun.altin_odul + aktif_oyun.ekstra_altin
                        if secili_bolum == veri["acik_bolum"] and veri["acik_bolum"] < 10:
                            veri["acik_bolum"] += 1
                        secili_bolum = min(10, secili_bolum + 1)
                        veri["esyalar"]["Kalkan"] = 0
                        kayit_kaydet(veri)
                        aktif_oyun = OyunBolumu(secili_bolum, veri, gorseller)
                    elif btn_son_menu.tiklandi_mi(event):
                        veri["altin"] += aktif_oyun.toplanan_altin + (aktif_oyun.altin_odul + aktif_oyun.ekstra_altin if aktif_oyun.durum == "kazandi" else 0)
                        if aktif_oyun.durum == "kazandi" and secili_bolum == veri["acik_bolum"] and veri["acik_bolum"] < 10:
                            veri["acik_bolum"] += 1
                        veri["esyalar"]["Kalkan"] = 0
                        kayit_kaydet(veri)
                        ekran = "ana_menu"

        if ekran == "ana_menu":
            EKRAN.blit(menu_bg, (0, 0))
            ust_bar_ciz(veri, ev_rect=None, altin_goster=False)
            t = FONT_BASLIK.render("ZINDAN MACERASI", True, ALTIN_ACIK)
            EKRAN.blit(t, t.get_rect(center=(GENISLIK // 2, 162)))
            hik = FONT_KUCUK.render("10. Bolumde Kara Buyucu odasina gir ve hazineyi al.", True, YUMUSAK_YAZI)
            EKRAN.blit(hik, hik.get_rect(center=(GENISLIK // 2, 212)))
            sal = int(math.sin(zaman * 0.08) * 6)
            if figuran_sol:
                EKRAN.blit(figuran_sol, (105, 320 + sal))
            if figuran_sag:
                EKRAN.blit(figuran_sag, (782, 320 - sal))
            for b in (btn_basla, btn_magaza, btn_cikis):
                b.ciz(EKRAN, fare_pos)

        elif ekran == "bolumler":
            tur = ortam_turu(bolum_sayfasi)
            EKRAN.blit(ortam_yuzeyi_olustur(GENISLIK, YUKSEKLIK, tur), (0, 0))
            ust_bar_ciz(veri, ev_rect=ev_rect, altin_goster=True, baslik_ek="BOLUMLER")
            bas_x = (GENISLIK - (5 * 146 + 4 * 24)) // 2
            for i in range(10):
                bno = bolum_sayfasi * 10 + i + 1
                rect = pygame.Rect(bas_x + (i % 5) * 170, 192 + (i // 5) * 148, 146, 106)
                EKRAN.blit(kart_bg[tur], rect.topleft)
                if bolum_sayfasi == 0:
                    aktif = bno <= veri["acik_bolum"]
                    if not aktif:
                        sis = pygame.Surface(rect.size, pygame.SRCALPHA)
                        sis.fill((20, 18, 36, 150))
                        EKRAN.blit(sis, rect.topleft)
                        kilit_ciz(EKRAN, rect.centerx, rect.centery - 4)
                    else:
                        no = FONT_ALT_BASLIK.render(str(bno), True, YAZI_RENGI)
                        EKRAN.blit(no, no.get_rect(center=(rect.centerx, rect.y + 34)))
                        ad_y = FONT_KUCUK.render(BOLUM_ISIMLERI.get(bno, ""), True, ALTIN_ACIK)
                        EKRAN.blit(ad_y, ad_y.get_rect(center=(rect.centerx, rect.bottom - 20)))
                    gecildi = bno < veri["acik_bolum"]
                    su_anki = (bno == secili_bolum)
                    if su_anki:
                        cerceve_renk, cerceve_kalin = (40, 245, 120), 6
                        pygame.draw.rect(EKRAN, (40, 245, 120), rect.inflate(6, 6), width=2, border_radius=13)
                    elif gecildi:
                        cerceve_renk, cerceve_kalin = (52, 128, 86), 2
                    elif aktif:
                        cerceve_renk, cerceve_kalin = ALTIN_ACIK, 3
                    else:
                        cerceve_renk, cerceve_kalin = (120, 114, 150), 2
                    pygame.draw.rect(EKRAN, cerceve_renk, rect, width=cerceve_kalin, border_radius=10)
                else:
                    yk = FONT_YAKINDA.render("YAKINDA", True, ALTIN_ACIK)
                    EKRAN.blit(yk, yk.get_rect(center=rect.center))
            if bolum_sayfasi > 0:
                btn_onceki.ciz(EKRAN, fare_pos)
            if bolum_sayfasi < 2:
                btn_sonraki.ciz(EKRAN, fare_pos)
            btn_sifirla.ciz(EKRAN, fare_pos)

        elif ekran == "magaza":
            EKRAN.fill((24, 20, 44))
            ust_bar_ciz(veri, ev_rect=ev_rect, altin_goster=True, altin_x=GENISLIK - 340, baslik_ek="MAGAZA")
            btn_cantam.ciz(EKRAN, fare_pos)
            for i, k in enumerate(KARAKTERLER):
                rect = pygame.Rect(42 + i * 192, 122, 180, 125)
                secili = veri["secili_karakter"] == k["ad"]
                pygame.draw.rect(EKRAN, (38, 34, 68), rect, border_radius=12)
                pygame.draw.rect(EKRAN, YESIL_RENGI if secili else (115, 108, 158), rect, width=3 if secili else 2, border_radius=12)
                if karakter_gorselleri.get(k["ad"]):
                    EKRAN.blit(karakter_gorselleri[k["ad"]], (rect.centerx - 34, rect.y + 8))
                durum = "SECILI" if secili else ("SEC" if k["ad"] in veri["sahip_karakterler"] else f"{k['fiyat']}G")
                EKRAN.blit(FONT_KUCUK.render(f"{k['ad']} - {durum}", True, ALTIN_ACIK), (rect.x + 12, rect.bottom - 24))
            for i, s in enumerate(SILAHLAR):
                rect = pygame.Rect(95 + i * 285, 258, 260, 74)
                secili = veri["secili_silah"] == s["ad"]
                pygame.draw.rect(EKRAN, (38, 34, 68), rect, border_radius=12)
                pygame.draw.rect(EKRAN, YESIL_RENGI if secili else (115, 108, 158), rect, width=2, border_radius=12)
                if silah_gorselleri.get(s["ad"]):
                    EKRAN.blit(pygame.transform.scale(silah_gorselleri[s["ad"]], (42, 42)), (rect.x + 12, rect.y + 16))
                EKRAN.blit(FONT_BUTON.render(f"{s['ad']} (+{s['hasar_ek']})", True, YAZI_RENGI), (rect.x + 64, rect.y + 12))
                EKRAN.blit(FONT_KUCUK.render("KUSANILDI" if secili else ("KUSAN" if s["ad"] in veri["sahip_silahlar"] else f"{s['fiyat']}G"), True, ALTIN_ACIK), (rect.x + 64, rect.y + 44))
            for i, y in enumerate(YAYLAR):
                rect = pygame.Rect(95 + i * 285, 342, 260, 72)
                secili = veri.get("secili_yay") == y["ad"]
                pygame.draw.rect(EKRAN, (42, 34, 72), rect, border_radius=12)
                pygame.draw.rect(EKRAN, ALTIN_ACIK if secili else (115, 108, 158), rect, width=2, border_radius=12)
                if yay_gorselleri.get(y["ad"]):
                    EKRAN.blit(yay_gorselleri[y["ad"]], (rect.x + 14, rect.y + 15))
                EKRAN.blit(FONT_BUTON.render(f"{y['ad']} ({y['hasar']})", True, YAZI_RENGI), (rect.x + 66, rect.y + 10))
                EKRAN.blit(FONT_KUCUK.render("SECILI" if secili else ("CANTADA" if y["ad"] in veri["sahip_yaylar"] else f"{y['fiyat']}G"), True, YESIL_RENGI if secili else ALTIN_ACIK), (rect.x + 66, rect.y + 42))
            for i, e in enumerate(ESYALAR):
                rect = pygame.Rect(95 + i * 285, 424, 260, 70)
                pygame.draw.rect(EKRAN, (38, 34, 68), rect, border_radius=12)
                pygame.draw.rect(EKRAN, (115, 108, 158), rect, width=2, border_radius=12)
                if esya_gorselleri.get(e["ad"]):
                    EKRAN.blit(esya_gorselleri[e["ad"]], (rect.x + 14, rect.y + 15))
                adet = veri["ok_sayisi"] if e["ad"] == "Ok Paketi" else veri["esyalar"].get(e["ad"], 0)
                EKRAN.blit(FONT_BUTON.render(f"{e['ad']} ({adet})", True, YAZI_RENGI), (rect.x + 66, rect.y + 10))
                EKRAN.blit(FONT_KUCUK.render(f"{e['aciklama']} - {e['fiyat']}G", True, ALTIN_ACIK), (rect.x + 66, rect.y + 42))
            kademe_bar_ciz(EKRAN, 105, 535, aktif_yuks["can"], YESIL_RENGI)
            kademe_bar_ciz(EKRAN, 476, 535, aktif_yuks["dayaniklilik"], MAVI_RENGI)
            kademe_bar_ciz(EKRAN, 738, 535, aktif_yuks["guc"], KIRMIZI_RENGI)
            for b in (btn_yuks_can, btn_yuks_day, btn_yuks_guc):
                b.ciz(EKRAN, fare_pos)

        elif ekran == "cantam":
            EKRAN.fill((22, 18, 42))
            ust_bar_ciz(veri, ev_rect=ev_rect, altin_goster=True, altin_x=GENISLIK - 340, baslik_ek="CANTAM")
            btn_magaza_don.ciz(EKRAN, fare_pos)
            EKRAN.blit(FONT_BUTON.render(f"KARAKTERLER  |  OK: {veri['ok_sayisi']}", True, ALTIN_ACIK), (56, 92))
            for idx, ad in enumerate(veri["sahip_karakterler"]):
                kutu = pygame.Rect(56 + idx * 184, 128, 170, 114)
                secili = veri["secili_karakter"] == ad
                pygame.draw.rect(EKRAN, (38, 34, 68), kutu, border_radius=12)
                pygame.draw.rect(EKRAN, YESIL_RENGI if secili else (115, 108, 158), kutu, width=3 if secili else 2, border_radius=12)
                if karakter_gorselleri.get(ad):
                    EKRAN.blit(karakter_gorselleri[ad], (kutu.centerx - 34, kutu.y + 10))
                EKRAN.blit(FONT_KUCUK.render(ad, True, YAZI_RENGI), FONT_KUCUK.render(ad, True, YAZI_RENGI).get_rect(center=(kutu.centerx, kutu.bottom - 18)))

            EKRAN.blit(FONT_BUTON.render("SILAHLAR", True, MAVI_RENGI), (56, 268))
            for idx, ad in enumerate(veri["sahip_silahlar"]):
                kutu = pygame.Rect(56 + idx * 204, 304, 188, 86)
                secili = veri["secili_silah"] == ad
                pygame.draw.rect(EKRAN, (38, 34, 68), kutu, border_radius=12)
                pygame.draw.rect(EKRAN, ALTIN_ACIK if secili else MAVI_RENGI, kutu, width=3 if secili else 2, border_radius=12)
                if silah_gorselleri.get(ad):
                    EKRAN.blit(pygame.transform.scale(silah_gorselleri[ad], (46, 46)), (kutu.x + 12, kutu.centery - 23))
                EKRAN.blit(FONT_BUTON.render(ad, True, YAZI_RENGI), (kutu.x + 66, kutu.centery - 12))

            EKRAN.blit(FONT_BUTON.render("YAYLAR", True, ALTIN_ACIK), (56, 422))
            for idx, ad in enumerate(veri["sahip_yaylar"]):
                kutu = pygame.Rect(56 + idx * 204, 466, 188, 76)
                secili = veri.get("secili_yay") == ad
                pygame.draw.rect(EKRAN, (42, 34, 72), kutu, border_radius=12)
                pygame.draw.rect(EKRAN, ALTIN_ACIK if secili else MAVI_RENGI, kutu, width=3 if secili else 2, border_radius=12)
                if yay_gorselleri.get(ad):
                    EKRAN.blit(yay_gorselleri[ad], (kutu.x + 12, kutu.centery - 21))
                EKRAN.blit(FONT_BUTON.render(ad, True, YAZI_RENGI), (kutu.x + 60, kutu.centery - 12))

            sahip_esyalar = [(k, v) for k, v in veri["esyalar"].items() if v > 0]
            for idx, (ad, adet) in enumerate(sahip_esyalar):
                kutu = pygame.Rect(56 + idx * 224, 556, 208, 66)
                pygame.draw.rect(EKRAN, (38, 34, 68), kutu, border_radius=12)
                pygame.draw.rect(EKRAN, YESIL_RENGI, kutu, width=2, border_radius=12)
                if esya_gorselleri.get(ad):
                    EKRAN.blit(esya_gorselleri[ad], (kutu.x + 12, kutu.centery - 20))
                EKRAN.blit(FONT_BUTON.render(f"{ad} x{adet}", True, YAZI_RENGI), (kutu.x + 60, kutu.centery - 12))

        elif ekran == "oyun" and aktif_oyun:
            EKRAN.fill((22, 18, 40))
            ust_bar_ciz(veri, ev_rect=ev_rect, altin_goster=True, baslik_ek=f"{aktif_oyun.bolum_no}. {aktif_oyun.ad}")
            aktif_oyun.guncelle(tuslar, fare_pos, fare_basili, bomba_iste, zipla_iste, el_vurus_iste, ok_iste, veri)
            aktif_oyun.ciz(EKRAN, karakter_gorselleri.get(veri["secili_karakter"]), silah_el_gorselleri.get(veri["secili_silah"]), veri)
            if aktif_oyun.durum != "devam":
                btn_tekrar.ciz(EKRAN, fare_pos)
                if aktif_oyun.durum == "kazandi" and aktif_oyun.bolum_no < 10:
                    btn_ilerle.ciz(EKRAN, fare_pos)
                btn_son_menu.ciz(EKRAN, fare_pos)

        if hizli_menu_acik:
            perde = pygame.Surface((GENISLIK, YUKSEKLIK), pygame.SRCALPHA)
            perde.fill((12, 10, 24, 195))
            EKRAN.blit(perde, (0, 0))
            t = FONT_ALT_BASLIK.render("EV MENUSU", True, ALTIN_ACIK)
            EKRAN.blit(t, t.get_rect(center=(GENISLIK // 2, 170)))
            for b in (btn_h_cantam, btn_h_bolum, btn_h_yeniden, btn_h_menu, btn_h_sonlandir):
                b.ciz(EKRAN, fare_pos)

        pygame.display.flip()
        SAAT.tick(FPS)


if __name__ == "__main__":
    main()