# SUNUM AKICILIĞI ANALİZ PROGRAMI - BOZ213 final
# Akış: ses -> metin -> dolgular -> hesap -> rapor
# "[m02...]" notları, aynı yapının kullanıldığı ders labını gösterir.

from ornekler import ORNEK, ORNEKLER      # kendi yazdığım modül


# ---------- 1. HATALAR ----------

class KayitError(Exception):            # [m02u03L02 QueueError, m02u03L04 WeekDayError]
    pass


# ---------- 2. YARDIMCI FONKSİYONLAR ----------

def yalinlastir(metin):
    """'Iıı,' -> 'ııı' : küçük harfe çevirir, noktalamayı atar."""
    metin = metin.replace('I', 'ı').replace('İ', 'i').lower()    # [m02u02L03, L04 replace]
    sonuc = ''
    for ch in metin:                    # [m02u02L02 Sezar: harf harf gezme, isalpha]
        if ch.isalpha():
            sonuc += ch
    return sonuc


def iki_basamak(sayi):                  # [m02u03L03 two_digits]
    s = str(sayi)
    if len(s) == 1:
        s = '0' + s
    return s


GENISLIK = 60                           # çerçevenin iç genişliği (karakter)


def cizgi(sol, sag):
    return sol + '═' * (GENISLIK + 2) + sag


def satir(metin=''):
    """Metni çerçevenin içine yerleştirir, sağını boşlukla doldurur."""
    return '║ ' + metin.ljust(GENISLIK) + ' ║'


def baslik(metin):
    return [cizgi('╔', '╗'), satir(metin.center(GENISLIK)), cizgi('╠', '╣')]


def cubuk(deger, en_cok):
    """20 karakterlik çubuk: cubuk(50, 100) yarısı dolu çizer."""
    dolu = min(20, int(deger / en_cok * 20))
    return '█' * dolu + '░' * (20 - dolu)


# ---------- 3. KELİME ----------

class Kelime:                           # [m02u03L05 Point: gizli alan + get metotları]
    def __init__(self, metin, baslangic, bitis):
        if bitis < baslangic:
            raise KayitError("Kelimenin bitişi başlangıcından önce olamaz: " + metin)
        self.__metin = metin
        self.__baslangic = baslangic    # saniye
        self.__bitis = bitis            # saniye

    def get_metin(self):
        return self.__metin

    def get_baslangic(self):
        return self.__baslangic

    def get_bitis(self):
        return self.__bitis

    def sonraki_bosluk(self, diger):    # [m02u03L05 distance_from_point: nesne parametre alır]
        """Bu kelimeyle sonraki kelime arasındaki boşluk (saniye)."""
        return diger.get_baslangic() - self.__bitis

    def __str__(self):                  # [m02u03L03, L04 __str__]
        return self.__metin


# ---------- 4. SESİ METNE ÇEVİRME ----------

class Transkriptor:
    """Üst sınıf. Doğrudan kullanılmaz, alt sınıflar cevir() metodunu yazar."""

    def cevir(self, kaynak):
        raise NotImplementedError("cevir() alt sınıfta yazılmalı")


class WhisperTranskriptor(Transkriptor):            # [m02u03L01 class CountingStack(Stack)]
    """Ses dosyasını hazır faster-whisper modeliyle metne çevirir."""

    def __init__(self, model_adi='small'):
        self.__model_adi = model_adi
        self.__istem = 'Iıı, eee, şey, yani, ııı, hani, işte...'

    def cevir(self, kaynak):
        try:
            from faster_whisper import WhisperModel
        except ImportError:                         # [m02u03L04: hatayı yakala, kendi hatanı fırlat]
            raise KayitError("Önce şunu kurun: pip install -r requirements.txt")
        model = WhisperModel(self.__model_adi, device='cpu', compute_type='int8')
        try:
            bolumler, bilgi = model.transcribe(kaynak, language='tr', word_timestamps=True,
                                               initial_prompt=self.__istem)
            kelimeler = []
            for bolum in bolumler:
                for k in bolum.words:
                    kelimeler.append(Kelime(k.word.strip(), k.start, k.end))
        except (OSError, ValueError):
            raise KayitError("Ses dosyası açılamadı: " + kaynak)
        return kelimeler


class ElleDuzeltilmisTranskriptor(Transkriptor):
    """Hazır metni okur. Her satır: kelime başlangıç bitiş"""

    def cevir(self, kaynak):
        kelimeler = []
        for satir in kaynak.strip().split('\n'):
            try:
                metin, baslangic, bitis = satir.split()
                kelimeler.append(Kelime(metin, float(baslangic), float(bitis)))
            except ValueError:
                raise KayitError("Satır hatalı: " + satir)
        return kelimeler


# ---------- 5. DOLGU BULMA ----------

class DolguTespitci:
    """Üst sınıf. Alt sınıflar tespit_et() metodunu yazar."""

    def tespit_et(self, kelimeler):
        raise NotImplementedError("tespit_et() alt sınıfta yazılmalı")


class SozlukTespitci(DolguTespitci):
    """Sözlükteki bütün sözcükleri dolgu sayar."""

    __sozluk = ['şey', 'yani', 'işte', 'hani', 'falan', 'filan']    # [m02u03L04 sınıf değişkeni __names]

    def ses_mi(self, metin):
        """'ııı' veya 'eee' gibi aynı harfin uzatılması mı?"""
        return len(metin) >= 2 and metin[0] in 'ıe' and metin == metin[0] * len(metin)

    def tespit_et(self, kelimeler):
        dolgular = []
        for kelime in kelimeler:
            metin = yalinlastir(kelime.get_metin())
            if metin in SozlukTespitci.__sozluk or self.ses_mi(metin):
                dolgular.append(kelime)
        return dolgular


class BaglamTespitci(SozlukTespitci):
    """Sözlüğün bulduklarını alır, anlamlı kullanılanları eler."""

    __sey_oncesi = ['bir', 'her', 'çok', 'başka', 'bu', 'şu', 'o', 'hiçbir', 'aynı']

    def tespit_et(self, kelimeler):
        adaylar = SozlukTespitci.tespit_et(self, kelimeler)     # [m02u03L01 Stack.pop(self)]
        dolgular = []
        for i in range(len(kelimeler)):
            if kelimeler[i] in adaylar and self.__dolgu_mu(kelimeler, i):
                dolgular.append(kelimeler[i])
        return dolgular

    def __dolgu_mu(self, kelimeler, i):
        metin = yalinlastir(kelimeler[i].get_metin())
        onceki = ''
        sonraki = ''
        bosluk = 0
        if i > 0:
            onceki = yalinlastir(kelimeler[i - 1].get_metin())
        if i < len(kelimeler) - 1:
            sonraki = yalinlastir(kelimeler[i + 1].get_metin())
            bosluk = kelimeler[i].sonraki_bosluk(kelimeler[i + 1])

        if metin == 'şey':                      # "her şey", "bir şey" dolgu değildir
            return onceki not in BaglamTespitci.__sey_oncesi
        if metin == 'yani' or metin == 'işte':  # yanında "ııı" varsa ya da ardından durulduysa dolgudur
            return self.ses_mi(onceki) or self.ses_mi(sonraki) or bosluk >= 0.3
        return True


# ---------- 6. HESAPLAMA ----------

class GostergeHesaplayici:
    def __init__(self, esik=0.5):               # [m02u03L03 Timer: varsayılan parametre]
        self.__esik = esik                      # bu süre ve üzeri boşluk duraksamadır (saniye)

    def sure(self, kelimeler):
        if len(kelimeler) == 0:
            raise KayitError("Kayıtta konuşma bulunamadı.")
        toplam = kelimeler[-1].get_bitis() - kelimeler[0].get_baslangic()
        if toplam <= 0:
            raise KayitError("Kayıt süresi sıfır olamaz.")
        return toplam

    def duraksama_suresi(self, kelimeler):      # [m02u03L06 Triangle.perimeter: komşuları gezip toplama]
        toplam = 0
        for i in range(len(kelimeler) - 1):
            bosluk = round(kelimeler[i].sonraki_bosluk(kelimeler[i + 1]), 3)
            if bosluk >= self.__esik:
                toplam += bosluk
        return toplam

    def konusma_hizi(self, kelimeler):
        return len(kelimeler) / (self.sure(kelimeler) / 60)

    def artikulasyon_hizi(self, kelimeler):
        net = self.sure(kelimeler) - self.duraksama_suresi(kelimeler)
        if net <= 0:
            raise KayitError("Kayıtta ölçülebilir konuşma yok.")
        return len(kelimeler) / (net / 60)

    def duraksama_orani(self, kelimeler):
        return self.duraksama_suresi(kelimeler) / self.sure(kelimeler) * 100

    def dolgu_sikligi(self, kelimeler, dolgular):
        return len(dolgular) / len(kelimeler) * 100


# ---------- 7. RAPOR ----------

def oneri_ver(hiz, siklik, duraksama):
    """Hıza, dolgu sıklığına ve duraksamaya göre öneri listesi döndürür."""
    # Sınırlar geçicidir, pilot kayıtlarla güncellenecek.
    oneriler = []
    if hiz > 160:
        oneriler.append("Hızlı konuşmuşsun, biraz yavaşla.")
    elif hiz < 100:
        oneriler.append("Yavaş konuşmuşsun, daha çok prova yap.")
    else:
        oneriler.append("Konuşma hızın uygun.")
    if siklik == 0:
        oneriler.append("Hiç dolgu sözcük kullanmamışsın, tebrikler.")
    elif siklik <= 5:
        oneriler.append("Dolgu sözcük kullanımın az.")
    elif duraksama > 25:
        oneriler.append("Dolgu ve duraksaman fazla, konuya biraz daha çalış.")
    else:
        oneriler.append("Dolgu sözcüğün fazla, yerine kısa bir nefes al.")
    return oneriler


class Rapor:
    def __init__(self, sure, hiz, artikulasyon, siklik, duraksama, dolgular):
        self.__sure = int(sure)
        self.__hiz = hiz
        self.__artikulasyon = artikulasyon
        self.__siklik = siklik
        self.__duraksama = duraksama
        self.__dolgular = dolgular

    def __dolgu_say(self):
        """Her dolgunun kaç kez geçtiğini sayar: {'şey': 2, 'ııı': 1}"""
        sayac = {}                              # sözlük (dict)
        for d in self.__dolgular:
            metin = yalinlastir(str(d))
            sayac[metin] = sayac.get(metin, 0) + 1
        return sayac

    def __olcum(self, ad, deger, birim, en_cok):
        yazi = str(round(deger, 1)) + ' ' + birim
        return satir(ad.ljust(20) + yazi.ljust(18) + cubuk(deger, en_cok))

    def __str__(self):                          # print(rapor) bunu çağırır
        satirlar = baslik("SUNUM AKICILIĞI RAPORU")
        satirlar.append(satir("Süre".ljust(20) + iki_basamak(self.__sure // 60) + ":" + iki_basamak(self.__sure % 60)))
        satirlar.append(self.__olcum("Konuşma hızı", self.__hiz, "kelime/dk", 200))
        satirlar.append(self.__olcum("Artikülasyon hızı", self.__artikulasyon, "kelime/dk", 200))
        satirlar.append(self.__olcum("Dolgu sıklığı", self.__siklik, "/ 100 kelime", 20))
        satirlar.append(self.__olcum("Duraksama oranı", self.__duraksama, "%", 100))
        satirlar.append(cizgi('╠', '╣'))
        satirlar.append(satir("BULUNAN DOLGULAR"))
        sayac = self.__dolgu_say()
        for metin in sayac:
            satirlar.append(satir("  " + metin.ljust(18) + str(sayac[metin]) + " kez"))
        if len(sayac) == 0:
            satirlar.append(satir("  yok"))
        satirlar.append(cizgi('╠', '╣'))
        satirlar.append(satir("ÖNERİ"))
        for oneri in oneri_ver(self.__hiz, self.__siklik, self.__duraksama):
            satirlar.append(satir("  - " + oneri))
        satirlar.append(cizgi('╚', '╝'))
        return '\n'.join(satirlar)              # [m02u02L04 join]


class RaporUretici:
    def olustur(self, hesaplayici, kelimeler, dolgular):
        return Rapor(hesaplayici.sure(kelimeler),
                     hesaplayici.konusma_hizi(kelimeler),
                     hesaplayici.artikulasyon_hizi(kelimeler),
                     hesaplayici.dolgu_sikligi(kelimeler, dolgular),
                     hesaplayici.duraksama_orani(kelimeler),
                     dolgular)


# ---------- 8. ANA SINIF ----------

class SunumAnalizci:                            # [m02u03L06 Triangle: başka nesnelerden oluşur]
    def __init__(self, transkriptor, tespitci, hesaplayici, rapor_uretici):
        self.__transkriptor = transkriptor
        self.__tespitci = tespitci
        self.__hesaplayici = hesaplayici
        self.__rapor_uretici = rapor_uretici

    def analiz_et(self, kaynak):
        kelimeler = self.__transkriptor.cevir(kaynak)
        dolgular = self.__tespitci.tespit_et(kelimeler)
        return self.__rapor_uretici.olustur(self.__hesaplayici, kelimeler, dolgular)


# ---------- 9. PROGRAM ----------

def menu_goster():
    satirlar = baslik("SUNUM AKICILIĞI ANALİZ PROGRAMI")
    satirlar.append(satir())
    satirlar.append(satir("  [1]  Hazır örnekleri analiz et"))
    satirlar.append(satir("  [2]  Ses dosyasını analiz et"))
    satirlar.append(satir("  [3]  Çıkış"))
    satirlar.append(satir())
    satirlar.append(cizgi('╚', '╝'))
    print('\n' + '\n'.join(satirlar))


def secim_al():
    secim = 0
    while secim == 0:                           # [m02u02L02: doğru değer girilene kadar sor]
        try:
            secim = int(input("Seçiminiz: "))
            if secim not in range(1, 4):
                raise ValueError
        except ValueError:
            secim = 0
            print("Lütfen 1, 2 veya 3 girin!")
    return secim


def ornek_sec():
    adlar = list(ORNEKLER)                      # sözlüğün anahtarları: örnek adları
    print()
    for i in range(len(adlar)):
        print("  " + str(i + 1) + ") " + adlar[i])
    try:
        no = int(input("Örnek numarası: "))
        if no not in range(1, len(adlar) + 1):
            raise ValueError
        return ORNEKLER[adlar[no - 1]]
    except ValueError:
        print("Geçersiz numara, ilk örnek açılıyor.")
        return ORNEK


def main():
    secim = 0
    while secim != 3:                           # 3 seçilene kadar menüye döner
        menu_goster()
        secim = secim_al()
        if secim == 1:
            transkriptor = ElleDuzeltilmisTranskriptor()
            kaynak = ornek_sec()
        elif secim == 2:
            transkriptor = WhisperTranskriptor()
            kaynak = input("Ses dosyasının adı (örn. kayit.wav): ").strip()
        else:
            print("Görüşmek üzere!")
            continue

        analizci = SunumAnalizci(transkriptor, BaglamTespitci(), GostergeHesaplayici(), RaporUretici())
        try:
            print(analizci.analiz_et(kaynak))
        except KayitError as hata:
            print("Hata:", hata)


if __name__ == '__main__':
    main()
