"""
IN THIS FILE WE CALCULATE HOW MUCH 
HEAT CO2 AND MOISTURE A PERSON CAN GENERATE IN A ROOM 
"""

class Occupancy:
    def __init__(self,people = 8):
        self.people = people #current no of people 
        #generation per people 
        self.heat_per_person = 100 #watts 
        self.moisture_per_person = 50 #grams/hours
        self.co2_per_person = 18 #ltr/hr

    def calculate_heat(self):
        return self.people * self.heat_per_person
    def calculate_co2(self):
        return self.people * self.co2_per_person
    def calculate_moisture(self):
        return self.people * self.moisture_per_person
    def update_occupancy(self,max_people):
        self.people = max(0,max_people)