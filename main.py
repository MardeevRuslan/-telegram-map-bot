import logging
import os
import subprocess
import sys
import time

import psutil

from dotenv import load_dotenv
from bot.logger import setup_logging
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters
from bot.handlers import start, handle_message, handle_clean
from bot.web_app import app as fastapi_app
from bot.storage import storage

SSH_PATH = r"C:\Windows\System32\OpenSSH\ssh.exe"
TUNNEL_MODE = "localhost.run"  # serveo.net | localhost.run
LOCK_FILE = os.path.join(os.path.dirname(__file__), "data", "bot.lock")

setup_logging()
log = logging.getLogger(__name__)

load_dotenv()

def _acquire_lock():
    if os.path.exists(LOCK_FILE):
        try:
            with open(LOCK_FILE) as f:
                old_pid = int(f.read().strip())
            if psutil.pid_exists(old_pid):
                log.critical("Bot already running (PID %s). Exiting.", old_pid)
                sys.exit(1)
        except (ValueError, OSError):
            pass
    with open(LOCK_FILE, "w") as f:
        f.write(str(os.getpid()))

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN not set in .env file")

TUNNEL_PORT = int(os.getenv("TUNNEL_PORT", "8765"))

_tunnel_proc: subprocess.Popen | None = None


def setup_tunnel(port: int) -> str:
    if not os.path.exists(SSH_PATH):
        log.critical("SSH client not found at %s", SSH_PATH)
        sys.exit(1)

    host = "serveo.net"
    url_marker = "Forwarding HTTP traffic from"
    if TUNNEL_MODE == "localhost.run":
        host = "nokey@localhost.run"
        url_marker = "tunneled with tls termination"

    log.info("Starting %s tunnel on port %d...", host, port)
    tmp_log = os.path.join(os.path.dirname(__file__), "logs", "tunnel_output.log")
    with open(tmp_log, "w", encoding="utf-8") as f:
        f.write("")
    proc = subprocess.Popen(
        [SSH_PATH,
         "-o", "StrictHostKeyChecking=no",
         "-o", "ServerAliveInterval=30",
         "-o", "ServerAliveCountMax=3",
         "-R", f"80:127.0.0.1:{port}",
         host],
        stdout=open(tmp_log, "a", encoding="utf-8"),
        stderr=subprocess.STDOUT,
        text=True,
    )
    global _tunnel_proc
    _tunnel_proc = proc

    seen_lines = 0
    url = None
    deadline = time.time() + 20
    while time.time() < deadline:
        time.sleep(0.3)
        try:
            with open(tmp_log, "r", encoding="utf-8") as f:
                lines = f.readlines()
                for i in range(seen_lines, len(lines)):
                    line = lines[i].strip()
                    if line:
                        log.debug("[%s] %s", TUNNEL_MODE, line)
                    if url_marker in line:
                        start = line.find("https://")
                        if start >= 0:
                            end = line.find(" ", start)
                            if end < 0:
                                end = len(line)
                            url = line[start:end]
                            break
                seen_lines = len(lines)
        except OSError:
            pass
        if url:
            break
        if proc.poll() is not None:
            log.critical("SSH process exited early with code %s", proc.returncode)
            try:
                with open(tmp_log, "r", encoding="utf-8") as f:
                    for line in f:
                        log.debug("[tunnel log] %s", line.rstrip())
            except OSError:
                pass
            sys.exit(1)

    if not url:
        log.critical("%s tunnel failed: URL not detected within 20s", TUNNEL_MODE)
        try:
            with open(tmp_log, "r", encoding="utf-8") as f:
                for line in f:
                    log.error("[tunnel log] %s", line.rstrip())
        except OSError:
            pass
        proc.kill()
        sys.exit(1)

    url = url.rstrip("/")
    log.info("%s tunnel URL: %s", TUNNEL_MODE, url)
    os.environ["TUNNEL_URL"] = url

    def monitor_tunnel():
        while True:
            time.sleep(15)
            if proc.poll() is not None:
                log.critical("%s SSH process exited with code %s — tunnel lost, shutting down", TUNNEL_MODE, proc.returncode)
                os._exit(1)

    from threading import Thread
    Thread(target=monitor_tunnel, daemon=True, name="tunnel-monitor").start()

    return url


async def error_handler(update, context):
    log.error("Update %s caused error: %s", update, context.error)


def main() -> None:
    log.info("=" * 60)
    log.info("Telegram Map Bot starting...")
    log.info("=" * 60)

    _acquire_lock()
    storage.clean_all()

    tunnel_url = setup_tunnel(TUNNEL_PORT)

    import uvicorn
    from threading import Thread
    server_thread = Thread(target=uvicorn.run, args=(fastapi_app,), kwargs={
        "host": "0.0.0.0", "port": TUNNEL_PORT, "log_level": "info", "log_config": None
    }, daemon=True, name="uvicorn")
    server_thread.start()
    time.sleep(1)

    log.info("Tunnel URL: %s", tunnel_url)
    log.info("-" * 60)

    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("clean", handle_clean))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_error_handler(error_handler)
    log.info("Bot polling started")
    try:
        app.run_polling()
    finally:
        if os.path.exists(LOCK_FILE):
            os.remove(LOCK_FILE)


if __name__ == "__main__":
    main()
