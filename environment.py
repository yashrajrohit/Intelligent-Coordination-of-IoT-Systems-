"""
ENVIRONMENT - This file is the base of whole assigment , as it will store values 
such as room height width length floor area and volume 
for simulation :
    room values 
    height = 3 meters 
    width = 6 meters 
    length = 8 meters 
    floor area = 48m^2
    volume = h x w x l = 144 m^3
"""

class Environment:
    def __init__(self):
        #room dimensions in meters 
        self.height = 3 
        self.width = 6 
        self.length = 8
        #volume in cubic meters  
        self.volume = self.height * self.width * self.length 

        #initial environmemtal parameters
        self.humidity = 68.0    #relative humidity (%) 
        self.temperature = 28.0 #in celcius 
        self.co2 = 1200.0       #in pmm 
        self.pm25 = 30.0        #in micrograms per cubic meters 

        self.people = 8 #initial peoples in the rooms 

    def display_initial_state(self):
        print("--INITIAL ENVIRONMENT PARAMERTS AND ROOM OCCUPANCY--")

        print(f"Room Volume - {self.volume}")
        print(f"ROOM OCCUPANCY - {self.people}")
        print(f"INITIAL ENVIRONMENTAL PARAMETERS ")
        print(f"Temperature (celcius):{self.temperature}")
        print(f"Humidity (relative %): {self.humidity}")
        print(f"co2 (pmm): {self.co2}")
        print(f"pm25 (m^3): {self.pm25}")

    def update_co2(self,generation_1ph,removal_1ph,dt_time):
        room_volume_ltr = self.volume*1000
        #net co2 during this timestamp 
        net_co2_ltr = (generation_1ph - removal_1ph)*(dt_time/60)
        co2_change = ( net_co2_ltr / room_volume_ltr ) *1_000_000
        #update room co2 
        self.co2 += co2_change
        #sometimes negative concentration occurs to prevent 
        self.co2 = max(0,self.co2)
    def update_temperature(self, human_heat, device_heat, cooling_HVAC, dt_minutes):

        net_heat = human_heat + device_heat - cooling_HVAC

        dt_seconds = dt_minutes * 60    

        thermal_capacity = self.volume * 1.2 * 1005 *     10

        temperature_change = (
            net_heat * dt_seconds) / thermal_capacity

        self.temperature += temperature_change


    def update_humidity(
        self,
        moisture_generated_gph,
        moisture_added_gph,
        moisture_removed_gph,
        dt_minutes):
        import math

        # Saturation vapour pressure
        saturation_pressure = 610.94 * math.exp(
            (17.625 * self.temperature)
            / (self.temperature + 243.04)
        )

        # Convert relative humidity to moisture density (g/m3)
        vapour_density = (
            (self.humidity / 100)
            * saturation_pressure
            / (461.5 * (self.temperature + 273.15))
            * 1000
        )

        # Current moisture mass
        moisture_mass = vapour_density * self.volume

        # Net moisture change
        net_moisture = (
            moisture_generated_gph
            + moisture_added_gph
            - moisture_removed_gph
        )

        moisture_mass += net_moisture * (dt_minutes / 60)

        moisture_mass = max(0, moisture_mass)

        # Convert moisture density back into RH
        new_density = moisture_mass / self.volume

        self.humidity = (
            new_density
            * 461.5
            * (self.temperature + 273.15)
            / (saturation_pressure * 1000)
        ) * 100

        self.humidity = max(0, min(100, self.humidity))

    def update_pm25(self, outdoor_inflow, indoor_generation, purifier_removal, natural_removal, dt_minutes):

        #Calculate net PM2.5 change per hour
        net_pm25 = (
        outdoor_inflow
        + indoor_generation
        - purifier_removal
        - natural_removal
        )

    # Converting hourly change into the current timestep
        pm25_change = net_pm25 * (dt_minutes / 60)

    # Update PM2.5 concentrationn
        self.pm25 += pm25_change

    # Prevent negative concentration
        self.pm25 = max(0, self.pm25)





