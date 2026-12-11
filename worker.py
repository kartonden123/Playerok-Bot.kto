import json
import os
import time
import urllib.request

BOT_BASE = os.getenv("BOT_BASE", "http://78.154.103.19:13671").rstrip("/")
STATUS_URL = f"{BOT_BASE}/status"
ADD_STOCK_URL = f"{BOT_BASE}/add_stock"
API_SECRET = os.getenv("API_SECRET", "qwd_secret_123")
STOCK_SOURCE_URL = os.getenv("STOCK_SOURCE_URL", "").strip()
STOCK_ITEMS_RAW = os.getenv("STOCK_ITEMS", "").strip()


def fetch_status() -> dict:
    req = urllib.request.Request(STATUS_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_items() -> list[str]:
    if STOCK_SOURCE_URL:
        req = urllib.request.Request(STOCK_SOURCE_URL, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw_text = resp.read().decode("utf-8", errors="replace")
        return [line.strip() for line in raw_text.splitlines() if line.strip()]
    if STOCK_ITEMS_RAW:
        return [part.strip() for part in STOCK_ITEMS_RAW.split("||") if part.strip()]
    return []


def push_stock(item_text: str) -> dict:
    payload = json.dumps({"key": API_SECRET, "item": item_text}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        ADD_STOCK_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-API-Key": API_SECRET,
            "User-Agent": "Mozilla/5.0",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main() -> None:
    queue = load_items()
    idx = 0
    print(f"[RailwayWorker] Запущен. Приёмник: {ADD_STOCK_URL}, позиций в источнике: {len(queue)}")

    while True:
        sleep_sec = 60
        try:
            st = fetch_status()
            count = int(st.get("count", 0))
            target = int(st.get("target_stock", 20))
            sleep_sec = max(10, int(st.get("cooldown_sec", 60)))

            if count < target:
                if not queue:
                    queue = load_items()
                    idx = 0
                if queue:
                    item_text = queue[idx % len(queue)]
                    idx += 1
                    res = push_stock(item_text)
                    print(f"[RailwayWorker] Отправлено -> ok={res.get('ok')}, склад={res.get('count')}/{target}")
                else:
                    print("[RailwayWorker] Склад неполный, но источник пуст (задай STOCK_SOURCE_URL или STOCK_ITEMS).")
            else:
                print(f"[RailwayWorker] Склад полный ({count}/{target}).")
        except Exception as e:
            print(f"[RailwayWorker] Ошибка цикла: {e}")

        time.sleep(sleep_sec)


if __name__ == "__main__":
    main()
