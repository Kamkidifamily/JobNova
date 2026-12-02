CONTINENT_LOCATIONS = {
    "Africa": ["Remote — Africa", "Nairobi, Kenya", "Mombasa, Kenya", "Kisumu, Kenya", "Eldoret, Kenya", "Kampala, Uganda", "Kigali, Rwanda", "Dar es Salaam, Tanzania", "Addis Ababa, Ethiopia", "Lagos, Nigeria", "Accra, Ghana", "Johannesburg, South Africa", "Cape Town, South Africa", "Cairo, Egypt"],
    "Asia": ["Remote — Asia", "Dubai, United Arab Emirates", "Bengaluru, India", "Mumbai, India", "Singapore", "Tokyo, Japan", "Seoul, South Korea"],
    "Europe": ["Remote — Europe", "London, United Kingdom", "Berlin, Germany", "Amsterdam, Netherlands", "Paris, France", "Dublin, Ireland", "Lisbon, Portugal"],
    "North America": ["Remote — North America", "New York, United States", "San Francisco, United States", "Toronto, Canada", "Vancouver, Canada", "Mexico City, Mexico"],
    "South America": ["Remote — South America", "São Paulo, Brazil", "Buenos Aires, Argentina", "Bogotá, Colombia", "Santiago, Chile"],
    "Oceania": ["Remote — Oceania", "Sydney, Australia", "Melbourne, Australia", "Auckland, New Zealand"],
    "Global / Remote": ["Remote", "Worldwide", "Location flexible"],
}
COUNTRY_CONTINENTS = {
    "kenya": "Africa", "uganda": "Africa", "rwanda": "Africa", "tanzania": "Africa", "ethiopia": "Africa", "nigeria": "Africa", "ghana": "Africa", "south africa": "Africa", "egypt": "Africa", "africa": "Africa",
    "india": "Asia", "singapore": "Asia", "japan": "Asia", "south korea": "Asia", "united arab emirates": "Asia", "asia": "Asia",
    "united kingdom": "Europe", "germany": "Europe", "netherlands": "Europe", "france": "Europe", "ireland": "Europe", "portugal": "Europe", "europe": "Europe", "emea": "Europe",
    "united states": "North America", "canada": "North America", "mexico": "North America", "north america": "North America",
    "brazil": "South America", "argentina": "South America", "colombia": "South America", "chile": "South America", "south america": "South America",
    "australia": "Oceania", "new zealand": "Oceania", "oceania": "Oceania",
}
def detect_continent(location):
    value = (location or "").lower()
    for term, continent in COUNTRY_CONTINENTS.items():
        if term in value:
            return continent
    if "remote" in value or "worldwide" in value:
        return "Global / Remote"
    return ""
