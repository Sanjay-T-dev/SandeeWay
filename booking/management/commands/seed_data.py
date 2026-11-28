"""
Fills the database with sample data so the website is not empty.

    python manage.py seed_data            # 300 places + buses, trains, flights
    python manage.py seed_data --days 5   # generate 5 days of departures

* 100 places in Tamil Nadu  -> connected by BUSES
* 100 places in India       -> connected by TRAINS
* 100 places in the world   -> connected by FLIGHTS (plus the big Indian airports)

Prices and travel times are calculated from the real distance between two places.
It is safe to run many times: records that already exist are skipped.
"""

import math
import zlib
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from booking.models import Bus, Flight, Train
from location.models import Places

# ---------------------------------------------------------------------------
# DATA: (name, latitude, longitude, short description)
# ---------------------------------------------------------------------------
TAMIL_NADU = [
    ("Chennai", 13.0827, 80.2707, "Capital city with Marina Beach and rich culture."),
    ("Coimbatore", 11.0168, 76.9558, "Industrial hub at the foot of the Western Ghats."),
    ("Madurai", 9.9252, 78.1198, "Temple city with the Meenakshi Amman Temple."),
    ("Tiruchirappalli", 10.7905, 78.7047, "Rockfort temple and the mighty Cauvery river."),
    ("Salem", 11.6643, 78.1460, "Steel city, famous for its mangoes."),
    ("Tirunelveli", 8.7139, 77.7567, "Known for sweet halwa and the Nellaiappar Temple."),
    ("Erode", 11.3410, 77.7172, "Turmeric and textile town on the Cauvery."),
    ("Vellore", 12.9165, 79.1325, "Historic fort and a famous medical centre."),
    ("Thoothukudi", 8.7642, 78.1348, "The Pearl City, a busy seaport."),
    ("Thanjavur", 10.7870, 79.1378, "Brihadeeswarar Temple, a UNESCO World Heritage Site."),
    ("Dindigul", 10.3673, 77.9803, "Famous for biryani and its hill fort."),
    ("Kanyakumari", 8.0883, 77.5385, "Southern tip of India where three seas meet."),
    ("Rameswaram", 9.2876, 79.3129, "Sacred island town with the Pamban Bridge."),
    ("Ooty", 11.4064, 76.6932, "The Queen of Hill Stations in the Nilgiris."),
    ("Kodaikanal", 10.2381, 77.4892, "Princess of Hill Stations with a star-shaped lake."),
    ("Mahabalipuram", 12.6269, 80.1927, "Rock-cut temples and the famous Shore Temple."),
    ("Kanchipuram", 12.8342, 79.7036, "City of a thousand temples and silk sarees."),
    ("Tiruvannamalai", 12.2253, 79.0747, "Arunachaleswarar Temple at the foot of a holy hill."),
    ("Kumbakonam", 10.9617, 79.3881, "Temple town known for Mahamaham and filter coffee."),
    ("Chidambaram", 11.3993, 79.6914, "Home of the Nataraja Temple."),
    ("Pudukkottai", 10.3833, 78.8001, "Historic town with rock-cut caves and Sittanavasal."),
    ("Karur", 10.9601, 78.0766, "Textile town on the banks of the Amaravathi."),
    ("Namakkal", 11.2189, 78.1677, "Famous Anjaneyar temple and rock fort."),
    ("Tiruppur", 11.1085, 77.3411, "India's knitwear capital."),
    ("Hosur", 12.7409, 77.8253, "Industrial town near Bengaluru with pleasant weather."),
    ("Nagercoil", 8.1833, 77.4119, "Gateway to Kanyakumari, surrounded by green hills."),
    ("Virudhunagar", 9.5850, 77.9570, "Trading town in southern Tamil Nadu."),
    ("Sivakasi", 9.4533, 77.7979, "Fireworks and printing capital of India."),
    ("Theni", 10.0104, 77.4768, "Green gateway to the Western Ghats."),
    ("Cuddalore", 11.7480, 79.7714, "Coastal town with the Silver Beach."),
    ("Nagapattinam", 10.7672, 79.8449, "Historic port town on the Coromandel Coast."),
    ("Karaikudi", 10.0735, 78.7790, "Heart of Chettinad with grand mansions and spicy food."),
    ("Tenkasi", 8.9594, 77.3152, "Gateway to the Courtallam waterfalls."),
    ("Courtallam", 8.9306, 77.2760, "The Spa of South India with healing waterfalls."),
    ("Valparai", 10.3270, 76.9550, "Misty tea-estate hill station in the Anamalai hills."),
    ("Yercaud", 11.7753, 78.2090, "Cool hill station in the Shevaroy hills."),
    ("Kotagiri", 11.4202, 76.8610, "Quiet hill town in the Nilgiris."),
    ("Coonoor", 11.3530, 76.7959, "Tea gardens, Sim's Park and the toy train."),
    ("Yelagiri", 12.5833, 78.6333, "Peaceful hill station with lakes and trekking."),
    ("Hogenakkal", 12.1167, 77.7833, "The Niagara of India, coracle rides on the Cauvery."),
    ("Mettur", 11.7900, 77.8000, "Home of the huge Mettur Dam."),
    ("Pollachi", 10.6609, 77.0048, "Coconut groves and many film locations."),
    ("Palani", 10.4500, 77.5167, "Famous Murugan temple on a hill."),
    ("Thiruchendur", 8.4970, 78.1230, "Shore temple of Lord Murugan by the sea."),
    ("Tiruttani", 13.1795, 79.6116, "Hill temple town dedicated to Murugan."),
    ("Srirangam", 10.8625, 78.6934, "Island temple town with Ranganathaswamy Temple."),
    ("Thiruvarur", 10.7661, 79.6344, "Temple town with a giant temple tank."),
    ("Mayiladuthurai", 11.1018, 79.6520, "Ancient temple town on the Cauvery delta."),
    ("Tharangambadi", 11.0267, 79.8547, "Old Danish colony of Tranquebar."),
    ("Velankanni", 10.6820, 79.8450, "Basilica of Our Lady of Good Health."),
    ("Arakkonam", 13.0840, 79.6720, "Railway junction town in the north."),
    ("Ranipet", 12.9224, 79.3331, "Leather industry town near Vellore."),
    ("Ambur", 12.7919, 78.7160, "Home of the famous Ambur biryani."),
    ("Vaniyambadi", 12.6800, 78.6200, "Leather town in Tirupattur district."),
    ("Krishnagiri", 12.5186, 78.2137, "Mango town with a hill fort."),
    ("Dharmapuri", 12.1211, 78.1582, "Gateway to Hogenakkal."),
    ("Perambalur", 11.2342, 78.8807, "Town with fossil sites and Ranjankudi Fort."),
    ("Ariyalur", 11.1400, 79.0750, "Cement city of Tamil Nadu."),
    ("Villupuram", 11.9401, 79.4861, "Major junction near Gingee Fort."),
    ("Gingee", 12.2530, 79.4170, "Majestic Gingee Fort, the Troy of the East."),
    ("Ramanathapuram", 9.3639, 78.8395, "Coastal district town near Rameswaram."),
    ("Paramakudi", 9.5460, 78.5910, "Town in the Vaigai river basin."),
    ("Sivaganga", 9.8433, 78.4809, "Heritage town on the edge of Chettinad."),
    ("Thiruparankundram", 9.8790, 78.0690, "Rock-cut Murugan temple near Madurai."),
    ("Rajapalayam", 9.4511, 77.5547, "Famous for Rajapalayam dogs and cotton."),
    ("Kovilpatti", 9.1717, 77.8687, "Known for kadalai mittai (peanut candy)."),
    ("Ambasamudram", 8.7080, 77.4510, "Green town on the Tamiraparani river."),
    ("Papanasam", 8.7080, 77.3700, "Waterfalls and a temple on the Tamiraparani."),
    ("Kalakkad", 8.5000, 77.5500, "Mundanthurai Tiger Reserve is nearby."),
    ("Marthandam", 8.3070, 77.2240, "Honey and banana town in Kanyakumari district."),
    ("Padmanabhapuram", 8.2500, 77.3300, "Wooden palace of the Travancore kings."),
    ("Colachel", 8.1760, 77.2560, "Historic port with a quiet beach."),
    ("Mudumalai", 11.5700, 76.5300, "National park with elephants and tigers."),
    ("Gudalur", 11.5027, 76.4920, "Tea and spice town in the Nilgiris."),
    ("Pykara", 11.4660, 76.6000, "Lake and waterfalls near Ooty."),
    ("Tirupattur", 12.4955, 78.5730, "District town close to Yelagiri."),
    ("Poompuhar", 11.1450, 79.8560, "Ancient Chola port of Kaveripoompattinam."),
    ("Swamimalai", 10.9570, 79.3300, "One of the six abodes of Lord Murugan."),
    ("Gangaikonda Cholapuram", 11.2070, 79.4490, "Great Chola capital with a majestic temple."),
    ("Darasuram", 10.9500, 79.3570, "Airavatesvara Temple, a UNESCO site."),
    ("Thirunallar", 10.9220, 79.7810, "Famous Saniswaran temple."),
    ("Pattukkottai", 10.4260, 79.3200, "Coconut-growing town in the delta."),
    ("Vedaranyam", 10.3720, 79.8500, "Coastal town known for salt pans."),
    ("Point Calimere", 10.2900, 79.8500, "Wildlife and bird sanctuary on the coast."),
    ("Avadi", 13.1067, 80.0970, "Industrial suburb of Chennai."),
    ("Tambaram", 12.9249, 80.1000, "Chennai suburb with a major railway junction."),
    ("Chengalpattu", 12.6819, 79.9888, "Historic fort town near Chennai."),
    ("Tiruvallur", 13.1431, 79.9086, "Veeraraghava Perumal Temple town."),
    ("Sriperumbudur", 12.9676, 79.9419, "Birthplace of Ramanujacharya."),
    ("Pulicat", 13.4167, 80.3167, "Lagoon with a bird sanctuary and Dutch ruins."),
    ("Attur", 11.5950, 78.6010, "Town in Salem district near the Kalrayan hills."),
    ("Rasipuram", 11.4600, 78.1800, "Textile town near Namakkal."),
    ("Gobichettipalayam", 11.4540, 77.4420, "Green town known for film locations."),
    ("Sathyamangalam", 11.5050, 77.2380, "Gateway to the tiger reserve forests."),
    ("Bhavani", 11.4450, 77.6810, "Temple town at a river confluence, famous for carpets."),
    ("Mettupalayam", 11.2990, 76.9380, "Start of the Nilgiri Mountain Railway."),
    ("Udumalaipettai", 10.5880, 77.2490, "Gateway to Amaravathi Dam and the Munnar road."),
    ("Topslip", 10.4700, 77.0200, "Anamalai Tiger Reserve forest camp."),
    ("Kolli Hills", 11.2500, 78.3400, "Cool hills reached by 70 hairpin bends."),
    ("Javadi Hills", 12.5750, 78.9200, "Quiet forest hills near Tiruvannamalai."),
]

INDIA = [
    ("Delhi", 28.6139, 77.2090, "The capital: Red Fort, India Gate and street food."),
    ("Mumbai", 19.0760, 72.8777, "Marine Drive, Bollywood and the Gateway of India."),
    ("Kolkata", 22.5726, 88.3639, "City of Joy with grand colonial buildings and sweets."),
    ("Bengaluru", 12.9716, 77.5946, "Garden city and the technology capital of India."),
    ("Hyderabad", 17.3850, 78.4867, "Charminar, Golconda Fort and world-famous biryani."),
    ("Pune", 18.5204, 73.8567, "Cultural capital of Maharashtra with forts and cafes."),
    ("Ahmedabad", 23.0225, 72.5714, "Heritage city on the Sabarmati with Gandhi Ashram."),
    ("Jaipur", 26.9124, 75.7873, "The Pink City: palaces, forts and colourful bazaars."),
    ("Lucknow", 26.8467, 80.9462, "City of Nawabs known for kebabs and Awadhi culture."),
    ("Nagpur", 21.1458, 79.0882, "Orange city at the geographic centre of India."),
    ("Indore", 22.7196, 75.8577, "Cleanest city, a paradise for street food lovers."),
    ("Bhopal", 23.2599, 77.4126, "City of lakes with beautiful mosques and museums."),
    ("Patna", 25.5941, 85.1376, "Ancient Pataliputra on the banks of the Ganga."),
    ("Varanasi", 25.3176, 82.9739, "One of the oldest living cities, famous for Ganga aarti."),
    ("Agra", 27.1767, 78.0081, "Home of the Taj Mahal, a wonder of the world."),
    ("Amritsar", 31.6340, 74.8723, "The Golden Temple and the Wagah Border ceremony."),
    ("Chandigarh", 30.7333, 76.7794, "Planned city with the Rock Garden and Sukhna Lake."),
    ("Dehradun", 30.3165, 78.0322, "Valley city and gateway to the Himalayas."),
    ("Haridwar", 29.9457, 78.1642, "Holy city where the Ganga leaves the mountains."),
    ("Rishikesh", 30.0869, 78.2676, "Yoga capital of the world with river rafting."),
    ("Shimla", 31.1048, 77.1734, "Colonial-era hill station with a charming Mall Road."),
    ("Manali", 32.2396, 77.1887, "Snow peaks, adventure sports and the Rohtang Pass."),
    ("Leh Ladakh", 34.1526, 77.5771, "High-altitude desert with monasteries and mountain roads."),
    ("Srinagar", 34.0837, 74.7973, "Dal Lake houseboats and Mughal gardens."),
    ("Jammu", 32.7266, 74.8570, "City of temples and gateway to Vaishno Devi."),
    ("Udaipur", 24.5854, 73.7125, "The City of Lakes, with palaces on the water."),
    ("Jodhpur", 26.2389, 73.0243, "The Blue City beneath the mighty Mehrangarh Fort."),
    ("Jaisalmer", 26.9157, 70.9083, "Golden fort city in the Thar Desert."),
    ("Pushkar", 26.4900, 74.5500, "Sacred lake town famous for its camel fair."),
    ("Mount Abu", 24.5926, 72.7156, "Rajasthan's only hill station with Dilwara Temples."),
    ("Goa", 15.2993, 74.1240, "Golden beaches, Portuguese-era churches and a relaxed vibe."),
    ("Hampi", 15.3350, 76.4600, "Ruins of the Vijayanagara Empire among giant boulders."),
    ("Mysuru", 12.2958, 76.6394, "The royal city, known for its palace and Dasara festival."),
    ("Mangaluru", 12.9141, 74.8560, "Coastal city with beaches, temples and seafood."),
    ("Udupi", 13.3409, 74.7421, "Krishna Temple town and home of the Udupi cuisine."),
    ("Coorg", 12.4244, 75.7382, "Coffee plantations and misty hills in Karnataka."),
    ("Chikmagalur", 13.3161, 75.7720, "Coffee land with Mullayanagiri, the highest peak."),
    ("Gokarna", 14.5479, 74.3188, "Quiet temple town with beautiful beaches."),
    ("Belagavi", 15.8497, 74.4977, "Fort city on the Karnataka-Maharashtra border."),
    ("Kochi", 9.9312, 76.2673, "Backwaters, Chinese fishing nets and spice markets."),
    ("Thiruvananthapuram", 8.5241, 76.9366, "Capital of Kerala with Padmanabhaswamy Temple."),
    ("Kozhikode", 11.2588, 75.7804, "Historic spice port famous for its biryani and halwa."),
    ("Munnar", 10.0889, 77.0595, "Rolling tea plantations and misty hills in the Western Ghats."),
    ("Alleppey", 9.4981, 76.3388, "Houseboat cruises through the Kerala backwaters."),
    ("Thekkady", 9.6000, 77.1600, "Periyar wildlife sanctuary and spice gardens."),
    ("Wayanad", 11.6854, 76.1320, "Green hills, waterfalls and ancient caves."),
    ("Varkala", 8.7379, 76.7163, "Cliff-side beach with a relaxed vibe."),
    ("Kovalam", 8.4004, 76.9787, "Crescent beaches and a landmark lighthouse."),
    ("Thrissur", 10.5276, 76.2144, "Cultural capital of Kerala, famous for Thrissur Pooram."),
    ("Kannur", 11.8745, 75.3704, "Theyyam rituals, forts and untouched beaches."),
    ("Visakhapatnam", 17.6868, 83.2185, "Beach city with submarine museum and Araku hills."),
    ("Vijayawada", 16.5062, 80.6480, "River city with the Kanaka Durga Temple."),
    ("Tirupati", 13.6288, 79.4192, "Home of the Tirumala Venkateswara Temple."),
    ("Araku Valley", 18.3273, 82.8775, "Coffee-growing hill valley with scenic train ride."),
    ("Bhubaneswar", 20.2961, 85.8245, "Temple city of Odisha with ancient shrines."),
    ("Puri", 19.8135, 85.8312, "Jagannath Temple and the Rath Yatra festival."),
    ("Konark", 19.8876, 86.0945, "The famous Sun Temple chariot, a UNESCO site."),
    ("Ranchi", 23.3441, 85.3096, "City of waterfalls on the Chota Nagpur plateau."),
    ("Raipur", 21.2514, 81.6296, "Capital of Chhattisgarh with lakes and temples."),
    ("Guwahati", 26.1445, 91.7362, "Gateway to the North East on the Brahmaputra."),
    ("Shillong", 25.5788, 91.8933, "Scotland of the East with waterfalls and pine hills."),
    ("Kaziranga", 26.5775, 93.1711, "One-horned rhino national park."),
    ("Gangtok", 27.3389, 88.6065, "Himalayan capital of Sikkim with monasteries."),
    ("Darjeeling", 27.0410, 88.2663, "Tea estates and sunrise over Kanchenjunga."),
    ("Siliguri", 26.7271, 88.3953, "Gateway to Darjeeling, Sikkim and the North East."),
    ("Imphal", 24.8170, 93.9368, "Capital of Manipur, home of Loktak Lake."),
    ("Aizawl", 23.7271, 92.7176, "Hill capital of Mizoram with stunning views."),
    ("Kohima", 25.6751, 94.1086, "Nagaland capital known for the Hornbill Festival."),
    ("Agartala", 23.8315, 91.2868, "Capital of Tripura with Ujjayanta Palace."),
    ("Port Blair", 11.6234, 92.7265, "Gateway to the Andaman Islands and Cellular Jail."),
    ("Havelock Island", 11.9700, 92.9900, "Radhanagar Beach and clear-water diving."),
    ("Pondicherry", 11.9416, 79.8083, "French-colonial streets, cafes and a calm seafront."),
    ("Mahabaleshwar", 17.9237, 73.6586, "Strawberry farms and viewpoints in the Sahyadris."),
    ("Lonavala", 18.7546, 73.4062, "Monsoon getaway with lakes and caves."),
    ("Nashik", 19.9975, 73.7898, "Wine capital and holy city on the Godavari."),
    ("Aurangabad", 19.8762, 75.3433, "Gateway to Ajanta and Ellora caves."),
    ("Ellora", 20.0258, 75.1780, "Rock-cut cave temples, a UNESCO World Heritage Site."),
    ("Shirdi", 19.7645, 74.4770, "Home of the Sai Baba Temple."),
    ("Kolhapur", 16.7050, 74.2433, "Mahalaxmi Temple and spicy Kolhapuri food."),
    ("Surat", 21.1702, 72.8311, "Diamond and textile hub with great street food."),
    ("Vadodara", 22.3072, 73.1812, "Laxmi Vilas Palace and royal heritage."),
    ("Rajkot", 22.3039, 70.8022, "Gandhi's childhood city in Saurashtra."),
    ("Dwarka", 22.2394, 68.9678, "Ancient holy city of Lord Krishna on the coast."),
    ("Somnath", 20.8880, 70.4010, "First of the twelve Jyotirlinga temples by the sea."),
    ("Diu", 20.7144, 70.9874, "Island town with Portuguese forts and beaches."),
    ("Bhuj", 23.2420, 69.6669, "Gateway to the white Rann of Kutch."),
    ("Khajuraho", 24.8318, 79.9199, "Intricately carved temples, a UNESCO site."),
    ("Gwalior", 26.2183, 78.1828, "Mighty hill fort and royal palaces."),
    ("Ujjain", 23.1765, 75.7885, "Mahakaleshwar Temple on the Shipra river."),
    ("Orchha", 25.3519, 78.6400, "Medieval temples and palaces on the Betwa river."),
    ("Mathura", 27.4924, 77.6737, "Birthplace of Lord Krishna."),
    ("Prayagraj", 25.4358, 81.8463, "Sangam of three rivers and the Kumbh Mela."),
    ("Ayodhya", 26.7922, 82.1998, "Sacred city on the Sarayu river with Ram Mandir."),
    ("Bodh Gaya", 24.6961, 84.9869, "Where Buddha attained enlightenment."),
    ("Jim Corbett", 29.5300, 78.7747, "India's oldest national park, famous for tigers."),
    ("Nainital", 29.3803, 79.4636, "Lake town in the Kumaon hills."),
    ("Mussoorie", 30.4598, 78.0644, "Queen of the Hills with Kempty Falls."),
    ("Kedarnath", 30.7346, 79.0669, "High Himalayan Shiva temple and pilgrimage."),
    ("Dharamshala", 32.2190, 76.3234, "Home of the Dalai Lama with Dhauladhar views."),
    ("Warangal", 17.9689, 79.5941, "Kakatiya fort and the Thousand Pillar Temple."),
]

# (name, country, latitude, longitude, short description)
WORLD = [
    ("Paris", "France", 48.8566, 2.3522, "The city of lights, romance, and amazing food."),
    ("London", "United Kingdom", 51.5074, -0.1278, "Big Ben, royal palaces, museums and lively markets."),
    ("New York", "USA", 40.7128, -74.0060, "The bustling heart of America, filled with life and excitement."),
    ("Los Angeles", "USA", 34.0522, -118.2437, "Hollywood, beaches and year-round sunshine."),
    ("San Francisco", "USA", 37.7749, -122.4194, "Golden Gate Bridge and steep hills by the bay."),
    ("Las Vegas", "USA", 36.1699, -115.1398, "Bright lights, shows and desert adventures."),
    ("Miami", "USA", 25.7617, -80.1918, "Art deco beaches and a vibrant nightlife."),
    ("Chicago", "USA", 41.8781, -87.6298, "Skyscrapers, deep-dish pizza and lake views."),
    ("Washington DC", "USA", 38.9072, -77.0369, "Monuments, museums and the White House."),
    ("Honolulu", "USA", 21.3069, -157.8583, "Waikiki beach and volcanic Hawaiian scenery."),
    ("Toronto", "Canada", 43.6532, -79.3832, "CN Tower and a short ride to Niagara Falls."),
    ("Vancouver", "Canada", 49.2827, -123.1207, "Mountains, ocean and a laid-back city life."),
    ("Mexico City", "Mexico", 19.4326, -99.1332, "Aztec history, murals and incredible street food."),
    ("Cancun", "Mexico", 21.1619, -86.8515, "Turquoise Caribbean beaches and Mayan ruins."),
    ("Rio de Janeiro", "Brazil", -22.9068, -43.1729, "Christ the Redeemer, Copacabana and carnival."),
    ("Buenos Aires", "Argentina", -34.6037, -58.3816, "Tango, steak and elegant European-style streets."),
    ("Lima", "Peru", -12.0464, -77.0428, "Coastal capital and the food capital of South America."),
    ("Cusco", "Peru", -13.5320, -71.9675, "Gateway to Machu Picchu in the Andes."),
    ("Santiago", "Chile", -33.4489, -70.6693, "Andes views and nearby vineyards."),
    ("Bogota", "Colombia", 4.7110, -74.0721, "High-altitude capital with colourful street art."),
    ("Dubai", "UAE", 25.2048, 55.2708, "Skyscrapers, desert safaris and world-class shopping."),
    ("Abu Dhabi", "UAE", 24.4539, 54.3773, "Sheikh Zayed Grand Mosque and Yas Island."),
    ("Doha", "Qatar", 25.2854, 51.5310, "Modern skyline and the Museum of Islamic Art."),
    ("Muscat", "Oman", 23.5880, 58.3829, "Coastal mountains, souks and a grand mosque."),
    ("Istanbul", "Turkey", 41.0082, 28.9784, "Where Europe meets Asia: mosques, bazaars and the Bosphorus."),
    ("Cairo", "Egypt", 30.0444, 31.2357, "Gateway to the Pyramids of Giza."),
    ("Marrakech", "Morocco", 31.6295, -7.9811, "Colourful souks and the Jemaa el-Fnaa square."),
    ("Cape Town", "South Africa", -33.9249, 18.4241, "Table Mountain, vineyards and dramatic coastal drives."),
    ("Johannesburg", "South Africa", -26.2041, 28.0473, "Gateway to safaris and Apartheid-era history."),
    ("Nairobi", "Kenya", -1.2921, 36.8219, "The safari capital with a national park in the city."),
    ("Zanzibar", "Tanzania", -6.1659, 39.2026, "Spice island with white sand beaches."),
    ("Mauritius", "Mauritius", -20.1609, 57.5012, "Lagoons, waterfalls and luxury beach resorts."),
    ("Seychelles", "Seychelles", -4.6191, 55.4513, "Granite boulders and unspoiled beaches."),
    ("Maldives", "Maldives", 4.1755, 73.5093, "Overwater villas and turquoise lagoons."),
    ("Colombo", "Sri Lanka", 6.9271, 79.8612, "Colonial buildings, beaches and tasty seafood."),
    ("Kathmandu", "Nepal", 27.7172, 85.3240, "Ancient temples and the gateway to Everest."),
    ("Thimphu", "Bhutan", 27.4728, 89.6390, "Peaceful Himalayan capital of the Land of Happiness."),
    ("Dhaka", "Bangladesh", 23.8103, 90.4125, "Riverside city with rich history and rickshaw art."),
    ("Singapore", "Singapore", 1.3521, 103.8198, "A clean, modern city-state with Gardens by the Bay."),
    ("Kuala Lumpur", "Malaysia", 3.1390, 101.6869, "Petronas Towers and multicultural street food."),
    ("Bangkok", "Thailand", 13.7563, 100.5018, "Golden temples, floating markets and amazing street food."),
    ("Phuket", "Thailand", 7.8804, 98.3923, "Beaches, island hopping and lively nights."),
    ("Bali", "Indonesia", -8.4095, 115.1889, "Sun, beaches, temples, and tranquil vibes await you."),
    ("Jakarta", "Indonesia", -6.2088, 106.8456, "Busy capital with colonial old town and markets."),
    ("Hanoi", "Vietnam", 21.0285, 105.8542, "Old Quarter streets and the gateway to Ha Long Bay."),
    ("Ho Chi Minh City", "Vietnam", 10.8231, 106.6297, "Motorbikes, markets and French colonial landmarks."),
    ("Siem Reap", "Cambodia", 13.3633, 103.8564, "Home of the magnificent Angkor Wat."),
    ("Manila", "Philippines", 14.5995, 120.9842, "Historic Intramuros and gateway to island paradises."),
    ("Tokyo", "Japan", 35.6762, 139.6503, "Neon lights, ancient temples, sushi and bullet trains."),
    ("Osaka", "Japan", 34.6937, 135.5023, "Street food capital with a famous castle."),
    ("Frankfurt", "Germany", 50.1109, 8.6821, "Skyline of Europe's financial hub and old town squares."),
    ("Seoul", "South Korea", 37.5665, 126.9780, "K-culture, palaces and mountain-side temples."),
    ("Beijing", "China", 39.9042, 116.4074, "Forbidden City and a walk on the Great Wall."),
    ("Shanghai", "China", 31.2304, 121.4737, "Futuristic skyline above the Bund waterfront."),
    ("Hong Kong", "China", 22.3193, 114.1694, "Harbour skyline, dim sum and the Peak Tram."),
    ("Taipei", "Taiwan", 25.0330, 121.5654, "Night markets, hot springs and Taipei 101."),
    ("Sydney", "Australia", -33.8688, 151.2093, "The Opera House, harbour views and golden beaches."),
    ("Melbourne", "Australia", -37.8136, 144.9631, "Coffee culture, laneway art and sports."),
    ("Brisbane", "Australia", -27.4698, 153.0251, "Sunny river city near the Gold Coast."),
    ("Perth", "Australia", -31.9505, 115.8605, "Sunny city on the Swan River with white beaches."),
    ("Auckland", "New Zealand", -36.8485, 174.7633, "City of sails with volcanic islands."),
    ("Queenstown", "New Zealand", -45.0312, 168.6626, "Adventure capital beside Lake Wakatipu."),
    ("Fiji", "Fiji", -17.8000, 177.4167, "Coral islands and warm island hospitality."),
    ("Rome", "Italy", 41.9028, 12.4964, "The Colosseum, the Vatican and endless history."),
    ("Milan", "Italy", 45.4642, 9.1900, "Fashion capital with a magnificent Duomo."),
    ("Venice", "Italy", 45.4408, 12.3155, "Canals, gondolas and Renaissance palaces."),
    ("Florence", "Italy", 43.7696, 11.2558, "Cradle of the Renaissance, art and architecture."),
    ("Barcelona", "Spain", 41.3851, 2.1734, "Gaudi's masterpieces and Mediterranean beaches."),
    ("Madrid", "Spain", 40.4168, -3.7038, "Grand royal palaces, museums and late dinners."),
    ("Lisbon", "Portugal", 38.7223, -9.1393, "Hilltop views, yellow trams and custard tarts."),
    ("Amsterdam", "Netherlands", 52.3676, 4.9041, "Canals, bicycles and the Van Gogh Museum."),
    ("Berlin", "Germany", 52.5200, 13.4050, "History, street art and a famous nightlife."),
    ("Munich", "Germany", 48.1351, 11.5820, "Bavarian culture, beer gardens and nearby Alps."),
    ("Vienna", "Austria", 48.2082, 16.3738, "Imperial palaces, classical music and coffee houses."),
    ("Prague", "Czech Republic", 50.0755, 14.4378, "Fairy-tale old town and a hilltop castle."),
    ("Budapest", "Hungary", 47.4979, 19.0402, "Thermal baths and a stunning Danube skyline."),
    ("Zurich", "Switzerland", 47.3769, 8.5417, "Lake city with a charming old town and chocolate."),
    ("Interlaken", "Switzerland", 46.6863, 7.8632, "Alpine lakes and snowy peaks between two lakes."),
    ("Athens", "Greece", 37.9838, 23.7275, "The Acropolis and the birthplace of democracy."),
    ("Santorini", "Greece", 36.3932, 25.4615, "White-washed houses and blue domes above the Aegean."),
    ("Reykjavik", "Iceland", 64.1466, -21.9426, "Northern lights, geysers and hot springs."),
    ("Copenhagen", "Denmark", 55.6761, 12.5683, "Colourful harbour, design and cycling culture."),
    ("Stockholm", "Sweden", 59.3293, 18.0686, "Island city with a medieval old town."),
    ("Oslo", "Norway", 59.9139, 10.7522, "Fjords, modern architecture and Viking history."),
    ("Helsinki", "Finland", 60.1699, 24.9384, "Design capital with saunas and sea fortresses."),
    ("Dublin", "Ireland", 53.3498, -6.2603, "Friendly pubs, literature and Georgian streets."),
    ("Edinburgh", "United Kingdom", 55.9533, -3.1883, "Castle on a volcanic rock and a festival city."),
    ("Moscow", "Russia", 55.7558, 37.6173, "Red Square, onion domes and grand metro stations."),
    ("Saint Petersburg", "Russia", 59.9311, 30.3609, "Imperial palaces, canals and white nights."),
    ("Warsaw", "Poland", 52.2297, 21.0122, "Rebuilt old town and a resilient history."),
    ("Dubrovnik", "Croatia", 42.6507, 18.0944, "Walled city on the Adriatic, the Pearl of the sea."),
    ("Tbilisi", "Georgia", 41.7151, 44.8271, "Sulphur baths, wine and hillside old town."),
    ("Baku", "Azerbaijan", 40.4093, 49.8671, "Flame Towers and a walled old city on the Caspian."),
    ("Tashkent", "Uzbekistan", 41.2995, 69.2401, "Silk Road capital with beautiful mosaics."),
    ("Almaty", "Kazakhstan", 43.2220, 76.8512, "Snow-capped mountains right next to the city."),
    ("Brussels", "Belgium", 50.8503, 4.3517, "Grand Place, chocolate, waffles and EU capital."),
    ("Geneva", "Switzerland", 46.2044, 6.1432, "Lake Geneva, the Jet d'Eau and diplomacy."),
    ("Nice", "France", 43.7102, 7.2620, "Promenade des Anglais on the French Riviera."),
    ("Amman", "Jordan", 31.9454, 35.9284, "Roman ruins and gateway to Petra."),
    ("Riyadh", "Saudi Arabia", 24.7136, 46.6753, "Modern skyline and desert heritage sites."),
]

FEATURED = {"Paris", "Bali", "New York", "Thanjavur", "Goa", "Munnar"}  # shown on the home page

# The hub cities every other city is linked to (like the main bus stands / stations / airports)
BUS_HUBS = ["Chennai", "Coimbatore", "Madurai", "Tiruchirappalli"]
TRAIN_HUBS = ["Delhi", "Mumbai", "Kolkata", "Chennai", "Bengaluru", "Hyderabad", "Ahmedabad", "Lucknow"]
FLIGHT_HUBS = [
    "Delhi", "Mumbai", "Chennai", "Dubai", "Doha", "Singapore", "Bangkok",
    "London", "Paris", "Istanbul", "New York", "Tokyo", "Sydney",
]
# Indian cities that also get flights (together with the 100 world places)
INDIAN_AIRPORTS = [
    "Delhi", "Mumbai", "Chennai", "Bengaluru", "Hyderabad", "Kolkata", "Kochi",
    "Goa", "Coimbatore", "Madurai", "Tiruchirappalli", "Thiruvananthapuram",
]

BUS_NAMES = ["TNSTC", "SETC Express", "KPN Travels", "Parveen Travels", "SRS Travels",
             "Orange Tours", "National Travels", "Kallada Express"]
TRAIN_KINDS = ["Express", "Superfast", "Mail", "Intercity"]
DOMESTIC_AIRLINES = [("IndiGo", "6E"), ("Air India", "AI"), ("Akasa Air", "QP"), ("SpiceJet", "SG")]
INTERNATIONAL_AIRLINES = [
    ("Emirates", "EK"), ("Qatar Airways", "QR"), ("Singapore Airlines", "SQ"),
    ("Lufthansa", "LH"), ("British Airways", "BA"), ("Thai Airways", "TG"),
    ("Etihad Airways", "EY"), ("Turkish Airlines", "TK"), ("Air France", "AF"),
    ("Air India", "AI"),
]


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def distance_km(a, b):
    """Straight-line distance between two (lat, lng) points (haversine formula)."""
    lat1, lng1, lat2, lng2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    )
    return 2 * 6371 * math.asin(math.sqrt(h))


def build_routes(coords, hubs, neighbours=2, hub_links=2):
    """
    Decide which cities are connected:
      * every city -> its nearest `neighbours` cities
      * every city -> its nearest `hub_links` hubs
      * every hub  -> every other hub
    Returns a sorted list of directed (source, destination) pairs (both directions).
    """
    hub_set = set(hubs)
    pairs = set()

    def link(a, b):
        if a != b:
            pairs.add(tuple(sorted((a, b))))

    for name in coords:
        others = sorted(
            (other for other in coords if other != name),
            key=lambda other: distance_km(coords[name], coords[other]),
        )
        for other in others[:neighbours]:
            link(name, other)
        for hub in [other for other in others if other in hub_set][:hub_links]:
            link(name, hub)
    for a in hubs:
        for b in hubs:
            link(a, b)

    routes = []
    for a, b in sorted(pairs):
        routes.append((a, b))
        routes.append((b, a))
    return routes


def route_code(src, dst):
    """A stable number for a route (same every run, unlike Python's hash())."""
    return zlib.crc32(f"{src}>{dst}".encode("utf-8"))


def schedule(today, code, day, km, speed_kmh, extra_hours=0.0):
    hour = 5 + code % 19  # leaves between 05:00 and 23:xx
    minute = (code // 19 % 4) * 15
    departure = today + timedelta(days=day, hours=hour, minutes=minute)
    travel_minutes = int((km / speed_kmh + extra_hours) * 60)
    return departure, departure + timedelta(minutes=max(travel_minutes, 30))


def round_to(value, step):
    return float(round(value / step) * step)


class Command(BaseCommand):
    help = "Create 300 places and the buses, trains and flights between them."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days", type=int, default=3,
            help="how many days of departures to create (default 3)",
        )

    def handle(self, *args, **options):
        days = max(1, options["days"])
        # start of today: keeps the generated times stable, so re-running never duplicates
        today = timezone.localtime(timezone.now()).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        self.make_places()
        buses = self.make_buses(today, days)
        trains = self.make_trains(today, days)
        flights = self.make_flights(today, days)

        self.stdout.write(
            self.style.SUCCESS(
                f"Sample data ready: {Places.objects.count()} places, "
                f"{Bus.objects.count()} buses, {Train.objects.count()} trains, "
                f"{Flight.objects.count()} flights. "
                f"(added now: {buses} buses, {trains} trains, {flights} flights)"
            )
        )

    # -- places ------------------------------------------------------------
    def make_places(self):
        rows = [(n, "India", la, lo, d) for n, la, lo, d in TAMIL_NADU]
        rows += [(n, "India", la, lo, d) for n, la, lo, d in INDIA]
        rows += list(WORLD)

        existing = set(Places.objects.values_list("name", flat=True))
        new = [
            Places(
                name=name, country=country, latitude=lat, longitude=lng,
                description=description, featured=name in FEATURED,
            )
            for name, country, lat, lng, description in rows
            if name not in existing
        ]
        Places.objects.bulk_create(new)

    # -- buses: 100 places in Tamil Nadu ----------------------------------
    def make_buses(self, today, days):
        coords = {n: (la, lo) for n, la, lo, _ in TAMIL_NADU}
        existing = set(Bus.objects.values_list("source", "destination", "departure_time"))
        new = []
        for src, dst in build_routes(coords, BUS_HUBS, neighbours=3, hub_links=2):
            road_km = distance_km(coords[src], coords[dst]) * 1.25
            code = route_code(src, dst)
            for day in range(1, days + 1):
                departure, arrival = schedule(today, code, day, road_km, 45, 0.3)
                if (src, dst, departure) in existing:
                    continue
                new.append(
                    Bus(
                        bus_number=f"TN{code % 90 + 10}N{code % 9000 + 1000}",
                        name=BUS_NAMES[(code + day) % len(BUS_NAMES)],
                        bus_type="AC" if (code + day) % 2 == 0 else "Non Ac",
                        seat_type="SL" if (code // 7 + day) % 2 else "SE",
                        source=src, destination=dst,
                        departure_time=departure, arrival_time=arrival,
                        price=round_to(60 + road_km * 1.8 + (day - 1) * 10, 10),
                    )
                )
        Bus.objects.bulk_create(new, batch_size=500)
        return len(new)

    # -- trains: 100 places in India --------------------------------------
    def make_trains(self, today, days):
        coords = {n: (la, lo) for n, la, lo, _ in INDIA}
        for name, lat, lng, _ in TAMIL_NADU:  # the big Tamil Nadu stations
            if name in ("Chennai", "Coimbatore", "Madurai", "Tiruchirappalli"):
                coords[name] = (lat, lng)

        existing = set(Train.objects.values_list("source", "destination", "departure_time"))
        new = []
        for src, dst in build_routes(coords, TRAIN_HUBS, neighbours=2, hub_links=2):
            rail_km = distance_km(coords[src], coords[dst]) * 1.2
            code = route_code(src, dst)
            for day in range(1, days + 1):
                departure, arrival = schedule(today, code, day, rail_km, 55, 0.5)
                if (src, dst, departure) in existing:
                    continue
                new.append(
                    Train(
                        engine_number=str(code % 90000 + 10000),
                        name=f"{dst} {TRAIN_KINDS[(code + day) % len(TRAIN_KINDS)]}",
                        train_type="AC" if (code + day) % 2 else "Non Ac",
                        seat_type=["SL", "G", "SC", "FC"][(code + day) % 4],
                        source=src, destination=dst,
                        departure_time=departure, arrival_time=arrival,
                        price=round_to(80 + rail_km * 0.9 + (day - 1) * 15, 10),
                    )
                )
        Train.objects.bulk_create(new, batch_size=500)
        return len(new)

    # -- flights: 100 places in the world + big Indian airports ----------
    def make_flights(self, today, days):
        all_places = {n: (la, lo) for n, la, lo, _ in TAMIL_NADU + INDIA}
        coords = {n: (la, lo) for n, _, la, lo, _ in WORLD}
        for name in INDIAN_AIRPORTS:
            coords[name] = all_places[name]
        indian = set(all_places)

        existing = set(Flight.objects.values_list("source", "destination", "departure_time"))
        new = []
        for src, dst in build_routes(coords, FLIGHT_HUBS, neighbours=2, hub_links=2):
            km = distance_km(coords[src], coords[dst])
            code = route_code(src, dst)
            airlines = DOMESTIC_AIRLINES if (src in indian and dst in indian) else INTERNATIONAL_AIRLINES
            for day in range(1, days + 1):
                departure, arrival = schedule(today, code, day, km, 800, 0.75)
                if (src, dst, departure) in existing:
                    continue
                airline, prefix = airlines[(code + day) % len(airlines)]
                new.append(
                    Flight(
                        flight_number=f"{prefix}{code % 900 + 100}",
                        airline=airline,
                        class_type="B" if (code + day) % 5 == 0 else "E",
                        source=src, destination=dst,
                        departure_time=departure, arrival_time=arrival,
                        price=round_to(2200 + km * 5.2 + (day - 1) * 100 + (code % 7) * 50, 100),
                    )
                )
        Flight.objects.bulk_create(new, batch_size=500)
        return len(new)
