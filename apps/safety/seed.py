from .models import AreaSafety, CommonScam, SafetyTip

TIPS = [
    ('morning', 'Best time for markets and errands', 'Streets are cooler and calmer. Do crowded places like Carbon Market and Colon early.', 'info', 1),
    ('morning', 'Rush hour is slow, not dangerous', 'Expect heavy traffic around 7-9 AM. Leave extra time for flights and ferries.', 'info', 2),
    ('morning', 'Still guard your phone and bag', 'Crowded jeepneys at peak hours are where pickpocketing is most often reported.', 'caution', 3),
    ('midday', 'Beat the heat', 'Drink water, wear sun protection and rest in shaded or air-conditioned places.', 'info', 1),
    ('midday', 'Keep valuables out of sight', 'Crowded tourist areas draw pickpockets. Use a zipped bag worn in front.', 'caution', 2),
    ('midday', 'Agree on the fare first', 'For tricycles and some taxis, agree on the price before you get in, or insist on the meter.', 'caution', 3),
    ('evening', 'Plan your ride home before dark', 'Book a ride or know which jeepney or bus to take before it gets late.', 'caution', 1),
    ('evening', 'Stay on busy, well-lit streets', 'Choose main roads over shortcuts, even if it takes a few minutes longer.', 'caution', 2),
    ('evening', 'Heavy rain floods streets quickly', 'Low areas can flood within minutes. Check weather advisories and avoid waiting near flooded roads.', 'caution', 3),
    ('night', 'Use a trusted ride, not a stranger', 'Book rideshare or a licensed taxi. Check the plate number and driver, and share your trip with someone.', 'warning', 1),
    ('night', 'Avoid walking alone in quiet areas', 'Stay with a group where possible and avoid dark, empty streets and shortcuts.', 'warning', 2),
    ('night', 'Do not flash cash or devices', 'Withdraw cash during the day. Keep phones and wallets out of sight.', 'warning', 3),
    ('night', 'Have an offline plan', 'Save your hotel address and emergency numbers offline in case your phone dies or signal drops.', 'caution', 4),
]
AREAS = [
    ('Colon Street & downtown', 'morning', 'moderate', 'Busy and bustling. Watch for pickpockets in dense crowds.'),
    ('Colon Street & downtown', 'midday', 'moderate', 'Very crowded. Keep bags zipped and phones out of back pockets.'),
    ('Colon Street & downtown', 'evening', 'high', 'Crowds thin out and the area gets less comfortable after dark. Head to busier spots.'),
    ('Colon Street & downtown', 'night', 'high', 'Avoid walking alone. Use a booked ride.'),
    ('Carbon Market', 'morning', 'moderate', 'Best time to visit, but crowded. Keep valuables in front.'),
    ('Carbon Market', 'midday', 'moderate', 'Hot and crowded. Stay aware of your belongings.'),
    ('Carbon Market', 'evening', 'high', 'Many stalls close and the area empties. Leave before dark.'),
    ('Carbon Market', 'night', 'high', 'Not recommended to visit at night.'),
    ('Ayala Center / Cebu Business Park', 'morning', 'low', 'Mall and office district with security and good lighting.'),
    ('Ayala Center / Cebu Business Park', 'midday', 'low', 'Busy and well-patrolled. Normal city precautions apply.'),
    ('Ayala Center / Cebu Business Park', 'evening', 'low', 'Lively dining and shopping area.'),
    ('Ayala Center / Cebu Business Park', 'night', 'moderate', 'Fine in lit, busy areas. Book a ride home.'),
    ('IT Park', 'morning', 'low', 'Calm business district.'),
    ('IT Park', 'midday', 'low', 'Busy with workers and shops.'),
    ('IT Park', 'evening', 'low', 'Active dining area with a lot of foot traffic.'),
    ('IT Park', 'night', 'moderate', 'Nightlife area. Watch your drinks and belongings, and use booked rides.'),
    ('Fuente Osmeña', 'morning', 'low', 'Busy traffic circle; cross at designated points.'),
    ('Fuente Osmeña', 'midday', 'low', 'Lively with lots of people. Keep your phone secure.'),
    ('Fuente Osmeña', 'evening', 'moderate', 'Stay in lit, busy sections.'),
    ('Fuente Osmeña', 'night', 'moderate', 'Stay in lit, busy sections and avoid side streets.'),
]
SCAMS = [
    ('Taxi meter "broken"', 'The driver says the meter is faulty and quotes a high flat price.', 'Politely ask for the meter. If refused, get out and book a ride through an app instead.'),
    ('Overpriced "tourist" tricycle or tour', 'A driver or touter offers a "special tour" at a price much higher than normal.', 'Ask a local or your hotel for the usual fare, and agree on the price before you go.'),
    ('Distraction theft', 'Someone bumps into you, spills something or starts an argument while a partner takes your bag or phone.', 'Stay calm, keep a hand on your valuables, and move away from the commotion.'),
    ('Fake or short-changed purchases', 'Sellers give wrong change or weigh goods unfairly.', 'Count your change and watch the scale. Buy from stalls with clear prices.'),
]


def run():
    for p, t, b, l, o in TIPS:
        SafetyTip.objects.update_or_create(period=p, title=t, defaults=dict(body=b, level=l, order=o))
    for a, p, l, n in AREAS:
        AreaSafety.objects.update_or_create(area=a, period=p, defaults=dict(level=l, note=n))
    for t, w, h in SCAMS:
        CommonScam.objects.update_or_create(title=t, defaults=dict(what_happens=w, how_to_avoid=h))
