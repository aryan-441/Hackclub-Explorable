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
    effective_thrust = max_thrust * rho / RHO0
    return effective_thrust #returns thrust in Newtons

def calculate_propeller_thrust(engine_power, efficiency, max_static_thrust,airspeed, rho):
    effective_power = engine_power * (rho/RHO0)
    thrust = (efficiency * effective_power) / max(airspeed,1)
    static_limit = max_static_thrust * (rho/ RHO0)
    return min(static_limit,thrust)
