import streamlit as st
from aircraft_specs import aircraft_data
from physics_model import simulate_takeoff, find_best_flap_setting

st.set_page_config(
    page_title='Aircraft Takeoff Simulator',
    layout='wide'
)
st.title("Aircraft Takeoff Simulator")
st.write("Explore the physics behind aircraft takeoff and rotation speed.")

aircraft_names = []
for category in aircraft_data:
    for aircraft in aircraft_data[category]:
        aircraft_names.append(aircraft)
aircraft_type_box = st.selectbox("Aircraft", aircraft_names)

flap_setting_box = st.selectbox("Flap Setting", ['Automatic'] + list(aircraft['flaps'].keys()))
temperature = st.slider('Temperature (Celsius)', min_value=-40,max_value=55, value=15, step=1
                        )
runway_length = st.number_input("Runway length (m)",
                                min_value=100,
                                max_value=5500,
                                value=2500,
                                step=100)
