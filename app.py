import json
import math
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from aircraft_specs import aircraft_data
from physics_model import find_best_flap_setting, runway_feasibility, simulate_takeoff

ROOT = Path(__file__).resolve().parent
AIRCRAFT = {name: specs for group in aircraft_data.values() for name, specs in group.items()}
METRES_PER_FOOT = 0.3048
METRES_PER_SECOND_PER_KNOT = 0.514444
LIMITS = {
    'temperature': (-40, 55),
    'elevation': (0, 15_000),
    'wind': (-70, 70),
    'runway': (500, 15_000),
}


def mass_limits(aircraft):
    # Educational range around the model's reference mass, in kilograms.
    mass = aircraft['mass']
    return mass * 4 // 5, mass * 6 // 5


def aircraft_options():
    return [
        {'name': name, 'mass': specs['mass'], 'massLimits': mass_limits(specs),
         'flaps': list(specs['flaps'])}
        for name, specs in AIRCRAFT.items()
    ]


def simulation(inputs):
    if not isinstance(inputs, dict) or not isinstance(inputs.get('aircraft'), str):
        raise ValueError('Choose an aircraft.')
    aircraft = AIRCRAFT.get(inputs['aircraft'])
    if aircraft is None:
        raise ValueError('Choose an aircraft.')

    minimum, maximum = mass_limits(aircraft)
    mass = inputs.get('mass')
    if type(mass) not in (int, float) or not minimum <= mass <= maximum:
        raise ValueError(f'Enter a mass between {minimum:,} and {maximum:,} kg for this aircraft.')

    for name, (minimum, maximum) in LIMITS.items():
        value = inputs.get(name)
        if type(value) not in (int, float) or not minimum <= value <= maximum:
            raise ValueError(f'Check the {name} setting.')

    flap = inputs.get('flap')
    arguments = (
        aircraft, inputs['elevation'] * METRES_PER_FOOT,
        inputs['temperature'], inputs['wind'], mass,
    )
    if flap == 'Automatic':
        selected_flap, results = find_best_flap_setting(*arguments)
        if selected_flap is None:
            return {'reason': 'Takeoff not possible with any flap setting.'}
        result = results[selected_flap]
    else:
        selected_flap = next((key for key in aircraft['flaps'] if str(key) == flap), None)
        if selected_flap is None:
            raise ValueError('Choose a flap setting.')
        result = simulate_takeoff(aircraft, selected_flap, *arguments[1:])

    rotation_time = next(
        (time for time, speed in zip(result['times'], result['airspeeds'])
         if speed >= result['rotation_speed']),
        None,
    )
    runway = inputs['runway'] * METRES_PER_FOOT
    feasible, remaining = runway_feasibility(result, runway)
    stop_time = result['time']
    samples = [[0, 0, result['airspeeds'][0] / METRES_PER_SECOND_PER_KNOT, 0]]
    hit_runway_end = False

    for index in range(1, len(result['times'])):
        time = result['times'][index]
        distance = result['distances'][index] / METRES_PER_FOOT
        airspeed = result['airspeeds'][index] / METRES_PER_SECOND_PER_KNOT
        groundspeed = result['ground_speeds'][index] / METRES_PER_SECOND_PER_KNOT
        if result['distances'][index] > runway:
            prior_time, prior_distance, prior_air, prior_ground = samples[-1]
            fraction = (inputs['runway'] - prior_distance) / (distance - prior_distance)
            stop_time = prior_time + (time - prior_time) * fraction
            samples.append([
                stop_time, inputs['runway'], prior_air + (airspeed - prior_air) * fraction,
                prior_ground + (groundspeed - prior_ground) * fraction,
            ])
            hit_runway_end = True
            break
        samples.append([time, distance, airspeed, groundspeed])

    return {
        'samples': samples,
        'runway': inputs['runway'],
        'stopTime': stop_time,
        'rotationTime': rotation_time if rotation_time is not None and rotation_time <= stop_time else None,
        'liftoff': feasible is True,
        'runwayEnd': hit_runway_end,
        'remaining': remaining / METRES_PER_FOOT if remaining is not None else None,
        'reason': result['reason'],
        'flap': selected_flap,
        'rotationSpeed': result['rotation_speed_ias'] / METRES_PER_SECOND_PER_KNOT,
        'groundRoll': result['distance'] / METRES_PER_FOOT if result['success'] else None,
        'takeoffTime': result['time'] if result['success'] else None,
        'airDensity': result['air_density'],
    }


class SimulatorHandler(SimpleHTTPRequestHandler):
    def send_json(self, data, status=HTTPStatus.OK):
        payload = json.dumps(data, allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def translate_path(self, path):
        path = unquote(urlsplit(path).path)
        if path == '/':
            return str(ROOT / 'web' / 'index.html')
        if path in ('/physics', '/physics/'):
            return str(ROOT / 'web' / 'physics.html')
        if path in ('/credits', '/credits/'):
            return str(ROOT / 'web' / 'credits.html')
        if path in ('/web/index.html', '/web/simulator.js', '/web/styles.css'):
            return str(ROOT / path.lstrip('/'))
        if path.startswith(('/assets/Scenery/', '/assets/aircraft/')) and path.endswith('.png'):
            candidate = (ROOT / path.lstrip('/')).resolve()
            if candidate.parent in (ROOT / 'assets' / 'Scenery', ROOT / 'assets' / 'aircraft'):
                return str(candidate)
        return str(ROOT / 'web' / '.missing')

    def do_GET(self):
        if self.path == '/api/aircraft':
            self.send_json(aircraft_options())
        else:
            super().do_GET()

    def do_POST(self):
        if self.path != '/api/simulate':
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 1 <= length <= 4096:
                raise ValueError('Invalid simulation request.')
            result = simulation(json.loads(self.rfile.read(length)))
        except ValueError as error:
            self.send_json({'error': str(error)}, HTTPStatus.BAD_REQUEST)
            return
        self.send_json(result)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    handler = partial(SimulatorHandler, directory=ROOT)
    with ThreadingHTTPServer(('127.0.0.1', args.port), handler) as server:
        print(f'Aircraft Takeoff Simulator · http://127.0.0.1:{server.server_port}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
