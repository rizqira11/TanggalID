import re

NUM_WORDS = {
    "satu": 1, "dua": 2, "tiga": 3, "empat": 4, "lima": 5,
    "enam": 6, "tujuh": 7, "delapan": 8, "sembilan": 9, "sepuluh": 10,
    "sebelas": 11, "dua belas": 12, "tiga belas": 13, "empat belas": 14,
    "lima belas": 15, "dua puluh": 20, "tiga puluh": 30, "empat puluh lima": 45,
}

HOUR_WORDS = {
    "satu": 1, "dua": 2, "tiga": 3, "empat": 4, "lima": 5, "enam": 6,
    "tujuh": 7, "delapan": 8, "sembilan": 9, "sepuluh": 10, "sebelas": 11,
    "dua belas": 12,
}

MONTH_MAP = {
    "djanuari": "Januari", "jan": "Januari",
    "pebruari": "Februari", "peb": "Februari", "feb": "Februari",
    "mar": "Maret",
    "apr": "April",
    "djuni": "Juni", "jun": "Juni",
    "djuli": "Juli", "jul": "Juli",
    "ags": "Agustus", "agu": "Agustus", "agt": "Agustus", "agust": "Agustus",
    "sept": "September", "sep": "September",
    "okt": "Oktober",
    "nopember": "November", "nop": "November", "nov": "November",
    "des": "Desember",
}

MONTH_FULL = (
    "Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember"
)


def _to_24h(hour: int, period: str | None) -> int:
    if not period:
        return hour % 24
    p = period.lower().strip()
    if p in ("pagi", "dini hari"):
        return 0 if hour == 12 else hour
    if p == "siang":
        if 1 <= hour <= 5:
            return hour + 12
        return hour
    if p == "sore":
        if 1 <= hour <= 7:
            return hour + 12
        return hour
    if p == "malam":
        if hour == 12:
            return 0
        if 1 <= hour <= 11:
            return hour + 12
        return hour
    return hour


def _parse_hour_token(tok: str) -> int | None:
    t = tok.lower().strip()
    if t.isdigit():
        v = int(t)
        return v if 0 <= v <= 23 else None
    return HOUR_WORDS.get(t)


def normalize_id_temporal(text: str) -> str:
    """Normalizer ringan berbasis aturan untuk ungkapan waktu bahasa Indonesia.
    Murni text-to-text (tanpa operasi kalender/anchor), agar komposabel untuk
    berbagai parser (dateparser, chrono-node, dll.).
    """
    s = text

    # --- R1: Ejaan hari, bulan, dan variasi baku ---
    s = re.sub(r"\bJum['’]at\b", "Jumat", s, flags=re.IGNORECASE)
    s = re.sub(r"\bAhad\b", "Minggu", s, flags=re.IGNORECASE)

    # Normalisasi nama & singkatan bulan (hanya bila berdekatan dengan angka tanggal/tahun)
    def _rep_month(m):
        pre, mon, post = m.group(1), m.group(2), m.group(3)
        key = mon.rstrip(".").lower()
        return f"{pre}{MONTH_MAP.get(key, mon)}{post}"

    mon_alts = "|".join(sorted(MONTH_MAP.keys(), key=len, reverse=True))
    s = re.sub(
        rf"(\b\d{{1,2}}[\s\-]+)({mon_alts})\.?([\s\-]+\d{{2,4}}\b|\b)",
        _rep_month,
        s,
        flags=re.IGNORECASE,
    )

    # Hapus awalan tgl / tanggal sebelum angka tanggal
    s = re.sub(r"\b(?:tanggal|tgl\.?)\s+(?=\d{1,2}\b)", "", s, flags=re.IGNORECASE)

    # Ekspansi tahun 2 digit setelah <hari> <BulanIndonesia> <YY>
    def _rep_yy(m):
        day, mon, yy = m.group(1), m.group(2), int(m.group(3))
        year = 2000 + yy if yy < 50 else 1900 + yy
        return f"{day} {mon} {year}"

    s = re.sub(
        rf"\b(\d{{1,2}})\s+({MONTH_FULL})\s+(\d{{2}})\b(?!\s*:|\.\d{{2}})",
        _rep_yy,
        s,
        flags=re.IGNORECASE,
    )

    # --- R2: Singkatan ragam percakapan (chat) ---
    # Harus sebelum penggantian 'kmrn' tunggal
    s = re.sub(r"\bkmrn\s+lusa\b", "kemarin lusa", s, flags=re.IGNORECASE)
    s = re.sub(r"\bbsk\b", "besok", s, flags=re.IGNORECASE)
    s = re.sub(r"\bkmrn\b", "kemarin", s, flags=re.IGNORECASE)
    s = re.sub(r"\bhr\s+ini\b", "hari ini", s, flags=re.IGNORECASE)
    s = re.sub(r"\besok(?:\s+hari)?\b", "besok", s, flags=re.IGNORECASE)
    s = re.sub(r"\bstgh\b", "setengah", s, flags=re.IGNORECASE)

    # Singkatan unit waktu hanya dalam konteks kuantitas atau depan/lalu
    s = re.sub(r"\b(\d+)\s+hr\b", r"\1 hari", s, flags=re.IGNORECASE)
    s = re.sub(r"\b(\d+)\s+mgg\b", r"\1 minggu", s, flags=re.IGNORECASE)
    s = re.sub(r"\b(\d+)\s+bln\b", r"\1 bulan", s, flags=re.IGNORECASE)
    s = re.sub(r"\b(\d+)\s+thn\b", r"\1 tahun", s, flags=re.IGNORECASE)
    s = re.sub(r"\bmgg\s+(depan|lalu)\b", r"minggu \1", s, flags=re.IGNORECASE)
    s = re.sub(r"\bbln\s+(depan|lalu)\b", r"bulan \1", s, flags=re.IGNORECASE)
    s = re.sub(r"\bthn\s+(depan|lalu)\b", r"tahun \1", s, flags=re.IGNORECASE)

    # Singkatan bagian hari setelah angka/jam
    s = re.sub(r"(\b(?:jam|pukul)\s+[\w\s]{1,18}?)\bmlm\b", r"\1malam", s, flags=re.IGNORECASE)
    s = re.sub(r"(\b(?:jam|pukul)\s+[\w\s]{1,18}?)\bpg\b", r"\1pagi", s, flags=re.IGNORECASE)
    s = re.sub(r"(\b(?:jam|pukul)\s+[\w\s]{1,18}?)\bsr\b", r"\1sore", s, flags=re.IGNORECASE)
    s = re.sub(r"(\b(?:jam|pukul)\s+[\w\s]{1,18}?)\bsg\b", r"\1siang", s, flags=re.IGNORECASE)
    s = re.sub(r"(\bsetengah\s+(?:\d{1,2}|[a-z]+)\s+)\bmlm\b", r"\1malam", s, flags=re.IGNORECASE)
    s = re.sub(r"(\bsetengah\s+(?:\d{1,2}|[a-z]+)\s+)\bpg\b", r"\1pagi", s, flags=re.IGNORECASE)
    s = re.sub(r"(\bsetengah\s+(?:\d{1,2}|[a-z]+)\s+)\bsr\b", r"\1sore", s, flags=re.IGNORECASE)

    # --- R3: Konvensi jam khas Indonesia ---
    # 3a. "setengah X [pagi/siang/sore/malam]" -> pukul (X-1):30 dalam 24-jam
    hour_word_pat = "|".join(sorted(HOUR_WORDS.keys(), key=len, reverse=True))
    def _rep_setengah(m):
        h_raw = _parse_hour_token(m.group(1))
        period = m.group(2)
        if h_raw is None or not (1 <= h_raw <= 12):
            return m.group(0)
        prev_h = 12 if h_raw == 1 else h_raw - 1
        # Kasus khusus: "setengah satu siang" -> 12:30 (prev_h=12, siang -> 12)
        # "setengah dua siang" -> 13:30 (prev_h=1, siang -> 13)
        # "setengah satu malam" -> 00:30 (prev_h=12, malam -> 0)
        h24 = _to_24h(prev_h, period)
        return f"pukul {h24:02d}:30"

    s = re.sub(
        rf"\b(?:(?:pukul|jam)\s+)?setengah\s+({hour_word_pat}|\d{{1,2}})(?!\s*(?:jam|hari|minggu|bulan|tahun))(?:\s+(pagi|siang|sore|malam|dini\s+hari))?\b",
        _rep_setengah,
        s,
        flags=re.IGNORECASE,
    )

    # 3b. "jam/pukul H lewat/kurang M [bagian hari]"
    def _rep_lewat_kurang(m):
        h_raw = int(m.group(1))
        op = m.group(2).lower()
        mins = int(m.group(3))
        period = m.group(4)
        h24 = _to_24h(h_raw, period)
        total = h24 * 60 + (mins if op in ("lewat", "lebih") else -mins)
        total %= 24 * 60
        return f"pukul {total // 60:02d}:{total % 60:02d}"

    s = re.sub(
        r"\b(?:pukul|jam)\s+(\d{1,2})\s+(lewat|lebih|kurang)\s+(\d{1,2})(?:\s+menit)?(?:\s+(pagi|siang|sore|malam|dini\s+hari))?\b",
        _rep_lewat_kurang,
        s,
        flags=re.IGNORECASE,
    )

    # 3c. "jam/pukul HH(.| :)MM [bagian hari]"
    def _rep_hm_period(m):
        h_raw = int(m.group(1))
        mins = int(m.group(2))
        period = m.group(3)
        h24 = _to_24h(h_raw, period)
        return f"pukul {h24:02d}:{mins:02d}"

    s = re.sub(
        r"\b(?:pukul|jam)\s+(\d{1,2})[:.](\d{2})\s+(pagi|siang|sore|malam|dini\s+hari)\b",
        _rep_hm_period,
        s,
        flags=re.IGNORECASE,
    )

    # 3d. "jam/pukul H [pagi|siang|sore|malam|dini hari]"
    def _rep_h_period(m):
        h_raw = int(m.group(1))
        period = m.group(2)
        h24 = _to_24h(h_raw, period)
        return f"pukul {h24:02d}:00"

    s = re.sub(
        r"\b(?:pukul|jam)\s+(\d{1,2})\s+(pagi|siang|sore|malam|dini\s+hari)\b",
        _rep_h_period,
        s,
        flags=re.IGNORECASE,
    )

    # 3e. "pukul/jam HH.MM" -> "pukul HH:MM" dan "HH.MM WIB/WITA/WIT" -> "HH:MM WIB/WITA/WIT"
    s = re.sub(r"\b(?:pukul|jam)\s+(\d{1,2})\.(\d{2})\b", r"pukul \1:\2", s, flags=re.IGNORECASE)
    s = re.sub(r"\b(\d{1,2})\.(\d{2})\s+(WIB|WITA|WIT)\b", r"\1:\2 \3", s)

    # 3f. "jam H" berdiri sendiri (bukan durasi "2 jam lagi/lalu") -> "pukul HH:00"
    s = re.sub(
        r"\b(?:pukul|jam)\s+(\d{1,2})\b(?!\s*(?:[:.\d]|yang\s+lalu|lalu|lagi|ke\s+depan|mendatang|menit|detik))",
        lambda m: f"pukul {int(m.group(1)):02d}:00",
        s,
        flags=re.IGNORECASE,
    )

    # --- R4: Angka terbilang & waktu relatif lokal ---
    s = re.sub(r"\bsetengah\s+jam\s+(?:yang\s+)?lalu\b", "30 menit yang lalu", s, flags=re.IGNORECASE)
    s = re.sub(r"\bsetengah\s+jam\s+(?:lagi|ke\s+depan|mendatang)\b", "dalam 30 menit", s, flags=re.IGNORECASE)
    s = re.sub(r"\bseperempat\s+jam\s+(?:yang\s+)?lalu\b", "15 menit yang lalu", s, flags=re.IGNORECASE)
    s = re.sub(r"\bseperempat\s+jam\s+(?:lagi|ke\s+depan|mendatang)\b", "dalam 15 menit", s, flags=re.IGNORECASE)

    # Awalan se- sebelum unit waktu
    s = re.sub(r"\bsehari\b", "1 hari", s, flags=re.IGNORECASE)
    s = re.sub(r"\bseminggu\b", "1 minggu", s, flags=re.IGNORECASE)
    s = re.sub(r"\bsebulan\b", "1 bulan", s, flags=re.IGNORECASE)
    s = re.sub(r"\bsetahun\b", "1 tahun", s, flags=re.IGNORECASE)
    s = re.sub(r"\bsejam\b", "1 jam", s, flags=re.IGNORECASE)

    # Kata bilangan sebelum unit waktu
    num_pat = "|".join(sorted(NUM_WORDS.keys(), key=len, reverse=True))
    s = re.sub(
        rf"\b({num_pat})\s+(menit|jam|hari|minggu|bulan|tahun)\b",
        lambda m: f"{NUM_WORDS[m.group(1).lower()]} {m.group(2).lower()}",
        s,
        flags=re.IGNORECASE,
    )

    # Relatif lokal -> bentuk kanonik yang dipahami dateparser & chrono-node
    s = re.sub(r"(?<!kemarin\s)\blusa\b", "dalam 2 hari", s, flags=re.IGNORECASE)
    s = re.sub(r"\bminggu\s+depan\b", "dalam 1 minggu", s, flags=re.IGNORECASE)
    s = re.sub(r"\bbulan\s+depan\b", "dalam 1 bulan", s, flags=re.IGNORECASE)
    s = re.sub(r"\btahun\s+depan\b", "dalam 1 tahun", s, flags=re.IGNORECASE)
    s = re.sub(
        r"\b(\d+)\s+(menit|jam|hari|minggu|bulan|tahun)\s+(?:lagi|ke\s+depan|mendatang)\b",
        r"dalam \1 \2",
        s,
        flags=re.IGNORECASE,
    )

    # Rapikan spasi ganda
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s


if __name__ == "__main__":
    samples = [
        "besok jam setengah delapan pagi",
        "besok pukul 14.30",
        "kmrn lusa",
        "bsk jam 7 mlm",
        "Jum'at, 5 Nopember 2025 pukul 14.30 WIB",
        "tiga minggu lagi",
        "besok jam 8 kurang 15 pagi",
        "lusa pukul 09.00",
    ]
    for x in samples:
        print(f"{x!r} -> {normalize_id_temporal(x)!r}")
