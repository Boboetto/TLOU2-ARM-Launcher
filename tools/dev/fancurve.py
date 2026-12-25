"""fancurve.py [apply]: sets the "moderate" fan curve the way Armada Control does (its own functions write the file).
Without "apply" it only prints the file it would write. The curve before is in work/backup/power-profiles.conf.2026-12-17."""
import sys
sys.path.insert(0, '/usr/share/decky-plugins/armada-control/py_modules')
from armada_control import fan_curves as fc
CURVE = sys.argv[2] if len(sys.argv) > 2 else '55:0,56:51,62:70,67:102,71:150,75:200,79:240,84:255'
state = fc.get_state()
curves = {n: dict(c) for n, c in state['fanCurves'].items()}
curves['moderate']['curve'] = CURVE
if sys.argv[1:] == ['apply']:
    print('moderate is now', fc.save_all(curves, state['fanSettings'])['fanCurves']['moderate'])
else:
    print(fc.render_all(curves, state['fanSettings']))
