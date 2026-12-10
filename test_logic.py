import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import typing_speed_checker as t

e = t.TypingEngine()
e.set_text('hello world')
changed, ok = e.type_char('h')
assert changed and ok, "h should be correct"
changed, ok = e.type_char('x')
assert changed and not ok, "x should be incorrect"
assert e.backspace() == True
assert e.typed == 'h', f"typed={e.typed!r}"

s = t.StatsTracker()
s.start()
s.record(True); s.record(False); s.record(True)
net, raw, acc, err = s.compute()
assert err == 1, f"err={err}"

th = t.Theme()
assert th.is_dark
th.toggle()
assert not th.is_dark

with tempfile.TemporaryDirectory() as temp_dir:
    storage = t.Storage(Path(temp_dir) / 'history.json')
    storage.add_result(50.0, 95.0, 2, '30s', 90.0)
    assert storage.data['best_wpm'] == 50.0

assert t.lerp_color('#000000', '#ffffff', 0.5) == '#7f7f7f'
assert t.lerp_color('#000000', '#ffffff', 0.0) == '#000000'
assert t.lerp_color('#000000', '#ffffff', 1.0) == '#ffffff'

print('All logic tests passed')