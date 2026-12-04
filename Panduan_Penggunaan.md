# Tumpuk Uji Coba Gratis Google AI Pro

## Fungsi

Memindai semua uji coba gratis Pro yang masih tersedia pada akun, mengurutkannya berdasarkan durasi (terpendek di awal, terpanjang di akhir), memasukkannya sekaligus ke satu halaman checkout Play, lalu mengaktifkan semuanya bersamaan.

**Tagihan hari ini: US$0.00**

## Cara Penggunaan

Untuk pengalaman terlengkap (disarankan), klik dua kali **`AIO.bat`** (atau jalankan `python AIO.py`). Fitur `AIO`:
- Otomatis mendeteksi `adb.exe`, MuMu Player (dan deduplikasi alias port), serta `frida-server`
- Otomatis memasang `frida` dari `requirements.txt` jika dijalankan di PC baru
- Memindai **5 SKU utama** (atau tekan `S` di menu untuk memindai seluruh **19 SKU**)
- Memisahkan tabel **SKU TERSEDIA** (`US$0.00`) vs **TIDAK TERSEDIA**, hanya menumpuk SKU yang tersedia, atau memilih 1 / beberapa SKU dengan konfirmasi jelas sebelum checkout

Atau gunakan skrip lama/khusus berikut:

1. Jalankan emulator (sudah ROOT dan terpasang Google One)
2. Login ke akun Google target
3. Klik dua kali **`Aktifkan_Tumpuk_Trial_Pro.bat`**
4. **Skrip akan menampilkan semua perangkat yang online; tempelkan nomor seri perangkat yang ingin dioperasikan**
   (Contoh: `127.0.0.1:16448`)
   [!] Jika ada beberapa perangkat online, **wajib ditentukan secara manual**, jika tidak skrip akan menolak berjalan untuk mencegah salah akun
5. Periksa hasil pemindaian, pastikan tertulis "Tagihan hari ini US$0.00"
6. Di emulator, ketuk **[Langganan]**
7. Muncul halaman konfirmasi akhir -> **ketuk [Langganan] sekali lagi**
8. Tunggu hingga "Sedang memproses" selesai (**jangan putus koneksi selama 15 detik ini**)

Jika hanya ingin melihat uji coba apa saja yang tersedia, klik dua kali `Pindai_Saja_Tanpa_Checkout.bat`.

Jika hanya ingin mengambil uji coba tunggal **12 bulan (`g1.play.2tb.ai.student`) tanpa ditumpuk**, klik dua kali **`12M.bat`** (atau jalankan `python 12M.py`).

Jika ingin memindai 5 SKU pilihan (`12m`, `6m`, `4m`, `3m`, `2m`) terlebih dahulu lalu memilih **tumpuk semua yang tersedia** atau **klaim salah satu/beberapa saja**, klik dua kali **`collector.bat`** (atau jalankan `python collector.py`).

## Hasil Uji Nyata (2026-12-04, Akun Region US)

```
g1.play.2tb.ai.student   Kedaluwarsa 2027-12-04   12 bulan
g1.2tb.ai.6months_eft    Kedaluwarsa 2027-06-04    6 bulan
g1.2tb.ai.4months_eft    Kedaluwarsa 2027-04-04    4 bulan
g1.play.2tb.ai           Kedaluwarsa 2027-03-04    3 bulan
g1.2tb.ai.2months_eft    Kedaluwarsa 2027-02-04    2 bulan
------------------------------------------------
Tagihan hari ini                  US$0.00
Paket Google One saat ini         Google AI Pro (5 TB)
Kuota penyimpanan                 5 TB (sebelumnya 15 GB)
```

## Cara Kerja

`BillingFlowParams.setProductDetailsParamsList()` milik Play menerima **lebih dari satu** `ProductDetailsParams`.

Dengan memasukkan 5 SKU uji coba gratis sekaligus, Play menerima semuanya dengan total harga $0.00, dan ke-5 uji coba aktif secara bersamaan.

```python
items = [
    {"product": "g1.2tb.ai.2months_eft",  "offerToken": T1, "keep": False},
    {"product": "g1.play.2tb.ai",         "offerToken": T2, "keep": False},
    {"product": "g1.2tb.ai.4months_eft",  "offerToken": T3, "keep": False},
    {"product": "g1.2tb.ai.6months_eft",  "offerToken": T4, "keep": False},
    {"product": "g1.play.2tb.ai.student", "offerToken": T5, "keep": False},
]
bridge.launch({"action": "launch", "items": items, ...})
```

## Syarat Penyaringan Uji Coba yang Benar

Offer uji coba memiliki **dua phase** (masa gratis + masa berbayar berikutnya), bukan 1:

```python
phases = row.get("phases")
if phases and int(phases[0].get("micros") or -1) == 0:
    # phases[0] adalah masa gratis, phases[1] baru harga $19.99
    picked.append(...)
```

Jika ditulis `len(phases) == 1`, tidak ada satu pun yang akan lolos penyaringan.

## Kendala Umum & Solusi

| Gejala | Penyebab | Penanganan |
|---|---|---|
| Halaman checkout menampilkan "serta N lainnya" | Normal, hanya menampilkan 3 item secara terbuka | Abaikan, semua sudah terpilih |
| Setelah klik Langganan muncul tombol "Langganan" lagi | Itu halaman konfirmasi akhir | Klik sekali lagi |
| "Sedang memproses" -> "Tidak ada koneksi internet" | **Putus koneksi saat transaksi, pesanan batal** | Ulangi, pastikan koneksi stabil selama 15 detik ini |
| "Terjadi masalah di sisi kami" | Sisa pop-up dari kegagalan sebelumnya | Tekan tombol kembali untuk menutup lalu coba lagi |
| Halaman langganan menampilkan "Batalkan sebelum 4 Feb 2027" | Batas batal dihitung dari paket yang **terpendek** | Normal |
| Beranda Google One masih bertuliskan "Total 15 GB" | Cache aplikasi | Paksa berhenti + hapus `StorageDetailsCache` lalu buka ulang |

## Pengelolaan Selanjutnya

Ke-5 uji coba **diperpanjang secara terpisah** dengan tanggal kedaluwarsa berbeda:

```
2027-02-04  g1.2tb.ai.2months_eft     ->  Mulai ditagih $19.99/bulan
2027-03-04  g1.play.2tb.ai            ->  Mulai ditagih $19.99/bulan
2027-04-04  g1.2tb.ai.4months_eft     ->  Mulai ditagih $19.99/bulan
2027-06-04  g1.2tb.ai.6months_eft     ->  Mulai ditagih $19.99/bulan
2027-12-04  g1.play.2tb.ai.student    ->  Mulai ditagih $19.99/bulan
```

Agar tidak tertagih: buka `Play -> Pembayaran & langganan -> Langganan` sebelum masing-masing paket jatuh tempo dan batalkan satu per satu paket terkait.

**Membatalkan langganan != langsung kehilangan manfaat**; manfaat tetap aktif hingga tanggal kedaluwarsa paket tersebut.

## Prasyarat

```
Windows + Python 3.9+
Android emulator (MuMu/LDPlayer), sudah ROOT
Google One dan Play Store terpasang di perangkat
Koneksi stabil ke layanan Google (terutama selama 15 detik saat transaksi)
Akun wajib [tidak memiliki langganan Google One yang sedang aktif]
```

## Struktur Direktori

```
<folder-proyek>\
  AIO.bat                          Suite interaktif utama (rekomendasi, siap copy antar PC)
  AIO.py                           Skrip AIO interaktif (5 SKU / 19 SKU + pratinjau checkout)
  Aktifkan_Tumpuk_Trial_Pro.bat    Program tumpuk langsung semua uji coba
  collector.bat                    Peluncur collector 5 SKU (scan dulu lalu pilih tumpuk/tunggal)
  collector.py                     Skrip collector 5 SKU interaktif
  12M.bat                          Peluncur uji coba tunggal 12M (g1.play.2tb.ai.student)
  12M.py                           Skrip uji coba tunggal 12M (tanpa penumpukan)
  Pindai_Saja_Tanpa_Checkout.bat   Hanya melihat uji coba yang tersedia
  Panduan_Penggunaan.md            Panduan penggunaan
  pro_trials.py                    Logika inti
  requirements.txt                 Dependensi Python (`frida>=16.0.0`)
  _plan_a_lib\                     Pustaka bridge billing Frida (jangan diubah logikanya)
    multiline_ultra.py
    plan_a_device.py
    modules\module_910.apk         Billing 9.1.0, wajib ada
```

## Daftar SKU Uji Coba yang Sudah Terverifikasi

```
g1.2tb.ai.18months_eft      18 bulan
g1.2tb.ai.15months_eft      15 bulan
g1.2tb.ai.12months_eft      12 bulan
g1.2tb.ai.6months_eft        6 bulan
g1.2tb.ai.4months_eft        4 bulan
g1.2tb.ai.3months_eft        3 bulan
g1.2tb.ai.2months_eft        2 bulan
g1.2tb.ai.1month_eft         1 bulan
g1.2tb.ai.subs_variant      12 bulan
g1.play.2tb.ai               3 bulan
g1.play.2tb.ai.student      12 bulan
```

Kombinasi yang didapat tiap akun bisa berbeda -- SKU yang sudah pernah dipakai tidak akan muncul di hasil kueri dan otomatis dilewati oleh skrip.
