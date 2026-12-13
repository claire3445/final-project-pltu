"""Notifikasi: selalu ke log, dan ke webhook bila WEBHOOK_URL diisi."""

import logging
import os

import requests

log = logging.getLogger(__name__)


def notify(message: str) -> None:
    log.error("ALERT: %s", message)
    url = os.getenv("WEBHOOK_URL")
    if not url:
        return
    try:  # "content" untuk Discord, "text" untuk Slack
        requests.post(url, json={"content": message, "text": message}, timeout=10).raise_for_status()
    except requests.RequestException as error:
        log.error("Webhook gagal: %s", type(error).__name__)  # jangan cetak URL rahasia


def on_failure(context: dict) -> None:
    ti = context["task_instance"]
    notify(f"GAGAL: {ti.dag_id}.{ti.task_id} run={context.get('run_id')} "
           f"error={context.get('exception')}")
