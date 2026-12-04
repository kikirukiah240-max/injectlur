# -*- coding: utf-8 -*-
"""
Alat Aktivasi Uji Coba Tunggal 12 Bulan (g1.play.2tb.ai.student)
--------------------------------------------------
1. Terhubung otomatis ke adb.exe, MuMu Player, dan frida-server
2. Hanya memindai SKU tunggal `g1.play.2tb.ai.student` (tanpa penumpukan)
3. Memastikan tersedia offer uji coba gratis dengan tagihan hari ini US$0.00
4. Membuka halaman checkout Play hanya untuk 1 SKU tersebut

Penggunaan:
    python 12M.py                           # Deteksi otomatis MuMu + buka checkout
    python 12M.py --scan                    # Hanya memindai, tidak membuka checkout
    python 12M.py --serial 127.0.0.1:16384
    python 12M.py --list-devices            # Tampilkan daftar perangkat unik yang online
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB_DIR = os.path.join(HERE, "_plan_a_lib")
if os.path.isdir(LIB_DIR) and LIB_DIR not in sys.path:
    sys.path.insert(0, LIB_DIR)

from pro_trials import (
    launch_stack,
    load_bridge,
    print_trials,
    scan_trials,
)

TARGET_SKU = "g1.play.2tb.ai.student"


def _device_module():
    import plan_a_device as device
    return device


def list_devices_auto():
    """Temukan adb.exe + MuMu Player otomatis dan kembalikan daftar serial unik."""
    return _device_module().list_devices_auto()


def resolve_serial_auto(explicit=None, allow_prompt=True):
    """Pilih perangkat otomatis untuk MuMu/ADB (menggabungkan alias duplikat)."""
    return _device_module().resolve_serial(explicit=explicit, allow_prompt=allow_prompt)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Aktivasi Uji Coba Tunggal 12 Bulan (%s) tanpa penumpukan" % TARGET_SKU
    )
    ap.add_argument("--serial", default=None, help="Nomor seri perangkat adb, contoh: 127.0.0.1:16384")
    ap.add_argument("--scan", action="store_true", help="Hanya memindai, tidak membuka halaman checkout")
    ap.add_argument("--list-devices", action="store_true", help="Tampilkan daftar perangkat unik yang online")
    args = ap.parse_args(argv)

    if args.list_devices:
        devs, mumu_instances, adb_bin = list_devices_auto()
        print("ADB: %s" % adb_bin)
        if devs:
            names = {m["serial"]: m["name"] for m in mumu_instances}
            print("Perangkat online:")
            for d in devs:
                suffix = " (%s)" % names[d] if d in names else ""
                print("  %s%s" % (d, suffix))
        else:
            print("Tidak ada perangkat yang online")
        return 0

    serial, devices = resolve_serial_auto(args.serial)
    if not serial:
        if not devices:
            print("[X] Tidak ada perangkat yang online. Silakan jalankan MuMu Player dan aktifkan debugging ADB.")
        else:
            print("[X] Terdeteksi beberapa perangkat, wajib tentukan satu menggunakan --serial agar tidak salah akun:")
            for d in devices:
                print("      " + d)
            print("    Contoh: python 12M.py --serial %s" % devices[0])
        return 1

    print("ADB: %s" % _device_module().ADB)
    print("Perangkat: %s" % serial)
    print("Target SKU tunggal: %s\n" % TARGET_SKU)

    M = load_bridge(serial)
    try:
        with M.FridaBridge() as bridge:
            trials = scan_trials(bridge, [TARGET_SKU])
            if trials is None:
                return 1
            trials = [t for t in trials if t.get("product") == TARGET_SKU]
            print_trials(trials)
            if args.scan:
                print("\n(Mode --scan, tidak membuka halaman checkout)")
                return 0
            if not trials:
                print("\n[X] Uji coba gratis untuk %s tidak tersedia di akun ini." % TARGET_SKU)
                return 1
            ok = launch_stack(bridge, trials)
            if ok:
                print("""
---------------------------------------------------------------
Periksa halaman checkout di emulator:

  * Produk tunggal: Google AI Pro (2 TB / Student 12 Bulan)
  * SKU: g1.play.2tb.ai.student (TIDAK ditumpuk dengan SKU lain)
  * Tagihan hari ini HARUS US$0.00

Jika sudah sesuai:
  1. Ketuk [Langganan]
  2. Muncul halaman konfirmasi akhir (durasi 12 bulan + "Batalkan sebelum XX")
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
