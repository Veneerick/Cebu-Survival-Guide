from .models import ShopPlace, ShopTip, Souvenir

PLACES = [
    ('Ayala Center Cebu', 'mall', 'Cebu Business Park', 'Large air-conditioned mall with an open-air Terraces section, international brands, dining and a supermarket.', 'Fashion, electronics, dining', '$$$', False, 'Weekday afternoons; weekends get crowded', 'Fixed prices. Watch for sale periods for real discounts.'),
    ('SM City Cebu', 'mall', 'North Reclamation Area', 'One of the biggest malls in the city: department store, supermarket, cinemas and food court.', 'One-stop shopping, groceries', '$$', False, 'Weekday mornings', 'Easy to reach by jeepney and bus from Colon and the north.'),
    ('SM Seaside City Cebu', 'mall', 'South Road Properties', 'Big seaside mall with an outdoor area and a wide range of stores.', 'Families, big shopping trips', '$$', False, 'Weekday afternoons', 'Plan transport back in advance on busy weekends.'),
    ('Robinsons Galleria Cebu', 'mall', 'Gen. Maxilom Ave.', 'Central mall close to the city centre with a supermarket and many local brands.', 'Groceries, local brands', '$$', False, 'Weekday mornings', ''),
    ('Carbon Public Market', 'market', 'Carbon, downtown', "Cebu's oldest and busiest public market for produce, meat, fish, spices and household goods.", 'Fresh produce, bargains, local life', '$', True, 'Early morning', 'Go early, bring small bills and a sturdy bag, and keep valuables in front.'),
    ('Taboan Public Market', 'market', 'Suba, near the South Bus Terminal', 'Known for dried fish (danggit), dried mangoes, pasalubong and other take-home goods.', 'Pasalubong in bulk, dried fish', '$', True, 'Morning to mid-afternoon', 'Compare two or three stalls before buying; sellers often give discounts for bulk.'),
    ('Colon Street area', 'ukay', 'Downtown Cebu', 'The old downtown district: busy stalls, cheap clothes and thrift finds, and many small shops.', 'Cheap clothes, thrift finds', '$', True, 'Morning to early afternoon', 'Very crowded. Keep your bag zipped and phone out of back pockets.'),
    ('Basilica del Santo Niño surroundings', 'souvenir', 'Downtown Cebu', 'Stalls around the basilica sell candles, religious items and Santo Niño souvenirs.', 'Religious items, small souvenirs', '$', True, 'Morning', 'Prices are usually lower a few stalls away from the main entrance.'),
    ('Mactan guitar shops', 'souvenir', 'Lapu-Lapu City, Mactan', 'Cebu is known for handmade guitars and ukuleles, sold in workshops and stores around Mactan.', 'Guitars, ukuleles', '$$', True, 'Daytime', 'Ask to play the instrument and check the neck and body for cracks before paying.'),
    ('Local supermarkets (Gaisano, Metro)', 'grocery', 'Across the city', 'Everyday groceries and toiletries at fixed prices, plus packed pasalubong.', 'Groceries, packed snacks', '$$', False, 'Any time', 'Good place to buy packed pasalubong at fixed prices if you dislike haggling.'),
]
SOUVENIRS = [
    ('Dried mangoes', 'Sweet, chewy and the classic Cebu take-home gift.', 'Roughly 100-250 PHP per pack', 'Taboan Public Market'),
    ('Danggit (dried fish)', 'Crispy dried rabbitfish, usually eaten fried. Smell strong; ask for it sealed.', 'Roughly 150-400 PHP per pack', 'Taboan Public Market'),
    ('Otap', 'Flaky, sweet puff pastry biscuits that travel well.', 'Roughly 60-150 PHP per pack', 'Local supermarkets (Gaisano, Metro)'),
    ('Rosquillos', 'Crisp, buttery ring-shaped cookies from Liloan.', 'Roughly 100-200 PHP per box', 'Local supermarkets (Gaisano, Metro)'),
    ('Chicharon', 'Crunchy pork crackling, often sold in tubs or bags.', 'Varies by size', 'Carbon Public Market'),
    ('Cebu guitars & ukuleles', 'Handmade instruments from Mactan workshops.', 'From about 1,000 PHP for small ukuleles; guitars cost more', 'Mactan guitar shops'),
    ('Santo Niño figurines & candles', 'Religious keepsakes popular with pilgrims and visitors.', 'Roughly 20-500 PHP', 'Basilica del Santo Niño surroundings'),
]
TIPS = [
    ('bargain', 'Haggle in markets, not in malls', 'Bargaining is normal in public markets and street stalls. Malls and supermarkets use fixed prices.', 1),
    ('bargain', 'Ask the price, then smile and counter', 'Start around 60-70% of the first price, stay friendly, and be ready to walk away politely. A fair deal is one both sides are happy with.', 2),
    ('bargain', 'Buy more, ask for a discount', 'Sellers often lower the price when you buy several items or a larger quantity.', 3),
    ('pay', 'Carry small bills and coins', 'Market sellers and jeepney drivers often cannot break large notes. Break 500s and 1,000s at a mall first.', 1),
    ('pay', 'Cash is king outside malls', 'Malls take cards and e-wallets (GCash, Maya). Markets and small stalls usually want cash.', 2),
    ('pay', 'Use ATMs inside malls or banks', 'Withdraw cash in well-lit, busy places and during the day.', 3),
    ('scam', 'Confirm the price before it is bagged', 'Ask the total out loud before you accept anything, especially for items sold by weight.', 1),
    ('scam', 'Check the scale and the change', 'Watch the weighing, and count your change before leaving the stall.', 2),
    ('scam', 'Be careful with "special tourist price" offers', 'If a price drops very fast or someone steers you to one particular shop, compare with another stall.', 3),
    ('quality', 'Check packaging and dates', 'For food pasalubong, look for sealed packaging and an expiry date. Ask to smell or taste where allowed.', 1),
    ('quality', 'Test instruments and electronics', 'Play a guitar before buying; test electronics at the shop and keep the receipt.', 2),
    ('logistics', 'Shop in the morning', 'Markets are freshest and cooler early, and crowds are lighter.', 1),
    ('logistics', 'Use rideshare or a taxi for big hauls', 'Jeepneys fill up fast. For heavy bags, book a ride and ask the driver to use the meter.', 2),
    ('logistics', 'Pack pasalubong for the flight', 'Ask for sealed or vacuum-packed dried fish and keep fragile items in your hand luggage.', 3),
]


def run():
    for n, k, a, d, b, pr, h, bt, tip in PLACES:
        ShopPlace.objects.update_or_create(name=n, defaults=dict(
            kind=k, area=a, description=d, best_for=b, price_range=pr, haggling_ok=h, best_time=bt, insider_tip=tip))
    for n, d, price, place in SOUVENIRS:
        Souvenir.objects.update_or_create(name=n, defaults=dict(
            description=d, typical_price=price, place=ShopPlace.objects.filter(name=place).first()))
    for topic, title, body, order in TIPS:
        ShopTip.objects.update_or_create(topic=topic, title=title, defaults=dict(body=body, order=order))
