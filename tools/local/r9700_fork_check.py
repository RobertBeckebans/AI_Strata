"""Exercise the local GSQ fork: text, tools and spatial image understanding."""
import base64
import json
from pathlib import Path
import re
import time

from PIL import Image, ImageDraw
import requests

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / '.strata-local/fork-check'
BASE = 'http://127.0.0.1:8081'

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = {'checked_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'base_url': BASE}
    health = requests.get(BASE + '/health', timeout=10)
    health.raise_for_status()
    result['health'] = health.json()
    model = result['health']['model']
    assert 'gsq' in model and 'fork' in model, f'Unexpected model: {model}'
    assert result['health']['images'], 'Vision is not enabled'

    def chat(name, **body):
        started = time.perf_counter()
        reply = requests.post(BASE + '/v1/chat/completions', json={
            'model': model, 'temperature': 0, 'reasoning_effort': 'off',
            'max_tokens': 256, **body,
        }, timeout=180)
        reply.raise_for_status()
        data = reply.json()
        result[name] = {'seconds': round(time.perf_counter() - started, 3), 'response': data}
        return data['choices'][0]['message']

    try:
        arithmetic = chat('arithmetic', messages=[{'role': 'user', 'content': 'Was ergibt 17 + 25? Antworte nur mit der Zahl.'}])
        german = chat('german', messages=[{'role': 'user', 'content': 'Erkläre in zwei kurzen deutschen Sätzen, was eine Grafikkarte macht.'}])
        tool = chat('tool', messages=[{'role': 'user', 'content': 'Rufe get_weather auf, um das aktuelle Wetter in Berlin abzufragen. Erfinde kein Wetter.'}], tools=[{
            'type': 'function', 'function': {'name': 'get_weather', 'description': 'Get weather for a city.',
            'parameters': {'type': 'object', 'properties': {'city': {'type': 'string'}}, 'required': ['city']}}
        }], tool_choice='auto')
        im = Image.new('RGB', (512, 512))
        draw = ImageDraw.Draw(im)
        for box, color in [((0, 0, 255, 255), 'red'), ((256, 0, 511, 255), 'green'),
                           ((0, 256, 255, 511), 'blue'), ((256, 256, 511, 511), 'yellow')]:
            draw.rectangle(box, fill=color)
        picture = OUT / 'quadrants.png'
        im.save(picture)
        encoded = base64.b64encode(picture.read_bytes()).decode('ascii')
        vision = chat('vision', messages=[{'role': 'user', 'content': [
            {'type': 'text', 'text': 'Identify the color of each quadrant in this image. Return a JSON object with keys top_left, top_right, bottom_left, bottom_right and lowercase English color names. No Markdown.'},
            {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + encoded}},
        ]}])
        raw = vision.get('content') or ''
        match = re.search(r'\{[^{}]*\}', raw)
        colors = json.loads(match.group()) if match else {}
        calls = tool.get('tool_calls') or []
        result['checks'] = {
            'arithmetic': (arithmetic.get('content') or '').strip() == '42',
            'german_nonempty': len(german.get('content') or '') > 30,
            'tool_call': bool(calls and calls[0]['function']['name'] == 'get_weather' and json.loads(calls[0]['function']['arguments']).get('city', '').lower() == 'berlin'),
            'vision_quadrants': colors == {'top_left': 'red', 'top_right': 'green', 'bottom_left': 'blue', 'bottom_right': 'yellow'},
        }
    finally:
        (OUT / 'results.json').write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0 if all(result['checks'].values()) else 1

if __name__ == '__main__':
    raise SystemExit(main())
