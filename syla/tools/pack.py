"""Пакетира моделите като текст: python3 tools/pack.py (от папка syla).
Claude artifacts и някои други хостинги отказват .glb и .bin, затова сайтът зарежда *_glb.json и *_bin.json."""
import base64, json
for n in ('store.glb', 'city.glb', 'extra.bin'):
    with open('models/' + n, 'rb') as f: data = base64.b64encode(f.read()).decode()
    with open('models/' + n.replace('.', '_') + '.json', 'w') as f: json.dump({'b64': data}, f)
