from pathlib import Path
import json
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
EXCEL_PATH = BASE_DIR / "2550veri.xlsx"
OUTPUT_PATH = BASE_DIR / "assets.json"

def _to_float(x):
    if x is None:
        return 0.0
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip().replace(",", ".")
    try:
        return float(s)
    except Exception:
        return 0.0

def _to_int(x):
    try:
        return int(float(str(x).strip().replace(",", ".")))
    except Exception:
        return 0

def main():
    if not EXCEL_PATH.exists():
        raise FileNotFoundError(f"Excel bulunamadı: {EXCEL_PATH.resolve()}")

    df = pd.read_excel(EXCEL_PATH)

    # Esnek kolon okuma:
    # - Bazı dosyalarda 'Karar' (Bakım/Yatırım) direkt var
    # - Bazılarında 'Yatırım' (0/1) var
    required_any = ["Şebeke Unsuru", "SAİDİ", "SAİFİ", "Maliyet", "Kritik Yerler", "Gruplar"]
    for c in required_any:
        if c not in df.columns:
            raise KeyError(f"Excel'de zorunlu kolon bulunamadı: {c}")

    has_karar = "Karar" in df.columns
    has_yatirim_flag = "Yatırım" in df.columns

    # Skor: Excel'de varsa kullan. Yoksa UI tarafı zaten AHP ile computeScores yapıyor.
    has_skor = "Skor" in df.columns

    records = []
    for idx, row in df.iterrows():
        karar = None
        if has_karar:
            karar = str(row.get("Karar", "")).strip()
        elif has_yatirim_flag:
            karar = "Yatırım" if _to_int(row.get("Yatırım", 0)) == 1 else "Bakım"
        else:
            # hiçbir şey yoksa boş bırakma: default Bakım
            karar = "Bakım"

        rec = {
            "id": idx + 1,
            "sebek_unsuru": str(row.get("Şebeke Unsuru", "")).strip(),
            "karar": karar,                         # UI'de karar kolonu
            "grup": str(row.get("Gruplar", "")).strip(),
            "saidi": _to_float(row.get("SAİDİ", 0)),
            "saifi": _to_float(row.get("SAİFİ", 0)),
            "maliyet": _to_float(row.get("Maliyet", 0)),
            "kritik": 1 if _to_int(row.get("Kritik Yerler", 0)) == 1 else 0,
        }
        if has_skor:
            rec["skor"] = _to_float(row.get("Skor", 0))
        records.append(rec)

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)

    print(f"assets.json üretildi → {len(records)} kayıt")

if __name__ == "__main__":
    main()
