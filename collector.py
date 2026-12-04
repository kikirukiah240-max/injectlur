# -*- coding: utf-8 -*-
"""
Collector Uji Coba Gratis Google AI Pro (5 SKU Target)
--------------------------------------------------
1. Terhubung otomatis ke adb.exe, MuMu Player, dan frida-server
2. Memindai 5 SKU target terlebih dahulu untuk mengecek ketersediaan ($0.00):
     - g1.play.2tb.ai.student   (12 bulan)
     - g1.2tb.ai.6months_eft    (6 bulan)
     - g1.2tb.ai.4months_eft    (4 bulan)
     - g1.play.2tb.ai           (3 bulan)
     - g1.2tb.ai.2months_eft    (2 bulan)
3. Sebelum klaim, pengguna dapat memilih:
     - Tumpuk semua yang tersedia sekaligus, ATAU
     - Pilih salah satu / beberapa SKU saja

Penggunaan:
    python collector.py                     # Scan dulu lalu pilih interaktif
    python collector.py --scan              # Hanya scan ketersediaan 5 SKU
    python collector.py --all               # Scan lalu langsung tumpuk semua yang tersedia
    python collector.py --pick 1            # Scan lalu pilih nomor/SKU tertentu (bisa koma: 1,3)
    python collector.py --list-devices      # Tampilkan daftar perangkat unik yang online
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
    months_label,
    period_to_months,
)

COLLECTOR_SKUS = [
    "g1.play.2tb.ai.student",
    "g1.2tb.ai.6months_eft",
    "g1.2tb.ai.4months_eft",
    "g1.play.2tb.ai",
    "g1.2tb.ai.2months_eft",
]

SKU_DURATION_HINTS = {
    "g1.play.2tb.ai.student": "12 bulan",
    "g1.2tb.ai.6months_eft": "6 bulan",
    "g1.2tb.ai.4months_eft": "4 bulan",
    "g1.play.2tb.ai": "3 bulan",
    "g1.2tb.ai.2months_eft": "2 bulan",
}


def _device_module():
    import plan_a_device as device
    return device


def list_devices_auto():
    return _device_module().list_devices_auto()


def resolve_serial_auto(explicit=None, allow_prompt=True):
    return _device_module().resolve_serial(explicit=explicit, allow_prompt=allow_prompt)


def scan_collector_skus(bridge):
    """Pindai 5 SKU collector terlebih dahulu dan kembalikan (statuses, available_trials)."""
    print("[1/3] Memindai %d SKU collector ..." % len(COLLECTOR_SKUS))
    try:
        offers = bridge.query(COLLECTOR_SKUS)
    except Exception as exc:
        print("      [X] Gagal memindai: %s" % exc)
        print("          Penyebab umum: koneksi internet terputus, Play belum siap, atau frida terputus")
        return None, None
    print("      Mengembalikan %d offer" % len(offers))

    found_free = {}
    saw_sku = set()
    for row in offers:
        prod = row.get("product")
        if not prod or prod not in COLLECTOR_SKUS:
            continue
        saw_sku.add(prod)
        token = row.get("token")
        phases = row.get("phases")
        if not token or not isinstance(phases, list) or not phases or prod in found_free:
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
        found_free[prod] = {
            "product": prod,
            "offerId": row.get("id") or "(base)",
            "token": token,
            "period": period,
            "months": months,
        }

    statuses = []
    available = []
    for sku in COLLECTOR_SKUS:
        if sku in found_free:
            item = found_free[sku]
            available.append(item)
            statuses.append({
                **item,
                "available": True,
                "reason": "Gratis US$0.00",
            })
        else:
            reason = "Hanya berbayar / sudah dipakai" if sku in saw_sku else "Tidak tersedia di akun"
            statuses.append({
                "product": sku,
                "offerId": "-",
                "token": "",
                "period": "",
                "months": 0.0,
                "available": False,
                "reason": reason,
            })
    return statuses, available


def print_scan_status(statuses):
    """Tampilkan status ketersediaan semua 5 SKU beserta nomor pilihan untuk yang tersedia."""
    print("\n[2/3] Hasil pemindaian 5 SKU collector:")
    print("      %-3s %-26s %-15s %-18s %s" % ("#", "SKU", "Status", "Durasi", "Keterangan"))
    print("      " + "-" * 82)
    choice_num = 0
    for row in statuses:
        if row["available"]:
            choice_num += 1
            idx_label = str(choice_num)
            status_label = "TERSEDIA"
            dur_label = months_label(row["months"])
            detail = "Offer: %s" % row["offerId"]
        else:
            idx_label = "-"
            status_label = "TIDAK TERSEDIA"
            dur_label = SKU_DURATION_HINTS.get(row["product"], "-")
            detail = row["reason"]
        print("      %-3s %-26s %-15s %-18s %s" % (idx_label, row["product"], status_label, dur_label, detail))
    print("      " + "-" * 82)
    avail_count = sum(1 for r in statuses if r["available"])
    print("      Ringkasan: %d tersedia, %d tidak tersedia." % (avail_count, len(statuses) - avail_count))


def parse_selection(choice, available):
    """Ubah pilihan ('A', '1', '1,3', nama SKU, atau '0'/'q') menjadi list trial terurut pendek -> panjang."""
    raw = (choice or "").strip()
    if not raw:
        raise ValueError("Pilihan tidak boleh kosong.")
    lowered = raw.lower()
    if lowered in ("0", "q", "quit", "exit", "batal"):
        return []
    if lowered in ("a", "all", "semua"):
        return sorted(available, key=lambda x: x["months"])

    by_sku = {item["product"]: item for item in available}
    picked = []
    seen_skus = set()
    for part in raw.split(","):
        token = part.strip()
        if not token:
            continue
        if token.isdigit():
            idx = int(token) - 1
            if idx < 0 or idx >= len(available):
                raise ValueError("Nomor pilihan di luar rentang: %s (maksimal %d)" % (token, len(available)))
            item = available[idx]
        elif token in by_sku:
            item = by_sku[token]
        else:
            raise ValueError("Pilihan tidak dikenali atau SKU tidak tersedia: %s" % token)
        if item["product"] not in seen_skus:
            seen_skus.add(item["product"])
            picked.append(item)

    if not picked:
        raise ValueError("Tidak ada item valid yang dipilih.")
    picked.sort(key=lambda x: x["months"])
    return picked


def choose_trials_to_claim(available):
    """Tampilkan menu interaktif untuk memilih tumpuk semua atau pilih SKU tertentu."""
    if not available:
        return []
    print("\nPilih metode klaim:")
    print("  [A]     Tumpuk & klaim SEMUA yang tersedia (%d item)" % len(available))
    print("  [1..%d]  Klaim 1 SKU saja sesuai nomor pada tabel di atas" % len(available))
    print("  [1,3]   Tumpuk beberapa SKU pilihan (pisahkan dengan koma)")
    print("  [0 / q] Batal keluar")

    while True:
        try:
            choice = input("Masukkan pilihan Anda [A / nomor / 0]: ")
        except EOFError:
            return []
        try:
            return parse_selection(choice, available)
        except ValueError as exc:
            print("  [!] %s" % exc)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Collector 5 SKU Google AI Pro: scan ketersediaan lalu pilih tumpuk semua atau salah satu"
    )
    ap.add_argument("--serial", default=None, help="Nomor seri perangkat adb, contoh: 127.0.0.1:16384")
    ap.add_argument("--scan", action="store_true", help="Hanya memindai ketersediaan 5 SKU tanpa membuka checkout")
    ap.add_argument("--all", dest="claim_all", action="store_true", help="Langsung tumpuk semua SKU yang tersedia setelah scan")
    ap.add_argument("--pick", default=None, help="Langsung pilih nomor atau SKU (mis. '1', '1,3', atau 'g1.play.2tb.ai')")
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

    if args.claim_all and args.pick:
        print("[X] Opsi --all dan --pick tidak dapat digunakan bersamaan.")
        return 1

    serial, devices = resolve_serial_auto(args.serial)
    if not serial:
        if not devices:
            print("[X] Tidak ada perangkat yang online. Silakan jalankan MuMu Player dan aktifkan debugging ADB.")
        else:
            print("[X] Terdeteksi beberapa perangkat, wajib tentukan satu menggunakan --serial agar tidak salah akun:")
            for d in devices:
                print("      " + d)
            print("    Contoh: python collector.py --serial %s" % devices[0])
        return 1

    print("ADB: %s" % _device_module().ADB)
    print("Perangkat: %s\n" % serial)

    M = load_bridge(serial)
    try:
        with M.FridaBridge() as bridge:
            statuses, available = scan_collector_skus(bridge)
            if statuses is None:
                return 1
            print_scan_status(statuses)

            if args.scan:
                print("\n(Mode --scan, tidak membuka halaman checkout)")
                return 0
            if not available:
                print("\n[X] Tidak ada satu pun dari 5 SKU collector yang tersedia ($0.00) di akun ini.")
                return 1

            if args.claim_all:
                selected = parse_selection("A", available)
            elif args.pick:
                try:
                    selected = parse_selection(args.pick, available)
                except ValueError as exc:
                    print("\n[X] %s" % exc)
                    return 1
            else:
                selected = choose_trials_to_claim(available)

            if not selected:
                print("\nDibatalkan oleh pengguna. Halaman checkout tidak dibuka.")
                return 0

            print("\nSKU terpilih untuk checkout (%d item):" % len(selected))
            for idx, item in enumerate(selected, 1):
                print("  %d. %s (%s)" % (idx, item["product"], months_label(item["months"])))

            ok = launch_stack(bridge, selected)
            if ok:
                span = months_label(selected[-1]["months"])
                print("""
---------------------------------------------------------------
Periksa halaman checkout di emulator:

  * Jumlah SKU terpilih: %d item (durasi terlama: %s)
  * Tagihan hari ini HARUS US$0.00
  * Jika memilih lebih dari 1 item, tampilan "serta N lainnya" hanya lipatan tampilan

Jika sudah sesuai:
  1. Ketuk [Langganan]
  2. Muncul halaman konfirmasi akhir
  3. Ketuk [Langganan] sekali lagi
  4. Tunggu hingga "Sedang memproses" selesai -- JANGAN putus koneksi selama 15 detik ini

[!] Koneksi terputus pada 15 detik proses transaksi akan membuat pesanan batal dan harus mengulang.
---------------------------------------------------------------""" % (len(selected), span))
            return 0 if ok else 1
    except Exception as exc:
        print("\n[X] Terjadi kesalahan saat berjalan: %s" % exc)
        print("    Jika ini masalah koneksi frida, buka ulang Google One di emulator lalu coba lagi.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
