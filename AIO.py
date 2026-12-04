# -*- coding: utf-8 -*-
"""
AIO - Google AI Pro Free Trial Suite (Interactive & Portable Edition)
---------------------------------------------------------------------
Pembaruan penuh dari collector dengan:
  - Koneksi otomatis adb.exe, MuMu Player (deduplikasi serial), dan frida-server root
  - Scan 5 SKU utama (default) atau seluruh 19 SKU kandidat (tekan S di menu)
  - Pemisahan tegas antara SKU TERSEDIA (bernomor) dan TIDAK TERSEDIA (tanpa nomor)
  - Opsi tumpuk hanya SKU yang tersedia, pilih 1 SKU, atau pilih beberapa SKU
  - Pratinjau ringkas + konfirmasi sebelum membuka halaman checkout
  - 100% aman di Windows CMD (tanpa ikon emoji kotak [?]) dan siap copy ke PC lain
"""

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB_DIR = os.path.join(HERE, "_plan_a_lib")
for _p in (HERE, LIB_DIR):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from pro_trials import (
    CANDIDATE_SKUS,
    load_bridge,
    months_label,
    period_to_months,
)

PRIMARY_SKUS = [
    "g1.play.2tb.ai.student",
    "g1.2tb.ai.6months_eft",
    "g1.2tb.ai.4months_eft",
    "g1.play.2tb.ai",
    "g1.2tb.ai.2months_eft",
]
ALL_SKUS = list(CANDIDATE_SKUS)

SKU_DURATION_HINTS = {
    "g1.2tb.ai.18months_eft": "18 bulan",
    "g1.2tb.ai.15months_eft": "15 bulan",
    "g1.2tb.ai.12months_eft": "12 bulan",
    "g1.2tb.ai.9months_eft": "9 bulan",
    "g1.2tb.ai.6months_eft": "6 bulan",
    "g1.2tb.ai.4months_eft": "4 bulan",
    "g1.2tb.ai.3months_eft": "3 bulan",
    "g1.2tb.ai.2months_eft": "2 bulan",
    "g1.2tb.ai.1month_eft": "1 bulan",
    "g1.2tb.ai.subs_variant": "12 bulan",
    "g1.5tb.ai.12months_eft": "12 bulan (5 TB)",
    "g1.5tb.ai.6months_eft": "6 bulan (5 TB)",
    "g1.30tb.ai.12months_eft": "12 bulan (30 TB)",
    "g1.play.2tb.ai": "3 bulan",
    "g1.play.2tb.ai.student": "12 bulan (Student)",
    "g1.play.ai": "Play AI",
    "g1.ai.2tb.12months_eft": "12 bulan",
    "g1.ai.5tb.12months_eft": "12 bulan (5 TB)",
    "g1.gemini.2tb.12months_eft": "12 bulan",
}

BOX_WIDTH = 88


def _enable_windows_vt_and_utf8():
    """Aktifkan UTF-8 dan warna ANSI VT100 pada Windows CMD bila tersedia."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    if os.name != "nt" or not sys.stdout.isatty():
        return sys.stdout.isatty()

    try:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            if kernel32.SetConsoleMode(handle, mode.value | 0x0004):
                return True
    except Exception:
        pass
    return False


class Theme:
    def __init__(self, enabled):
        self.enabled = enabled

    def _wrap(self, code, text):
        if not self.enabled:
            return text
        return "\033[%sm%s\033[0m" % (code, text)

    def bold(self, text):
        return self._wrap("1", text)

    def dim(self, text):
        return self._wrap("2;37", text)

    def cyan(self, text):
        return self._wrap("1;36", text)

    def green(self, text):
        return self._wrap("1;32", text)

    def yellow(self, text):
        return self._wrap("1;33", text)

    def red(self, text):
        return self._wrap("1;31", text)

    def white(self, text):
        return self._wrap("1;37", text)


THEME = Theme(_enable_windows_vt_and_utf8())


def _device_module():
    import plan_a_device as device
    return device


def list_devices_auto():
    return _device_module().list_devices_auto()


def resolve_serial_auto(explicit=None, allow_prompt=True):
    return _device_module().resolve_serial(explicit=explicit, allow_prompt=allow_prompt)


def _line(char="="):
    return "+" + (char * (BOX_WIDTH - 2)) + "+"


def _row(text=""):
    return "| %-*s |" % (BOX_WIDTH - 4, text[: BOX_WIDTH - 4])


def print_banner(adb_bin, serial, device_name, full_mode):
    mode_text = "19 SKU Lengkap" if full_mode else "5 SKU Utama (12m, 6m, 4m, 3m, 2m)"
    dev_label = "%s (%s)" % (serial, device_name) if device_name else serial
    print("")
    print(THEME.cyan(_line("=")))
    print(THEME.cyan(_row("GOOGLE AI PRO :: AIO CLAIM SUITE (PORTABLE EDITION)")))
    print(THEME.cyan(_line("-")))
    print(THEME.white(_row("ADB       : " + str(adb_bin))))
    print(THEME.white(_row("Perangkat : " + str(dev_label))))
    print(THEME.white(_row("Mode Scan : " + mode_text)))
    print(THEME.cyan(_line("=")))


def scan_skus(bridge, sku_list):
    """Pindai daftar SKU dan pisahkan mana yang TERSEDIA ($0.00) dan TIDAK TERSEDIA."""
    print(THEME.cyan("\n[1/3] Memindai %d SKU target di Google Play ..." % len(sku_list)))
    try:
        offers = bridge.query(sku_list)
    except Exception as exc:
        print(THEME.red("      [X] Gagal memindai: %s" % exc))
        print(THEME.yellow("      [!] Penyebab umum: koneksi terputus, Play Store belum siap, atau frida terputus."))
        return None, None
    print(THEME.dim("      Menerima %d offer dari Play Billing." % len(offers)))

    found_free = {}
    saw_sku = set()
    target_set = set(sku_list)
    for row in offers:
        prod = row.get("product")
        if not prod or prod not in target_set:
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

    available = []
    unavailable = []
    for sku in sku_list:
        if sku in found_free:
            available.append(found_free[sku])
        else:
            reason = "Hanya berbayar / sudah dipakai" if sku in saw_sku else "Tidak tersedia di akun"
            unavailable.append({
                "product": sku,
                "hint": SKU_DURATION_HINTS.get(sku, "-"),
                "reason": reason,
            })

    # Urutkan pilihan yang tersedia dari durasi terlama ke terpendek untuk tampilan tabel,
    # sementara saat checkout selalu disortir terpendek -> terpanjang.
    available.sort(key=lambda x: (-x["months"], x["product"]))
    return available, unavailable


def print_scan_dashboard(available, unavailable):
    """Tampilkan tabel terpisah untuk SKU TERSEDIA (bernomor) dan TIDAK TERSEDIA (tanpa nomor)."""
    inner_w = BOX_WIDTH - 2
    print(THEME.cyan("\n[2/3] Hasil Pemindaian Akun"))
    avail_hdr = "--- SKU TERSEDIA (GRATIS US$0.00) "
    print(THEME.green("+" + avail_hdr + "-" * (inner_w - len(avail_hdr)) + "+"))
    if available:
        print(THEME.white("| %-4s %-30s %-20s %-27s |" % ("No", "SKU", "Durasi", "Offer ID")))
        print("+" + "-" * inner_w + "+")
        for idx, item in enumerate(available, 1):
            dur = months_label(item["months"])
            line = "| %-4s %-30s %-20s %-27s |" % (
                "[%d]" % idx, item["product"][:30], dur[:20], item["offerId"][:27],
            )
            print(THEME.green(line))
    else:
        print(THEME.yellow("| %-*s |" % (inner_w - 2, "[!] Tidak ada uji coba gratis (US$0.00) yang tersedia pada mode ini.")))
    print(THEME.green("+" + "-" * inner_w + "+"))

    if unavailable:
        unavail_hdr = "--- SKU TIDAK TERSEDIA (TIDAK IKUT DITUMPUK) "
        print(THEME.dim("\n+" + unavail_hdr + "-" * (inner_w - len(unavail_hdr)) + "+"))
        for row in unavailable:
            print(THEME.dim("| [X] %-26s | %-18s | %-30s |" % (
                row["product"][:26], row["hint"][:18], row["reason"][:30],
            )))
        print(THEME.dim("+" + "-" * inner_w + "+"))

    total = len(available) + len(unavailable)
    print("\nRingkasan: %s tersedia | %s tidak tersedia (total %d SKU dipindai)." % (
        THEME.green(str(len(available))),
        THEME.yellow(str(len(unavailable))),
        total,
    ))


def parse_selection(choice, available):
    """Parse pilihan ('A', '1', '1,3', nama SKU) menjadi daftar SKU TERSEDIA terurut pendek -> panjang."""
    raw = (choice or "").strip()
    if not raw:
        raise ValueError("Pilihan kosong. Ketik A, nomor (mis. 1 atau 1,3), S, R, D, atau 0.")
    lowered = raw.lower()
    if lowered in ("a", "all", "semua"):
        return sorted(available, key=lambda x: x["months"])

    by_sku = {item["product"]: item for item in available}
    picked = []
    seen = set()
    for part in raw.split(","):
        token = part.strip()
        if not token:
            continue
        if token.isdigit():
            idx = int(token) - 1
            if idx < 0 or idx >= len(available):
                raise ValueError("Nomor pilihan '%s' tidak valid (pilih 1 sampai %d)." % (token, len(available)))
            item = available[idx]
        elif token in by_sku:
            item = by_sku[token]
        else:
            raise ValueError("Pilihan '%s' tidak dikenali atau SKU tidak tersedia." % token)
        if item["product"] not in seen:
            seen.add(item["product"])
            picked.append(item)

    if not picked:
        raise ValueError("Tidak ada SKU valid yang dipilih.")
    picked.sort(key=lambda x: x["months"])
    return picked


def print_action_menu(available, full_mode):
    switch_label = "Scan 5 SKU Utama saja" if full_mode else "Scan Lengkap semua 19 SKU"
    print("")
    print(THEME.cyan(_line("-")))
    print(THEME.bold(_row("MENU AKSI INTERAKTIF")))
    print(THEME.cyan(_line("-")))
    if available:
        span = months_label(max(x["months"] for x in available))
        print(THEME.white(_row("[A]     Tumpuk SEMUA yang TERSEDIA (%d SKU, maks %s)" % (len(available), span))))
        print(THEME.white(_row("[1..%d]  Klaim 1 SKU pilihan saja (contoh: 1)" % len(available))))
        if len(available) > 1:
            print(THEME.white(_row("[1,2]   Tumpuk beberapa SKU pilihan (pisahkan koma)")))
    print(THEME.white(_row("[S]     Ubah mode -> " + switch_label)))
    print(THEME.white(_row("[R]     Scan ulang akun saat ini")))
    print(THEME.white(_row("[D]     Refresh / Ganti perangkat MuMu")))
    print(THEME.white(_row("[0 / Q] Keluar")))
    print(THEME.cyan(_line("-")))


def confirm_checkout_preview(selected):
    """Tampilkan ringkasan jelas sebelum meluncurkan halaman checkout agar tidak membingungkan."""
    span = months_label(selected[-1]["months"])
    print("")
    print(THEME.yellow(_line("=")))
    print(THEME.yellow(_row("RINGKASAN SEBELUM BUKA CHECKOUT (%d SKU TERSEDIA)" % len(selected))))
    print(THEME.yellow(_line("-")))
    for idx, item in enumerate(selected, 1):
        print(THEME.white(_row("%d. %-30s (%s)" % (idx, item["product"][:30], months_label(item["months"])))))
    print(THEME.yellow(_line("-")))
    print(THEME.green(_row("Tagihan Hari Ini : US$0.00")))
    print(THEME.white(_row("Estimasi Aktif   : %s (urutan pendek -> panjang)" % span)))
    print(THEME.yellow(_line("=")))

    while True:
        try:
            ans = input("Lanjutkan buka checkout di emulator? [Y/n]: ").strip().lower()
        except EOFError:
            return False
        if ans in ("", "y", "ya", "yes"):
            return True
        if ans in ("n", "no", "tidak", "0", "batal"):
            return False
        print(THEME.yellow("  [!] Ketik Y (atau Enter) untuk lanjut, atau N untuk kembali ke menu."))


def launch_selected(bridge, selected):
    """Kirim hanya SKU terpilih ke Google Play BillingFlow."""
    items = [{"product": t["product"], "offerToken": t["token"], "keep": False} for t in selected]
    msg = {
        "action": "launch",
        "stage": "stack-trials",
        "oldToken": "",
        "items": items,
        "expectedProducts": [t["product"] for t in selected],
    }
    print(THEME.cyan("\n[3/3] Membuka halaman checkout Play untuk %d SKU ..." % len(items)))
    try:
        launched = bridge.launch(msg)
    except Exception as exc:
        print(THEME.red("      [X] Gagal membuka checkout: %s" % exc))
        print(THEME.yellow("      [!] Penyebab umum: koneksi terputus, pesanan sebelumnya masih diproses, atau cache Play bermasalah."))
        return False
    if isinstance(launched, dict) and launched.get("code", 0) != 0:
        print(THEME.red("      [X] Checkout gagal (kode %s): %s" % (
            launched.get("code"), launched.get("message") or "Play Billing error",
        )))
        return False

    span = months_label(selected[-1]["months"])
    print(THEME.green("      [OK] Halaman checkout berhasil dibuka!"))
    print("")
    print(THEME.cyan(_line("-")))
    print(THEME.bold(_row("PANDUAN KONFIRMASI DI EMULATOR")))
    print(THEME.cyan(_line("-")))
    print(_row("Item terpilih    : %d SKU (durasi terpanjang: %s)" % (len(selected), span)))
    print(_row("Tagihan hari ini : HARUS US$0.00"))
    if len(selected) > 1:
        print(_row("Catatan          : 'serta N lainnya' hanya lipatan tampilan"))
    print(_row("Langkah 1        : Ketuk [Langganan] di emulator"))
    print(_row("Langkah 2        : Muncul halaman konfirmasi akhir"))
    print(_row("Langkah 3        : Ketuk [Langganan] sekali lagi"))
    print(_row("Langkah 4        : Tunggu 'Sedang memproses' selesai (15 detik)"))
    print(THEME.yellow(_row("[!] JANGAN putus koneksi internet selama 15 detik proses transaksi!")))
    print(THEME.cyan(_line("-")))
    return True


def _connect_and_run_session(serial, device_name, args):
    M = load_bridge(serial)
    full_mode = bool(args.full)
    with M.FridaBridge() as bridge:
        while True:
            sku_list = ALL_SKUS if full_mode else PRIMARY_SKUS
            print_banner(_device_module().ADB, serial, device_name, full_mode)
            available, unavailable = scan_skus(bridge, sku_list)
            if available is None:
                return "error"
            print_scan_dashboard(available, unavailable)

            if args.scan:
                print(THEME.dim("\n(Mode --scan, tidak membuka halaman checkout)"))
                return "done"

            if args.claim_all or args.pick:
                if not available:
                    print(THEME.red("\n[X] Tidak ada SKU yang tersedia (US$0.00) untuk diklaim."))
                    return "error"
                try:
                    raw_pick = "A" if args.claim_all else args.pick
                    selected = parse_selection(raw_pick, available)
                except ValueError as exc:
                    print(THEME.red("\n[X] %s" % exc))
                    return "error"
                ok = launch_selected(bridge, selected)
                return "done" if ok else "error"

            print_action_menu(available, full_mode)
            while True:
                try:
                    cmd = input("Pilih aksi [A / 1..N / S / R / D / 0]: ").strip()
                except EOFError:
                    return "done"
                low = cmd.lower()
                if low in ("0", "q", "quit", "exit"):
                    print(THEME.dim("\nKeluar dari AIO. Sampai jumpa."))
                    return "done"
                if low == "s":
                    full_mode = not full_mode
                    break
                if low == "r":
                    break
                if low == "d":
                    return "switch_device"
                if not available:
                    print(THEME.yellow("  [!] Belum ada SKU tersedia. Ketik S (scan 19 SKU), R (ulang), D (ganti device), atau 0 (keluar)."))
                    continue
                try:
                    selected = parse_selection(cmd, available)
                except ValueError as exc:
                    print(THEME.yellow("  [!] %s" % exc))
                    continue

                if not confirm_checkout_preview(selected):
                    print(THEME.dim("  Kembali ke menu aksi..."))
                    print_action_menu(available, full_mode)
                    continue

                ok = launch_selected(bridge, selected)
                return "done" if ok else "error"


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="AIO Google AI Pro: scan ketersediaan lalu tumpuk SKU tersedia atau klaim satuan"
    )
    ap.add_argument("--serial", default=None, help="Nomor seri perangkat adb, contoh: 127.0.0.1:16384")
    ap.add_argument("--scan", action="store_true", help="Hanya memindai ketersediaan tanpa membuka checkout")
    ap.add_argument("--full", action="store_true", help="Pindai seluruh 19 SKU kandidat sejak awal")
    ap.add_argument("--all", dest="claim_all", action="store_true", help="Langsung tumpuk semua SKU yang tersedia")
    ap.add_argument("--pick", default=None, help="Pilih langsung nomor atau nama SKU (mis. '1', '1,3')")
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
        print(THEME.red("[X] Opsi --all dan --pick tidak dapat digunakan bersamaan."))
        return 1

    explicit_serial = args.serial
    while True:
        serial, devices = resolve_serial_auto(explicit_serial)
        explicit_serial = None
        if not serial:
            if not devices:
                print(THEME.red("[X] Tidak ada perangkat yang online. Jalankan MuMu Player dan aktifkan debugging ADB."))
            else:
                print(THEME.red("[X] Terdeteksi beberapa perangkat, wajib pilih dengan --serial:"))
                for d in devices:
                    print("      " + d)
                print("    Contoh: python AIO.py --serial %s" % devices[0])
            return 1

        _, mumu_instances, _ = list_devices_auto()
        names = {m["serial"]: m["name"] for m in mumu_instances}
        device_name = names.get(serial, "")

        try:
            outcome = _connect_and_run_session(serial, device_name, args)
        except Exception as exc:
            print(THEME.red("\n[X] Terjadi kesalahan saat berjalan: %s" % exc))
            print(THEME.yellow("    [!] Jika masalah koneksi frida, buka ulang Google One di emulator lalu coba lagi."))
            return 1

        if outcome == "switch_device":
            continue
        return 0 if outcome == "done" else 1


if __name__ == "__main__":
    sys.exit(main())
