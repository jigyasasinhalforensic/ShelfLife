from typing import List
from backend.database import list_products, list_subscriptions


def get_urgent_alerts(within_days: int = 7) -> List[str]:
    alerts: List[str] = []

    for p in list_products():
        w_days = p.get("warranty_days_left")
        if w_days is not None and 0 <= w_days <= within_days:
            alerts.append(f"Warranty ending in {w_days}d: {p['name']}")

        r_days = p.get("return_days_left")
        if r_days is not None and 0 <= r_days <= within_days:
            alerts.append(f"Return window ends in {r_days}d: {p['name']}")

    for s in list_subscriptions():
        days = s.get("days_left")
        if days is not None and 0 <= days <= within_days:
            label = "Free trial ends" if s.get("is_free_trial") else "Renews"
            alerts.append(f"{label} in {days}d: {s['service_name']}")

    return alerts


def send_startup_toast() -> List[str]:
    alerts = get_urgent_alerts(within_days=7)
    if not alerts:
        return []

    summary = "\n".join(alerts[:3])
    if len(alerts) > 3:
        summary += f"\n+ {len(alerts) - 3} more item(s)"

    try:
        from winotify import Notification, audio
        toast = Notification(
            app_id="ShelfLife",
            title=f"ShelfLife: {len(alerts)} Item(s) Need Attention",
            msg=summary,
            duration="short"
        )
        toast.set_audio(audio.Default, loop=False)
        toast.show()
    except Exception as exc:
        print(f"[Notifier] Toast skipped: {exc}")

    return alerts