'''AIRCRAFT SPECS'''
aircraft_data = { #figures are approx- from research, estimates, and published specs
    'COMMERCIAL':{
        'A320-200' : {
            'mass' : 70000,
            'wing_area':122.6,
            'engine_type':'turbofan',
            'max_thrust':240200,#newtons
            'cd0':0.018, #drag coefficient when 0 lift
            'k':0.039, #induced drag factor
            'cd0_gear':0.017, #landing gear drag coefficient
            'flaps':{ #dif flap settings
                '1+F':{
                    'cl_max': 2.35, #max lift coefficient
                    'cl_ground':0.5, #lift coefficient during takeoff, before the plane lifts off
                    'cd0_flaps':0.010 #flap drag coefficient
                }
            }
            
        },
    
        'B737-800':{
            'mass':79015,
            'wing_area':124.6,
            'engine_type':'turbofan',
            'max_thrust':242880,
            'cd0':0.019,
            'k':0.042,
            'cd0_gear':0.017,
            'flaps':{
                5:{
                    'cl_max':2.0,
                    'cl_ground':0.55,
                    'cd0_flaps':0.00008
                },
                15:{
                    'cl_max':2.2,
                    'cl_ground':0.7,
                    'cd0_flaps':0.00066
                }
            }
        },

        'B777-300ER':{
            'mass':250000,
            'wing_area': 436.8,
            'engine_type':'turbofan',
            'max_thrust': 1024000,
            'cd0':0.024,
            'k':0.043,
            'cd0_gear':0.016,
            'flaps':{
                5:{
                    'cl_max': 1.8,
                    'cl_ground':0.45,
                    'cd0_flaps': 0.008
                },
                15:{
                    'cl_max':2.0,
                    'cl_ground':0.6,
                    'cd0_flaps':0.018,
                },
                20: {
                    "cl_max": 2.15,
                    "cl_ground": 0.75,
                    "cd0_flaps": 0.030
                }
            }
        }
    },
    'GA':{
        'C172 Skyhawk':{
            'mass':1100,
            'wing_area':16.17,
            'engine_type':'propeller',
            'engine_power':134226, #it's a propeller engine so power instead of thrust
            'propeller_efficiency':0.75,
            'max_static_thrust':2000,
            'cd0':0.031,
            'k':0.054,
            'cd0_gear':0.0,
            'flaps':{
                0:{
                    'cl_max':1.54,
                    'cl_ground':0.31,
                    'cd0_flaps':0.0,
                }
            ,
            10:{
                'cl_max':1.66,
                'cl_ground':0.5,
                'cd0_flaps':0.012
            }}
        }
        
    },
    'FIGHTERS':{
        'F35':{
             "mass": 24000,
        "wing_area": 42.7,
        "engine_type": "afterburning_turbofan",
        "max_thrust": 178000,
        "cd0": 0.025,
        "k": 0.100,
        "cd0_gear": 0.020,

        "flaps": {
            "AUTO": {
                "cl_max": 1.40,
                "cl_ground": 0.45,
                "cd0_flaps": 0.010
            }

        }
    }
}
}
