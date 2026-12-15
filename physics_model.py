'''VR CALCULATION MODEL'''
import math
from aircraft_specs import aircraft_data

G = 9.81
R = 287.05 #gas constant for dry air
T0 = 288.15 #sea-level temp in Kelvin
P0 = 101325 #sea-level pressure
LAPSE_RATE = 0.0065 #rate at which temp decreases with increasing altitude
ROLLING_COEFFICIENT = 0.02
RHO0 = 1.225

def calculate_stall_speed(mass,wing_area,cl_max,rho):
    stall_speed = math.sqrt((2*mass*G) / (rho * wing_area * cl_max)) #from the lift equation

    return stall_speed

def calculate_rotation_speed(stall_speed, rotation_factor=1.15):
    vr = stall_speed * rotation_factor
    return vr
def calculate_air_density(altitude, temperature):
    standard_temp = T0 - LAPSE_RATE * altitude
    atmospheric_pressure = P0 * ((standard_temp / T0) ** (G / (R * LAPSE_RATE)))
    air_density = atmospheric_pressure / (R * (temperature + 273.15)) #convert to kelvin
    return air_density

def calculate_lift(rho, airspeed, wing_area, cl_ground):
    lift_force = 0.5*rho*(airspeed ** 2)*wing_area*cl_ground
    return lift_force

def calculate_drag_coefficient(cd0, k, cl_ground, cd_gear, cd_flaps):
    CD = cd0 + k*(cl_ground**2) + cd_gear + cd_flaps
    return CD

def calculate_drag(rho,airspeed,wing_area, CD):
    drag_force = 0.5*rho*airspeed**2*wing_area*CD
    return drag_force

def calculate_rolling_resistance(mass,lift):
    normal_force = max(0,mass*G - lift) #normal force exerted by the runway
    rolling_resistance = ROLLING_COEFFICIENT * normal_force
    return rolling_resistance

def calculate_jet_thrust(max_thrust,rho):
    effective_thrust = max_thrust * rho / RHO0 #assuming that thrust is proportional to rho

    return effective_thrust #returns thrust in Newtons

def calculate_propeller_thrust(engine_power, efficiency, max_static_thrust,airspeed, rho):
    effective_power = engine_power * (rho/RHO0)
    thrust = (efficiency * effective_power) / max(airspeed,1) 
    #P = Fv, and I've also adjusted for the fact that the propeller doesn't convert
    #all engine shaft power into propulsive power by implementing efficiency
    static_limit = max_static_thrust * (rho/ RHO0) #as velocity approaches zero, calculated thrust approaches infinity so we impose a limit

    return min(static_limit,thrust)

def calculate_net_force(thrust,drag,rolling_resistace):
    force = thrust - drag - rolling_resistace
    return force

def calculate_acceleration(net_force,mass):
    acceleration = net_force / mass
    return acceleration
def tas_to_ias(tas, rho):
    return tas * math.sqrt(rho / RHO0) #true to indicated airspeed
def ias_to_tas(ias, rho):
    return ias * math.sqrt(RHO0/rho) #indicated airspeed to true airspeed

##GROUND ROLL SIMULATION
def simulate_takeoff(aircraft, flap_setting, altitude, temperature, wind_speed, mass=None):
    if mass is None:
        mass = aircraft['mass']
    if mass<=0:
        raise ValueError("Mass must be positive.")
    wing_area = aircraft['wing_area']
    flap_data = aircraft['flaps'][flap_setting]
    cl_max = flap_data['cl_max']
    cl_ground = flap_data['cl_ground']
    rotating = False
    
    cl_current = cl_ground


    rho = calculate_air_density(altitude,temperature)
    stall_speed = calculate_stall_speed(
        mass, wing_area, cl_max, rho
    )

    vr = calculate_rotation_speed(stall_speed)
    vr_ias = tas_to_ias(vr, rho)
    stall_speed_ias = tas_to_ias(stall_speed, rho)
    
    wind_speed_in_ms = wind_speed * 0.514444
    ground_speed = 0
    airspeed = max(0,wind_speed_in_ms) #whent the plane is stationery
    distance = 0
    time = 0
    dt = 0.1

    #data for animations

    times = [0]
    distances = [0]
    airspeeds = [airspeed]
    ground_speeds = [0]
    thrusts = []
    drags = []
    lifts = []
    rolling_resistances = []
    net_forces = []
    accelerations = []

    max_time = 120
    reason = None
    cl_rate = (cl_max - cl_ground) /3
    while True:
        if not rotating and airspeed >= vr:
            rotating = True

        if rotating:
            
            change_cl = cl_rate * dt
            cl_current = min(cl_current + change_cl, cl_max)
        lift = calculate_lift(rho, airspeed, wing_area, cl_current)
        if lift >= mass * G:
            break
        cd = calculate_drag_coefficient(
                aircraft['cd0'],
                aircraft['k'],
                cl_current,
                aircraft['cd0_gear'],
                flap_data['cd0_flaps'],
            )
        drag = calculate_drag(rho,airspeed, wing_area, cd)

        rolling_resistance = calculate_rolling_resistance(mass,lift)
        if aircraft['engine_type'] == 'propeller':
            thrust = calculate_propeller_thrust(
                aircraft[
                    'engine_power'
                ], aircraft['propeller_efficiency'],
                aircraft['max_static_thrust'],
                airspeed,
                rho
            )

        else:
            thrust = calculate_jet_thrust(
                max_thrust=aircraft['max_thrust'],
                rho=rho
            )

        net_force = calculate_net_force(
            thrust, drag, rolling_resistance
        )
        acceleration = calculate_acceleration(net_force,mass)


        if time >= max_time:
            if airspeed < vr:
                reason = "VR couldn't be reached within the simulation time."
            else:
                reason = "Sufficient lift couldn't be generated."
            break
        if ground_speed == 0 and acceleration <= 0:
            reason = 'Insufficient thrust.'
            break
        #kinematic equations
        distance += ground_speed * dt + 0.5 * acceleration * dt**2 #position-time eqn
        ground_speed += acceleration * dt #velocity-time eqn
        airspeed = max(0,ground_speed + wind_speed_in_ms)
        time += dt

        #storing data
        times.append(time)
        distances.append(distance)
        ground_speeds.append(ground_speed)
        airspeeds.append(airspeed)


        
        
    return {
        'success': reason is None,
        'reason':reason,
        'air_density':rho,
        'stall_speed':stall_speed,
        'rotation_speed':vr,
        'final_ground_speed':ground_speed,
        'distance':distance,
        'time':time,
        'times':times,
        'distances':distances,
        'airspeeds':airspeeds,
        'ground_speeds':ground_speeds,
        'rotation_speed_ias': vr_ias,
    'stall_speed_ias': stall_speed_ias,
    }

def runway_feasibility(result, runway_length):
    if not result['success']:
        return None, None

    distance = result['distances'][-1]
    remaining_length = runway_length - distance
    if remaining_length >= 0:
        return True, remaining_length
    return False, remaining_length


def find_best_flap_setting(aircraft, altitude, temperature, wind_speed, mass):
    results = {}
    optimal_flap = None
    min_distance = math.inf
    for setting in aircraft['flaps']:
        setting_result = simulate_takeoff(aircraft, setting, altitude, temperature, wind_speed, mass)
        results[setting] = setting_result

        if setting_result['success'] and setting_result['distance'] < min_distance:
            optimal_flap = setting
            min_distance = setting_result['distance']

    return optimal_flap, results
