"""
Verified emergency contacts and places for the Services pages.

Every entry carries its source and the date it was checked (2026-11-30). Phone numbers change,
so the site tells users to confirm. Entries marked 'secondary' come from third-party guides.
Facilities without coordinates get them from `import_osm_facilities` (it matches by name).
"""
import datetime

from .models import Facility, Hotline, OtherService

CHECKED = datetime.date(2026, 11, 30)
WIKI911 = 'https://en.wikipedia.org/wiki/911_(Philippines)'
PRIMER = 'https://primer.com.ph/tips-guides/?p=9082'
GUIDE = 'https://3d-universal.com/en/blogs/emergency-medical-services-in-cebu-what-to-do-and-where-to-go.html'

# name, number, other_numbers, scope, category, description, available, reliability, source_url, source_note, order
HOTLINES = [
    ('National Emergency Hotline', '911', '', 'national', 'emergency',
     'Police, fire and medical emergencies anywhere in the Philippines. Say your city, barangay and a nearby landmark.',
     '24/7', 'official', WIKI911,
     "Cebu City scrapped its own local 911 in 2026, so calls go through the national 911 (Philstar, 28 Aug 2026). Calls may be routed via Manila first; stay on the line.", 1),
    ('Philippine Red Cross', '143', '', 'national', 'emergency',
     'First aid, ambulance support, blood services and disaster response.', '', 'official', WIKI911,
     'Listed on the 911 reference page; also in the 2023 hotline guide.', 2),
    ('Philippine Coast Guard, District Central Visayas (Cebu)', '(032) 402-0489', '0966-780-5606', 'cebu', 'disaster',
     'Sea rescue and maritime emergencies. Office at Pier 3, Arellano Boulevard, Cebu City.', '', 'official',
     'https://sites.google.com/coastguard.gov.ph/cgdcvportal/', "Office of the Commander, CGDCV. The page lists no separate emergency line.", 1),
    ('Cebu City Government hotlines', '266 6317', '0932 537 7770, 0917 839 9896', 'cebu', 'gov',
     "City hotlines printed on Cebu City posters in 2026. The report doesn't say which agency each number reaches, so ask for the right office.", '',
     'secondary', 'https://www.philstar.com/cebu-news/2026/08/28/2552369/cebu-city-scraps-local-911',
     'Philstar, 28 Aug 2026', 2),
    ('Cebu City Disaster Risk Reduction Management Office (CDRRMO)', '(032) 253-9123', '', 'cebu', 'disaster',
     'Disaster response and rescue in Cebu City.', '', 'secondary', GUIDE, 'Third-party guide, updated July 2026', 3),
    ('Emergency Rescue Unit Foundation (ERUF)', '(032) 233-9300', '', 'cebu', 'disaster',
     'Volunteer rescue and ambulance service in Cebu.', '', 'secondary', GUIDE, 'Third-party guide, updated July 2026', 4),
    ('Bureau of Fire Protection (also emergency medical)', '(032) 254-1461', '', 'cebu', 'emergency',
     'Fire emergencies in Cebu City. For a fire, call 911 first.', '', 'secondary', GUIDE, 'Third-party guide, updated July 2026', 3),
    ('Lifeline private ambulance', '(032) 233-5555', '', 'cebu', 'health',
     'Private ambulance service in Cebu. Charges may apply.', '', 'secondary', GUIDE, 'Third-party guide, updated July 2026', 1),
    ('NCMH Crisis Hotline (mental health)', '0917-899-8727', '989-8727', 'national', 'health',
     'Free, confidential emotional support for anyone in distress, including thoughts of suicide or self-harm.', '24/7', 'secondary', PRIMER,
     'Hotline guide dated May 2023; the service is described as 24/7 by findahelpline.com', 2),
    ('DOT Tourist Assistance Call Center', '151-8687', '+63 995 835 5155', 'national', 'tourist',
     'Help for local and foreign tourists. The 151-TOUR line works only for Smart and PLDT users; use the mobile number otherwise.', '24/7',
     'secondary', 'https://mirror.pia.gov.ph/news/2023/10/03/dot-launches-247-tourist-assistance-call-center', 'PIA news item, Oct 2023', 1),
    ('PNP text hotline', '2920', '', 'national', 'emergency',
     'Text "PNP" followed by your message to 2920 to reach the Philippine National Police.', '', 'secondary', PRIMER, 'Hotline guide dated May 2023', 4),
    ('NDRRMC Operations Center', '(02) 8911-1406', '(02) 8912-2665, (02) 8912-5668', 'national', 'disaster',
     'National disaster risk reduction and management council (Manila). Typhoon, earthquake and flood information.', '24/7', 'secondary', PRIMER,
     'Hotline guide dated May 2023', 2),
    ('National Complaint Hotline', '8888', '', 'national', 'gov',
     'Complaints about government services. Not an emergency line.', '', 'official', WIKI911, 'Listed on the 911 reference page', 1),
]

# name, category, address, city, lat, lon, phone, other_phones, hours, open_24h, has_er, website, description, source_url
CF = 'https://chonghua.com.ph/contact/'
PSH = 'https://www.clinicfinderph.com/blog/perpetual-succour-hospital-cebu-guide'
CDUH = 'https://www.clinicfinderph.com/blog/cebu-doctors-university-hospital-guide'
CEBUDEST = 'https://cebudestinations.com/guide/cebu-pier-port-guide-pier-14'
SBT = 'https://en.wikipedia.org/wiki/Cebu_South_Bus_Terminal'
NBT = 'https://en.wikipedia.org/wiki/Cebu_North_Bus_Terminal'
MCIA = 'https://en.wikipedia.org/wiki/Mactan%E2%80%93Cebu_International_Airport'

FACILITIES = [
    ('Vicente Sotto Memorial Medical Center', 'hospital', 'B. Rodriguez St., Sambag II', 'Cebu City', 10.30807, 123.89129,
     '', '', '24-hour emergency room (per third-party guide)', True, True, '',
     'Government tertiary hospital and teaching center. No phone number could be verified; use 911 or go to the emergency room.',
     'https://en.wikipedia.org/wiki/Vicente_Sotto_Memorial_Medical_Center'),
    ("Cebu Doctors' University Hospital", 'hospital', 'Osmeña Blvd., Capitol Site', 'Cebu City', 10.31449, 123.89196,
     '(032) 255-5555', '(032) 253-7511 to 12 (CebuDoc Group)', '24-hour emergency and trauma (per third-party guide)', True, True,
     'https://cebudocgroup.com.ph', 'Private tertiary hospital. Ask the main line for the Emergency Room.', CDUH),
    ('Chong Hua Hospital (Fuente Osmeña)', 'hospital', 'Don Mariano Cui St. corner J. Llorente St., Capitol Site', 'Cebu City', None, None,
     '(032) 255-8000', '', '24-hour emergency room (per third-party guide)', True, True, 'https://chonghua.com.ph',
     'Private tertiary hospital. The hospital site does not list a separate ER number: call the main line.', CF),
    ('Chong Hua Hospital (Mandaue)', 'hospital', "Mantawi Int'l Drive, City South Economic Administrative Zone", 'Mandaue City', None, None,
     '(032) 233-8000', '', '', False, True, 'https://chonghua.com.ph', 'Mandaue campus of Chong Hua Hospital.', CF),
    ('Perpetual Succour Hospital', 'hospital', 'Gorordo Avenue, Camputhaw', 'Cebu City', None, None,
     '(032) 233-8620', 'Emergency hotline (032) 232-2461', 'Emergency room open 24/7, including holidays', True, True,
     'https://perpetualsuccourcebu.com', 'Emergency room on the ground floor, Our Lady of Chartres Building.', PSH),
    ('University of Cebu Medical Center (UCMed)', 'hospital', 'Ouano Avenue, Guizo, City South Special Economic Administrative Zone', 'Mandaue City', None, None,
     '(032) 517-0888', 'ER local 1051; ER direct lines 888-2111 (trauma), 888-2112 (pedia/adult)', '', False, True, 'https://ucmed.ph',
     'Private hospital in Mandaue. The hospital lists the same number for pediatric and adult ER, so confirm when calling.',
     'https://ucmed.ph/contact-us/'),
    ('Philippine Coast Guard District Central Visayas', 'rescue', 'Pier 3, Arellano Boulevard', 'Cebu City', None, None,
     '(032) 402-0489', '0966-780-5606', '', False, False, '', 'Sea rescue and maritime safety office.',
     'https://sites.google.com/coastguard.gov.ph/cgdcvportal/'),
    # --- Where to buy tickets. Coordinates only where a source gave them; the rest get pins from import_osm_facilities. ---
    ('Cebu Pier 1 (Passenger Terminal 1)', 'tickets', 'North Reclamation Area, near Fort San Pedro and Plaza Independencia', 'Cebu City', None, None,
     '', '', '', False, False, '',
     'Fast-ferry terminal for OceanJet, SuperCat and Weesam Express (Tagbilaran, Dumaguete, Siquijor, Ormoc). Buy tickets at the pier; OceanJet also sells online.', CEBUDEST),
    ('Cebu Pier 3 (Passenger Terminal 2)', 'tickets', 'Pier 3, Arellano Boulevard', 'Cebu City', None, None,
     '', '', '', False, False, '',
     'Cokaliong Shipping Lines and Lite Ferries (Tagbilaran, Larena, Cagayan de Oro, Ozamiz, Iligan, Dumaguete, Butuan). Cokaliong and some Lite Ferries routes are not sold online: buy at the pier or at a ticket outlet in town. About 7-8 minutes on foot from Pier 1.', CEBUDEST),
    ('Cebu Pier 4 (Passenger Terminal 3)', 'tickets', 'North Reclamation Area (separate building from Piers 1 and 3)', 'Cebu City', None, None,
     '', '', '', False, False, '',
     '2GO Travel ships to Manila, Cagayan de Oro, Iligan, Ozamiz, Butuan, Bacolod and Tagbilaran. Tickets are sold at the pier and online.', CEBUDEST),
    ('Cebu South Bus Terminal', 'tickets', 'N. Bacalso Avenue', 'Cebu City', 10.29763, 123.89348,
     '', '', '', False, False, '',
     'Provincial buses to southern Cebu (Ceres Liner, Sugbo Transit and many smaller lines), and Ceres buses to Negros, Siquijor and the Zamboanga Peninsula. Operators listed per Wikipedia, so confirm the bus line and ticket counter on arrival. A terminal fee may apply.', SBT),
    ('Cebu North Bus Terminal', 'tickets', 'Inside the SM City Cebu compound, North Reclamation Area', 'Cebu City', None, None,
     '', '', '', False, False, '',
     'Buses to northern Cebu (Danao, Bogo, Hagnaya and Maya ports), Bantayan, Camotes, Negros and Leyte; MyBus also runs city routes to the airport. Terminal moved here in October 2020 per Wikipedia, so confirm it is still there.', NBT),
    ('Mactan-Cebu International Airport', 'tickets', 'Mactan, Lapu-Lapu City', 'Lapu-Lapu City', 10.30722, 123.97889,
     '', '', '', False, False, 'https://www.mactancebuairport.com',
     'Terminal 1 (domestic) and Terminal 2 (international). Airlines sell tickets on their own websites and apps; ask your airline about airport counters. Terminal assignments changed in 2022, so check which terminal your airline uses.', MCIA),
]

# name, description, icon, order, facility_category, anchor
SERVICES = [
    ('Hospitals', 'Emergency rooms and hospitals, with routes that stop nearby', 'hospital', 0, 'hospital', ''),
    ('Police Stations', 'Find the nearest police station', 'shield', 1, 'police', ''),
    ('Fire Stations', 'Fire and rescue stations', 'flame', 2, 'fire', ''),
    ('Government Offices', 'City Hall and public services', 'building', 3, 'government', ''),
    ('Tourist Assistance', 'Help for visitors, including the 24/7 tourist hotline', 'compass', 4, 'tourist', ''),
    ('Disaster Information', 'Typhoon, earthquake and rescue hotlines', 'storm', 5, '', 'hotlines'),
    ('Tickets & Terminals', 'Ferry piers, bus terminals and the airport: where to buy tickets', 'ticket', 6, 'tickets', ''),
]


def run():
    for (name, number, other, scope, cat, desc, avail, rel, url, note, order) in HOTLINES:
        Hotline.objects.update_or_create(name=name, defaults=dict(
            number=number, other_numbers=other, scope=scope, category=cat, description=desc, available=avail,
            reliability=rel, source_url=url, source_note=note, verified_on=CHECKED, order=order))
    for (name, cat, addr, city, lat, lon, phone, other, hours, h24, er, site, desc, url) in FACILITIES:
        f = Facility.objects.filter(name=name, source='curated').first() or Facility(name=name, source='curated')
        f.category, f.address, f.city, f.phone, f.other_phones = cat, addr, city, phone, other
        f.hours, f.open_24h, f.has_er, f.website, f.description = hours, h24, er, site, desc
        f.source_url, f.verified_on = url, CHECKED
        if lat is not None and f.lat is None:        # never overwrite coordinates filled in by the OSM import
            f.lat, f.lon = lat, lon
        f.save()
    for n, d, ic, order, cat, anchor in SERVICES:
        OtherService.objects.update_or_create(name=n, defaults=dict(
            description=d, icon=ic, order=order, facility_category=cat, anchor=anchor))
