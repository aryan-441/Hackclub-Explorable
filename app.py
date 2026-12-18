import streamlit as st
from aircraft_specs import aircraft_data
from physics_model import simulate_takeoff, find_best_flap_setting, runway_feasibility
import pandas as pd
st.set_page_config(
    page_title='Aircraft Takeoff Simulator',
    layout='wide'
)
st.title("Aircraft Takeoff Simulator")
st.write("Explore the physics behind aircraft takeoff and rotation speed.")

all_planes = {}
for category in aircraft_data:
    for name, specs in aircraft_data[category].items():
        all_planes[name] = specs
aircraft_type_box = st.selectbox("Aircraft", list(all_planes.keys()))
aircraft = all_planes[aircraft_type_box]

flap_setting_box = st.selectbox("Flap Setting", ['Automatic'] + list(aircraft['flaps'].keys()))
temperature = st.slider('Temperature (Celsius)', min_value=-40,max_value=55, value=15, step=1
                        )
runway_length = st.number_input("Runway length (ft)",
                                min_value=500,
                                max_value=15000,
                                value=4500,
                                step=100)
rwy_length_m = runway_length * 0.3048
elevation_box = st.slider('Runway Elevation (ft)', min_value=0, max_value=15000, value=0, step=100)
elevation_m = elevation_box * 0.3048
wind_speed_box = st.slider("Wind Speed in Knots (negative for tailwind and positive for headwind)",value=0, min_value=-70, max_value=70, step=1)
mass_box = st.number_input("Aircraft Mass", value=aircraft['mass'], min_value=1)


if st.button("Simulate Takeoff"):
    result = None
    st.write("Running the simulation.....")

    if flap_setting_box == 'Automatic':
        optimal_flap_setting, results = find_best_flap_setting(aircraft, elevation_m, temperature, wind_speed_box, mass_box)
        if optimal_flap_setting is None:
            st.error("Takeoff not possible with any flap setting.")

        else:
            result=results[optimal_flap_setting]
            st.write("Optimal Flap Setting", optimal_flap_setting)
            

    else:
        result = simulate_takeoff(aircraft, flap_setting_box, elevation_m, temperature, wind_speed_box, mass_box)

        if result is not None:
            if result['success']:
                feasible, remaining_length = runway_feasibility(result, rwy_length_m)

                if feasible:
                    st.success(f"Takeoff successful! The aircraft rotated with {(lambda m: m / 0.3048)(remaining_length):.2f} ft of the runway left.")
                else:
                    st.error(f"Runway too short! {(lambda m: m / 0.3048)(abs(remaining_length)):.2f} ft more of runway is required.")

                col1, col2, col3, col4 = st.columns(4)

                col1.metric("Rotation Speed (VR)",
                            f"{(lambda ms: ms / 0.514444)(result['rotation_speed_ias']):.2f} kt")

                col2.metric("Ground Roll",
                            f"{(lambda m: m / 0.3048)(result['distance']):.2f} ft")

                col3.metric("Takeoff Time",
                            f"{result['time']:.2f} s")

                col4.metric("Air Density",
                            f"{result['air_density']:.3f} kg/m³")

                utilisation = result['distance'] / rwy_length_m
                st.progress(min(utilisation, 1.0), text=f'Runway Utilisation: {utilisation * 100:.2f}%')
                # shows a progress bar
                data = pd.DataFrame({
                    'Time (s)': result['times'],
                    'Airspeed (kt)': [speed / 0.514444 for speed in result['airspeeds']],
                    'Ground Speed (kt)' : [speed / 0.514444 for speed in result['ground_speed']],
                    'Distance (ft)': [distance / 0.3048 for distance in result['distances']],
                    
                })
                st.dataframe(data)
                st.subheader("Speed vs Time")
                st.line_chart(data,x='Time (s)', y=['Airspeed (kt)', 'Ground Speed (kt)'])


                st.subheader("Distance vs Time")

                st.line_chart(
                    data,
                    x='Time (s)',
                    y='Distance (ft)'
)
            else:
                st.error(result['reason'])
        

    