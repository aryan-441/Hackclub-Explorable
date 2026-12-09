'''VR CALCULATION MODEL'''
import math
from aircraft_specs import aircraft_data

def calculate_stall_speed(mass,wing_area,cl_max,rho):
    stall_speed = math.sqrt((2*mass*9.81) / (rho * wing_area * cl_max))
    return stall_speed
