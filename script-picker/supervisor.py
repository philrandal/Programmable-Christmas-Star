import json
import os
import signal
import subprocess
import sys
import time

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, 'config.json')
STATUS_FILE = os.path.join(BASE_DIR, 'status.json')
SCRIPTS_CONF = os.path.join(BASE_DIR, 'scripts.conf')
SCRIPT_DIR = os.path.join(BASE_DIR, 'scripts')

POLL_INTERVAL = 1.0       # seconds between checks of config.json
RESTART_DELAY = 3.0       # seconds to wait before restarting a crashed script
STOP_TIMEOUT  = 5.0       # seconds to wait for SIGTERM before SIGKILL

current_script = None     # filename of the running script (or None)
current_proc = None       # subprocess.Popen instance (or None)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def read_selection():
    """Return the currently selected script filename from config.json, or ''."""
    try:
        with open(CONFIG_FILE) as f:
            return json.load(f).get('selected', '')
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return ''


def describe(filename):
    """Look up the description for a filename from scripts.conf."""
    try:
        with open(SCRIPTS_CONF) as f:
            for raw in f:
                line = raw.strip()
                if not line or line.startswith('#'):
                    continue
                parts = line.split(None, 1)
                if parts[0] == filename:
                    return parts[1].strip() if len(parts) > 1 else filename
    except FileNotFoundError:
        pass
    return filename


def write_status():
    """Atomically write status.json with the current running state."""
    data = {
        "running": current_script,
        "pid": current_proc.pid if current_proc and current_proc.poll() is None else None,
    }
    tmp = STATUS_FILE + '.tmp'
    try:
        with open(tmp, 'w') as f:
            json.dump(data, f)
        os.replace(tmp, STATUS_FILE)
    except OSError as e:
        print(f"[supervisor] Could not write status file: {e}", flush=True)


# ---------------------------------------------------------------------------
# Start / stop
# ---------------------------------------------------------------------------

def stop_current():
    """Kill the running script's process group (SIGTERM, then SIGKILL)."""
    global current_proc, current_script
    if current_proc and current_proc.poll() is None:
        print(f"[supervisor] Stopping {current_script} (pid {current_proc.pid})", flush=True)
        try:
            os.killpg(os.getpgid(current_proc.pid), signal.SIGTERM)
        except ProcessLookupError:
            pass

        try:
            current_proc.wait(timeout=STOP_TIMEOUT)
            print(f"[supervisor] {current_script} exited cleanly.", flush=True)
        except subprocess.TimeoutExpired:
            print(f"[supervisor] {current_script} did not exit in {STOP_TIMEOUT}s — SIGKILL", flush=True)
            try:
                os.killpg(os.getpgid(current_proc.pid), signal.SIGKILL)
            except ProcessLookupError:
                pass
            current_proc.wait()

    current_proc = None
    current_script = None
    write_status()


def start_script(name):
    """Start the given script in its own process group."""
    global current_proc, current_script

    if not name:
        print("[supervisor] No script selected — idling.", flush=True)
        write_status()
        return

    path = os.path.join(SCRIPT_DIR, name)
    if not os.path.exists(path):
        print(f"[supervisor] Script not found: {path}", flush=True)
        current_proc = None
        current_script = None
        write_status()
        return

    print(f"[supervisor] Starting {name} — {describe(name)}", flush=True)

    try:
        current_proc = subprocess.Popen(
            [sys.executable, path],
            cwd=SCRIPT_DIR,
            start_new_session=True,   # new process group so killpg catches children
        )
        current_script = name
    except OSError as e:
        print(f"[supervisor] Failed to start {name}: {e}", flush=True)
        current_proc = None
        current_script = None

    write_status()


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------

def main():
    global current_script, current_proc
    print("[supervisor] Started.", flush=True)
    print(f"[supervisor] Config:      {CONFIG_FILE}", flush=True)
    print(f"[supervisor] Status:      {STATUS_FILE}", flush=True)
    print(f"[supervisor] Scripts dir: {SCRIPT_DIR}", flush=True)

    # On boot: honour whatever is already saved
    wanted = read_selection()
    start_script(wanted)

    while True:
        time.sleep(POLL_INTERVAL)
        wanted = read_selection()

        # --- Selection changed → restart --------------------------------
        if wanted != current_script:
            print(f"[supervisor] Selection changed: {current_script!r} -> {wanted!r}", flush=True)
            stop_current()
            start_script(wanted)
            continue

        # --- Script exited on its own → auto-restart --------------------
        if current_proc is not None and current_proc.poll() is not None:
            print(
                f"[supervisor] {current_script} exited with code "
                f"{current_proc.returncode}. Restarting in {RESTART_DELAY:.0f}s…",
                flush=True,
            )
            current_proc = None
            current_script = None
            write_status()
            time.sleep(RESTART_DELAY)

            # Re-read selection in case it changed during the sleep
            wanted = read_selection()
            start_script(wanted)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n[supervisor] Interrupted — stopping child.", flush=True)
        stop_current()

