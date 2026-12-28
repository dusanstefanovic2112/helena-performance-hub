import json
import re
import urllib.request
from datetime import datetime, timezone

ATHLETE_URL = "https://taekwondo.tv/en/athletes/75859-helena-stefanovic"
RANKING_EU_URL = "https://taekwondo.tv/en/rankings/european-kyorugi/european-cadet/f-47kg"
RANKING_CH_URL = "https://ksdranking.taekwondo.ch/rankings"
WT_CALENDAR_URL = "https://www.worldtaekwondo.org/calendar/event-calendar/list?typeCd=TW&detailsKey=&year=2027"
KEY_EVENTS_2027 = ["Poissy", "Insubria", "Italy Open", "Strasbourg", "Kaiserwinkel", "Lux", "Swiss Open", "Austrian Open", "President"]

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; HelenaPerfHubBot/1.0)"}


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_eu_ranking(html: str) -> dict:
    data = {"rank": None, "points": None, "total_athletes": None}
    m_total = re.search(r"of\s*(\d+)\s*athletes", html, re.IGNORECASE)
    if m_total:
        data["total_athletes"] = int(m_total.group(1))
    m_row = re.search(r"Helena Stefanovic.{0,300}?#(\d+).{0,300}?Points.{0,120}?([\d\.]+)", html, re.IGNORECASE | re.DOTALL)
    if m_row:
        data["rank"] = int(m_row.group(1))
        data["points"] = float(m_row.group(2))
    return data


def parse_athlete_summary(html: str) -> dict:
    out = {"matches": None, "wins": None, "losses": None, "win_rate": None}
    m_m = re.search(r"Total Matches\s*<[^>]*>\s*(\d+)", html, re.IGNORECASE)
    m_w = re.search(r"Wins\s*<[^>]*>\s*(\d+)", html, re.IGNORECASE)
    m_l = re.search(r"Losses\s*<[^>]*>\s*(\d+)", html, re.IGNORECASE)
    m_r = re.search(r"Win Rate\s*<[^>]*>\s*([\d\.]+%)", html, re.IGNORECASE)
    if m_m:
        out["matches"] = int(m_m.group(1))
    if m_w:
        out["wins"] = int(m_w.group(1))
    if m_l:
        out["losses"] = int(m_l.group(1))
    if m_r:
        out["win_rate"] = m_r.group(1)
    return out


def main():
    result = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "sources": {
            "athlete": ATHLETE_URL,
            "eu_ranking": RANKING_EU_URL,
            "ch_ranking": RANKING_CH_URL,
        },
        "eu_ranking": {},
        "athlete_summary": {},
        "errors": [],
    }
    try:
        eu_html = fetch_text(RANKING_EU_URL)
        result["eu_ranking"] = parse_eu_ranking(eu_html)
    except Exception as e:
        result["errors"].append(f"EU ranking error: {e}")

    try:
        ath_html = fetch_text(ATHLETE_URL)
        result["athlete_summary"] = parse_athlete_summary(ath_html)
    except Exception as e:
        result["errors"].append(f"Athlete profile error: {e}")

    try:
        wt_html = fetch_text(WT_CALENDAR_URL)
        alerts = []
        for ev in KEY_EVENTS_2027:
            for m in re.finditer(re.escape(ev), wt_html, re.IGNORECASE):
                snippet = wt_html[max(0, m.start()-80):m.end()+120]
                if re.search(r"POSTPONED|CANCELLED|UPDATED|RESCHEDULED", snippet, re.IGNORECASE):
                    alerts.append({"event": ev, "flag": "STATUS_CHANGE_DETECTED"})
                    break
        result["tournament_alerts_2027"] = alerts
    except Exception as e:
        result["errors"].append(f"WT calendar error: {e}")

    with open("helena_live_data.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print("Updated helena_live_data.json:", json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
