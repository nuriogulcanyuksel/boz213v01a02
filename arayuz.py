# SUNUM AKICILIĞI - PENCERELİ ARAYÜZ
# Hesapları yapmaz; kendi modülümüz sunum_analiz.py'yi import edip sonucu gösterir.

import tkinter as tk
from tkinter import filedialog

from ornekler import ORNEKLER
from sunum_analiz import (BaglamTespitci, ElleDuzeltilmisTranskriptor,
                          GostergeHesaplayici, KayitError, WhisperTranskriptor, oneri_ver)

LACIVERT = '#14213D'
KOYU = '#1D2D50'
TURUNCU = '#E07A3F'
ACIK = '#F7F6F2'
GRI = '#A9B4CC'
YAZI = 'Segoe UI'


class Kart(tk.Frame):                           # kalıtım: Kart, tkinter'ın Frame sınıfından türer
    """Bir göstergeyi büyük sayı ve çubukla gösterir."""

    def __init__(self, ust, ad, birim, en_cok):
        tk.Frame.__init__(self, ust, bg=KOYU, padx=18, pady=14)
        self.__en_cok = en_cok
        tk.Label(self, text=ad, bg=KOYU, fg=GRI, font=(YAZI, 11)).pack(anchor='w')
        self.__sayi = tk.Label(self, text='-', bg=KOYU, fg=ACIK, font=(YAZI, 26, 'bold'))
        self.__sayi.pack(anchor='w')
        tk.Label(self, text=birim, bg=KOYU, fg=GRI, font=(YAZI, 10)).pack(anchor='w')
        self.__cubuk = tk.Canvas(self, width=150, height=8, bg='#33476E', highlightthickness=0)
        self.__cubuk.pack(anchor='w', pady=(10, 0))

    def goster(self, deger):
        self.__sayi.config(text=str(round(deger, 1)))
        self.__cubuk.delete('all')
        uzunluk = min(1, deger / self.__en_cok) * 150
        self.__cubuk.create_rectangle(0, 0, uzunluk, 8, fill=TURUNCU, width=0)


class Pencere(tk.Tk):
    def __init__(self):
        tk.Tk.__init__(self)
        self.title('Sunum Akıcılığı Analiz Programı')
        self.configure(bg=LACIVERT, padx=32, pady=24)
        self.resizable(False, False)

        tk.Label(self, text='Sunum Akıcılığı Analizi', bg=LACIVERT, fg=ACIK,
                 font=(YAZI, 24, 'bold')).pack(anchor='w')
        self.__durum = tk.Label(self, text='Başlamak için bir seçenek seçin.', bg=LACIVERT, fg=GRI, font=(YAZI, 11))
        self.__durum.pack(anchor='w', pady=(0, 16))

        ornekler = tk.Frame(self, bg=LACIVERT)
        ornekler.pack(anchor='w', pady=(0, 10))
        for ad in ORNEKLER:                     # her örnek için bir buton
            self.__buton(ornekler, ad, lambda secilen=ad: self.ornek_analiz(secilen), TURUNCU, LACIVERT)

        butonlar = tk.Frame(self, bg=LACIVERT)
        butonlar.pack(anchor='w', pady=(0, 20))
        self.__buton(butonlar, 'Ses dosyası seç', self.ses_analiz, '#33476E', ACIK)
        self.__buton(butonlar, 'Çıkış', self.destroy, KOYU, GRI)

        kartlar = tk.Frame(self, bg=LACIVERT)
        kartlar.pack(anchor='w')
        self.__hiz = Kart(kartlar, 'Konuşma hızı', 'kelime/dk', 200)
        self.__artikulasyon = Kart(kartlar, 'Artikülasyon hızı', 'kelime/dk', 200)
        self.__siklik = Kart(kartlar, 'Dolgu sıklığı', '100 kelimede', 20)
        self.__duraksama = Kart(kartlar, 'Duraksama oranı', '%', 100)
        for kart in [self.__hiz, self.__artikulasyon, self.__siklik, self.__duraksama]:
            kart.pack(side='left', padx=(0, 12))

        self.__oneri = tk.Label(self, text='', bg=LACIVERT, fg=TURUNCU, font=(YAZI, 13, 'bold'))
        self.__oneri.pack(anchor='w', pady=(16, 0))

        tk.Label(self, text='Metin (turuncu olanlar dolgu)', bg=LACIVERT, fg=GRI,
                 font=(YAZI, 11)).pack(anchor='w', pady=(12, 6))
        self.__metin = tk.Text(self, height=7, width=1, bg=KOYU, fg=ACIK, font=(YAZI, 13), wrap='word',
                               relief='flat', highlightthickness=0, padx=16, pady=12, state='disabled')
        self.__metin.tag_config('dolgu', background=TURUNCU, foreground=LACIVERT)
        self.__metin.pack(fill='x')

    def __buton(self, ust, yazi, komut, zemin, renk):
        tk.Button(ust, text=yazi, command=komut, bg=zemin, fg=renk, activebackground=ACIK,
                  relief='flat', highlightthickness=0, font=(YAZI, 12, 'bold'), padx=20, pady=8, cursor='hand2').pack(side='left', padx=(0, 12))

    def ornek_analiz(self, ad):
        self.__analiz(ElleDuzeltilmisTranskriptor(), ORNEKLER[ad])

    def ses_analiz(self):
        dosya = filedialog.askopenfilename(filetypes=[('Ses dosyası', '*.wav *.mp3 *.m4a')])
        if dosya != '':
            self.__durum.config(text='Ses yazıya çevriliyor, bekleyin. Pencere kısa süre donabilir...')
            self.update()
            self.__analiz(WhisperTranskriptor(), dosya)

    def __analiz(self, transkriptor, kaynak):   # çok biçimlilik: hangi transkriptor gelirse gelsin cevir()
        hesap = GostergeHesaplayici()
        try:
            kelimeler = transkriptor.cevir(kaynak)
            dolgular = BaglamTespitci().tespit_et(kelimeler)
            self.__hiz.goster(hesap.konusma_hizi(kelimeler))
            self.__artikulasyon.goster(hesap.artikulasyon_hizi(kelimeler))
            self.__siklik.goster(hesap.dolgu_sikligi(kelimeler, dolgular))
            self.__duraksama.goster(hesap.duraksama_orani(kelimeler))
        except KayitError as hata:
            self.__durum.config(text='Hata: ' + str(hata))
            return
        oneriler = oneri_ver(hesap.konusma_hizi(kelimeler), hesap.dolgu_sikligi(kelimeler, dolgular),
                             hesap.duraksama_orani(kelimeler))
        self.__oneri.config(text=' '.join(oneriler))
        self.__metni_yaz(kelimeler, dolgular)
        self.__durum.config(text=str(len(kelimeler)) + ' kelime, ' + str(len(dolgular)) + ' dolgu bulundu.')

    def __metni_yaz(self, kelimeler, dolgular):
        self.__metin.config(state='normal')
        self.__metin.delete('1.0', 'end')
        for kelime in kelimeler:
            if kelime in dolgular:
                self.__metin.insert('end', str(kelime), 'dolgu')
            else:
                self.__metin.insert('end', str(kelime))
            self.__metin.insert('end', ' ')
        self.__metin.config(state='disabled')


if __name__ == '__main__':
    Pencere().mainloop()
