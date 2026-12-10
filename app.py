import os
import json
from flask import Flask, render_template, request, redirect, url_for, jsonify

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPT_DIR = os.path.join(BASE_DIR, 'scripts')
CONFIG_FILE = os.path.join(BASE_DIR, 'config.json')
SCRIPTS_CONF = os.path.join(BASE_DIR, 'scripts.conf')


def load_script_list():
    """
    Parse scripts.conf → list of dicts: [{'file': 'a.py', 'desc': 'Does A'}, ...]
    First whitespace-separated token is the filename; everything after is the description.
    """
    entries = []
    if not os.path.exists(SCRIPTS_CONF):
        return entries
    with open(SCRIPTS_CONF, 'r') as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split(None, 1)  # split on first run of whitespace
            filename = parts[0]
            desc = parts[1].strip() if len(parts) > 1 else filename
            entries.append({'file': filename, 'desc': desc})
    return entries


def get_selected():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE) as f:
                return json.load(f).get('selected', '')
        except (json.JSONDecodeError, OSError):
            return ''
    return ''


def save_selected(script):
    tmp = CONFIG_FILE + '.tmp'
    with open(tmp, 'w') as f:
        json.dump({'selected': script}, f)
    os.replace(tmp, CONFIG_FILE)


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        selected = request.form.get('script', '')
        save_selected(selected)
        return redirect(url_for('index'))

    return render_template(
        'index.html',
        scripts=load_script_list(),
        selected=get_selected(),
    )


@app.route('/status')
def status():
    status_file = os.path.join(BASE_DIR, 'status.json')
    try:
        with open(status_file) as f:
            return jsonify(json.load(f))
    except (FileNotFoundError, json.JSONDecodeError):
        return jsonify({"running": None, "pid": None})


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=80)

