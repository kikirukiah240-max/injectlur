# -*- coding: utf-8 -*-
"""
Alat Aktivasi Tumpuk Uji Coba Pro
--------------------------------------------------
1. Memindai semua SKU uji coba gratis Google AI Pro yang diketahui
2. Hanya menyaring paket uji coba asli dengan tagihan "Hari ini $0.00"
3. Mengurutkan berdasarkan durasi uji coba (terpendek di awal, terpanjang di akhir)
4. Memasukkan semuanya sekaligus ke satu halaman checkout Play; cukup klik langganan untuk menumpuk semuanya

Penggunaan:
    python pro_trials.py                     # Pindai + buka halaman checkout
    python pro_trials.py --scan              # Hanya memindai, tidak membuka checkout
    python pro_trials.py --serial 127.0.0.1:16448 --scan
    python pro_trials.py --list-devices      # Tampilkan daftar perangkat yang online
"""

import argparse
import os
import re
import subprocess
import sys


# ---------------------------------------------------------------------------
# Daftar SKU Kandidat
# ---------------------------------------------------------------------------
CANDIDATE_SKUS = [
    "g1.2tb.ai.18months_eft",
    "g1.2tb.ai.15months_eft",
    "g1.2tb.ai.12months_eft",
    "g1.2tb.ai.9months_eft",
    "g1.2tb.ai.6months_eft",
    "g1.2tb.ai.4months_eft",
    "g1.2tb.ai.3months_eft",
    "g1.2tb.ai.2months_eft",
    "g1.2tb.ai.1month_eft",
    "g1.2tb.ai.subs_variant",
    "g1.5tb.ai.12months_eft",
    "g1.5tb.ai.6months_eft",
    "g1.30tb.ai.12months_eft",
    "g1.play.2tb.ai",
    "g1.play.2tb.ai.student",
    "g1.play.ai",
    "g1.ai.2tb.12months_eft",
    "g1.ai.5tb.12months_eft",
    "g1.gemini.2tb.12months_eft",
]


# ---------------------------------------------------------------------------
# Periode -> Jumlah Bulan
# ---------------------------------------------------------------------------
_PERIOD_RE = re.compile(r"P(?:(\d+)Y)?(?:(\d+)M)?(?:(\d+)W)?(?:(\d+)D)?")


def period_to_months(period):
    if not period:
        return 0.0
    m = _PERIOD_RE.fullmatch(str(period).strip())
    if not m:
        return 0.0
    years = int(m.group(1) or 0)
    months = int(m.group(2) or 0)
    weeks = int(m.group(3) or 0)
    days = int(m.group(4) or 0)
    return years * 12 + months + weeks * 7 / 30.0 + days / 30.0


def months_label(months):
    if months <= 0:
        return "?"
    if abs(months - round(months)) < 0.01:
        n = int(round(months))
        if n % 12 == 0 and n >= 12:
            return "%d bulan (%d tahun)" % (n, n // 12)
        return "%d bulan" % n
    return "%.1f bulan" % months


# ---------------------------------------------------------------------------
# Perangkat adb
# ---------------------------------------------------------------------------
def adb_path():
    for p in ("C:\\Users\\%s\\AppData\\Local\\Android\\Sdk\\platform-tools\\adb.exe" % os.environ.get("USERNAME", ""),
              "adb.exe", "adb"):
        if p.startswith("C:") and not os.path.exists(p):
            continue
        try:
            subprocess.run([p, "version"], stdin=subprocess.DEVNULL, capture_output=True, timeout=8, check=True)
            return p
        except Exception:
            continue
    return "adb"


def list_devices():
    """Mengembalikan daftar perangkat yang online."""
    adb = adb_path()
    # Hubungkan port umum terlebih dahulu
    try:
        for port in ("16384", "16416", "16448", "7555", "62001", "21503"):
            subprocess.run([adb, "connect", "127.0.0.1:%s" % port],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=8)
    except Exception:
        pass
    try:
        out = subprocess.run([adb, "devices"], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                             timeout=15, encoding="utf-8", errors="replace").stdout
    except Exception:
        return []
    devices = []
    for line in out.splitlines()[1:]:
        line = line.strip()
        if not line or "\t" not in line:
            continue
        serial, state = line.split("\t", 1)
        if state.strip() == "device":
            devices.append(serial.strip())
    return devices


def choose_serial(explicit):
    """Menentukan perangkat yang digunakan. explicit diprioritaskan; jika hanya ada satu gunakan itu, jika banyak perangkat minta ditentukan."""
    devices = list_devices()
    if explicit:
        if explicit not in devices:
            print("[!] Perangkat yang ditentukan %s tidak online, yang online adalah: %s" % (explicit, devices or "(tidak ada)"))
            # Coba hubungkan langsung
            adb = adb_path()
            subprocess.run([adb, "connect", explicit], stdin=subprocess.DEVNULL, capture_output=True, timeout=10)
            devices = list_devices()
            if explicit not in devices:
                return None, devices
        return explicit, devices
    if len(devices) == 1:
        return devices[0], devices
    if not devices:
        return None, devices
    return None, devices          # Jangan pilih default saat banyak perangkat, hindari salah akun


# ---------------------------------------------------------------------------
# Muat pustaka bridge (dan paksa tentukan perangkat, memperbaiki bug pustaka mengabaikan --serial)
# ---------------------------------------------------------------------------
HERE = os.path.dirname(os.path.abspath(__file__))
LIB_DIRS = [os.path.join(HERE, "_plan_a_lib"), HERE]


def load_bridge(serial):
    for p in LIB_DIRS:
        if os.path.isdir(p) and p not in sys.path:
            sys.path.insert(0, p)

    try:
        import multiline_ultra as M
    except Exception as exc:
        print("[X] Tidak dapat mengimpor pustaka bridge billing: %s" % exc)
        print("    Pastikan direktori _plan_a_lib berada sejajar dengan skrip ini.")
        raise SystemExit(1)

    try:
        import plan_a_device as device
    except Exception as exc:
        print("[X] Tidak dapat mengimpor modul perangkat: %s" % exc)
        raise SystemExit(1)

    # Perbaikan penting: pick_device() pada pustaka bridge akan menimpa SERIAL,
    # ganti menjadi fungsi kosong lalu tetapkan SERIAL secara manual.
    device.SERIAL = serial
    device.pick_device = lambda: None
    return M


# ---------------------------------------------------------------------------
# Pemindaian
# ---------------------------------------------------------------------------
def scan_trials(bridge, candidates):
    print("[1/3] Memeriksa %d SKU kandidat ..." % len(candidates))
    try:
        offers = bridge.query(candidates)
    except Exception as exc:
        print("      [X] Gagal memeriksa: %s" % exc)
        print("          Penyebab umum: koneksi internet terputus, Play belum siap, atau frida terputus")
        return None
    print("      Mengembalikan %d offer" % len(offers))

    trials = []
    seen = set()
    for row in offers:
        prod = row.get("product")
        token = row.get("token")
        if not prod or not token or prod in seen:
            continue
        phases = row.get("phases")
        if not isinstance(phases, list) or not phases:
            continue
        head = phases[0]
        try:
            raw_micros = head.get("micros")
            micros = int(-1 if raw_micros is None else raw_micros)
        except (TypeError, ValueError):
            continue
        if micros != 0:
            continue
        period = head.get("period")
        months = period_to_months(period)
        if months <= 0:
            continue
        seen.add(prod)
        trials.append({
            "product": prod,
            "offerId": row.get("id") or "(base)",
            "token": token,
            "period": period,
            "months": months,
        })

    trials.sort(key=lambda x: x["months"])
    return trials


def print_trials(trials):
    if not trials:
        print("      [X] Tidak ada uji coba gratis yang tersedia")
        return
    print("\n[2/3] Uji coba gratis tersedia (diurutkan berdasarkan durasi, terlama di akhir):")
    print("      %-3s %-32s %-16s %s" % ("#", "SKU", "Offer", "Durasi"))
    print("      " + "-" * 70)
    for i, t in enumerate(trials, 1):
        print("      %-3d %-32s %-16s %s"
              % (i, t["product"], t["offerId"], months_label(t["months"])))
    print("      " + "-" * 70)
    span = trials[-1]["months"]
    print("      Total %d paket, terlama %s, tersingkat %s"
          % (len(trials), months_label(span), months_label(trials[0]["months"])))
    print("      Manfaat berlangsung sekitar %s (mengikuti yang terlama, bukan dijumlahkan)" % months_label(span))


# ---------------------------------------------------------------------------
# Buka halaman checkout
# ---------------------------------------------------------------------------
def launch_stack(bridge, trials):
    if not trials:
        print("[X] Tidak ada uji coba yang dapat diaktifkan")
        return False
    items = [{"product": t["product"], "offerToken": t["token"], "keep": False}
             for t in trials]
    msg = {
        "action": "launch",
        "stage": "stack-trials",
        "oldToken": "",
        "items": items,
        "expectedProducts": [t["product"] for t in trials],
    }
    print("\n[3/3] Membuka halaman checkout untuk %d uji coba ..." % len(items))
    try:
        launched = bridge.launch(msg)
    except Exception as exc:
        print("      [X] Gagal membuka: %s" % exc)
        print("          Penyebab umum: koneksi internet terputus, pesanan sebelumnya masih diproses, atau cache Play bermasalah")
        return False
    if isinstance(launched, dict) and launched.get("code", 0) != 0:
        print("      [X] Gagal membuka checkout (kode %s): %s" % (
            launched.get("code"), launched.get("message") or "Play Billing error",
        ))
        return False
    print("      [OK] Halaman checkout berhasil dibuka")
    return True


# ---------------------------------------------------------------------------
# Titik masuk
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Aktivasi Tumpuk Uji Coba Pro")
    ap.add_argument("--serial", default=None, help="Nomor seri perangkat adb, contoh: 127.0.0.1:16448")
    ap.add_argument("--scan", action="store_true", help="Hanya memindai, tidak membuka halaman checkout")
    ap.add_argument("--list-devices", action="store_true", help="Tampilkan daftar perangkat yang online")
    ap.add_argument("--skus", default=None, help="Daftar SKU kustom, dipisahkan koma")
    args = ap.parse_args()

    if args.list_devices:
        devs = list_devices()
        if devs:
            print("Perangkat online:")
            for d in devs:
                print("  " + d)
        else:
            print("Tidak ada perangkat yang online")
        return 0

    serial, devices = choose_serial(args.serial)
    if not serial:
        if not devices:
            print("[X] Tidak ada perangkat yang online. Silakan jalankan emulator terlebih dahulu dan aktifkan debugging ADB.")
        else:
            print("[X] Terdeteksi beberapa perangkat, wajib tentukan satu menggunakan --serial agar tidak salah akun:")
            for d in devices:
                print("      " + d)
            print("    Contoh: python pro_trials.py --serial %s" % devices[0])
        return 1

    print("Perangkat: %s\n" % serial)

    candidates = CANDIDATE_SKUS
    if args.skus:
        candidates = [s.strip() for s in args.skus.split(",") if s.strip()]

    M = load_bridge(serial)
    try:
        with M.FridaBridge() as bridge:
            trials = scan_trials(bridge, candidates)
            if trials is None:
                return 1
            print_trials(trials)
            if args.scan:
                print("\n(Mode --scan, tidak membuka halaman checkout)")
                return 0
            if not trials:
                return 1
            ok = launch_stack(bridge, trials)
            if ok:
                print("""
---------------------------------------------------------------
Periksa halaman checkout di emulator:

  * Judul "Google AI Pro (5 TB) + N lainnya"
  * Tagihan hari ini HARUS US$0.00
  * Tampilan "serta N lainnya" hanya lipatan tampilan, bukan item terlewat

Jika sudah sesuai:
  1. Ketuk [Langganan]
  2. Muncul halaman konfirmasi akhir (durasi tiap paket + "Batalkan sebelum XX")
  3. Ketuk [Langganan] sekali lagi
  4. Tunggu hingga "Sedang memproses" selesai -- JANGAN putus koneksi selama 15 detik ini

[!] Koneksi terputus pada 15 detik proses transaksi akan membuat pesanan batal dan harus mengulang.
---------------------------------------------------------------""")
            return 0 if ok else 1
    except Exception as exc:
        print("\n[X] Terjadi kesalahan saat berjalan: %s" % exc)
        print("    Jika ini masalah koneksi frida, buka ulang Google One di emulator lalu coba lagi.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
