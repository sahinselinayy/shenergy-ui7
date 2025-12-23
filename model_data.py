import json
from typing import Any, Dict, List, Tuple

def load_assets_from_json(path: str) -> List[Dict[str, Any]]:
    """assets.json dosyasını okur ve minimum alanları garanti eder."""
    with open(path, "r", encoding="utf-8") as f:
        assets = json.load(f)

    out: List[Dict[str, Any]] = []
    for a in assets:
        out.append({
            "id": int(a.get("id", 0) or 0),
            "sebek_unsuru": a.get("sebek_unsuru", ""),
            "karar": (a.get("karar") or a.get("operasyon") or ""),
            "grup": a.get("grup", ""),
            "saidi": float(a.get("saidi", 0) or 0),
            "saifi": float(a.get("saifi", 0) or 0),
            "maliyet": float(a.get("maliyet", 0) or 0),
            "kritik": int(a.get("kritik", 0) or 0),
            # skor excelden gelirse bunu kullanabiliriz; gelmezse front-end computeScores üretir.
            "skor": float(a.get("skor", a.get("score", 0)) or 0),
            "hi": float(a.get("hi", 0) or 0),
        })
    return out



def _to_num(x: Any) -> float:
    try:
        if x is None:
            return 0.0
        return float(x)
    except Exception:
        return 0.0

def _minmax(values: List[float], invert: bool) -> List[float]:
    if not values:
        return []
    vmin = min(values)
    vmax = max(values)
    if vmax == vmin:
        return [0.5 for _ in values]
    out: List[float] = []
    for v in values:
        n = (v - vmin) / (vmax - vmin)
        out.append(1.0 - n if invert else n)
    return out

def compute_scores(items: List[Dict[str, Any]]) -> List[float]:
    """index.html ile aynı AHP ağırlıklarıyla skor üretir."""
    W_SAIDI, W_SAIFI, W_COST, W_HEALTH = 0.25, 0.25, 0.10, 0.40
    saidi = [_to_num(a.get("saidi")) for a in items]
    saifi = [_to_num(a.get("saifi")) for a in items]
    cost  = [_to_num(a.get("maliyet")) for a in items]
    hi    = [_to_num(a.get("hi")) for a in items]
    n1 = _minmax(saidi, True)
    n2 = _minmax(saifi, True)
    n3 = _minmax(cost, True)
    n4 = _minmax(hi, False)
    return [W_SAIDI*n1[i] + W_SAIFI*n2[i] + W_COST*n3[i] + W_HEALTH*n4[i] for i in range(len(items))]

def optimize_assets(
    assets: List[Dict[str, Any]],
    budget: int,
    max_count: int
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Gerçek 0/1 Knapsack optimizasyonu.

    - cost = maliyet (int'e yuvarlanır)
    - value = skor (skor yoksa UI computeScores kullanır; burada 0 kalır)
    - bütçe aşılmaz
    - seçilenler skor yüksekten düşüğe sıralanıp max_count kadar döndürülür
    """
    B = max(0, int(budget))
    n = len(assets)

    # Skorlar Excel’den gelmiyorsa (0 ise) server-side üret.
    if n and all(float(a.get("skor", 0) or 0) == 0 for a in assets):
        scores = compute_scores(assets)
        for a, s in zip(assets, scores):
            a["skor"] = float(s)

    # DP: dp[i][b] = i elemandan b bütçe ile max değer
    dp = [[0.0] * (B + 1) for _ in range(n + 1)]
    keep = [[False] * (B + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        a = assets[i - 1]
        cost = int(round(float(a.get("maliyet", 0) or 0)))
        value = float(a.get("skor", 0) or 0)

        # Negatif/boş cost güvenliği
        if cost < 0:
            cost = 0

        for b in range(B + 1):
            best = dp[i - 1][b]
            take = -1.0
            if cost <= b:
                take = dp[i - 1][b - cost] + value

            if take > best:
                dp[i][b] = take
                keep[i][b] = True
            else:
                dp[i][b] = best

    # Backtrack
    chosen: List[Dict[str, Any]] = []
    b = B
    for i in range(n, 0, -1):
        if keep[i][b]:
            a = assets[i - 1]
            chosen.append(a)
            cost = int(round(float(a.get("maliyet", 0) or 0)))
            b -= max(cost, 0)

    # Sıralama + max_count
    chosen_sorted = sorted(chosen, key=lambda x: float(x.get("skor", 0) or 0), reverse=True)
    max_count = max(0, int(max_count))
    if max_count and len(chosen_sorted) > max_count:
        chosen_sorted = chosen_sorted[:max_count]

    total_cost = sum(int(round(float(a.get("maliyet", 0) or 0))) for a in chosen_sorted)
    total_value = sum(float(a.get("skor", 0) or 0) for a in chosen_sorted)

    summary = {
        "budget": B,
        "selected_count": len(chosen_sorted),
        "total_cost": total_cost,
        "total_score_sum": total_value,
    }
    return chosen_sorted, summary
