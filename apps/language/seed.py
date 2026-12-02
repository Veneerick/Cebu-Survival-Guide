"""
A small phrasebook: common Cebuano (Bisaya) words and phrases with English and Korean.
Korean uses the polite style and Revised Romanization. This is a learner's list, not a full dictionary:
spelling and usage vary between speakers, so ask a local when it matters.
"""
from .models import Word

# cebuano, english, korean, romanization, category, part of speech, meaning, example, example in English
WORDS = [
    # ---- greetings & courtesy
    ('Maayong buntag', 'Good morning', '좋은 아침입니다', 'joeun achimimnida', 'greetings', 'phrase', 'Greeting used from sunrise until about noon.', "Maayong buntag, Ma'am!", "Good morning, Ma'am!"),
    ('Maayong udto', 'Good noon', '안녕하세요', 'annyeonghaseyo', 'greetings', 'phrase', 'Greeting used around midday. Korean has no separate midday greeting, so 안녕하세요 is used.', '', ''),
    ('Maayong hapon', 'Good afternoon', '좋은 오후입니다', 'joeun ohuimnida', 'greetings', 'phrase', 'Greeting used from after noon until sunset.', '', ''),
    ('Maayong gabii', 'Good evening / good night', '좋은 저녁입니다', 'joeun jeonyeogimnida', 'greetings', 'phrase', 'Greeting used after sunset.', '', ''),
    ('Kumusta', 'How are you? / Hello', '어떻게 지내세요?', 'eotteoke jinaeseyo?', 'greetings', 'question', 'A friendly hello that is also a real question. A common answer is "Maayo man" (fine).', 'Kumusta ka?', 'How are you?'),
    ('Maayo man ko', "I'm fine", '잘 지내요', 'jal jinaeyo', 'greetings', 'phrase', 'The usual answer to "Kumusta?".', '', ''),
    ('Salamat', 'Thank you', '감사합니다', 'gamsahamnida', 'greetings', 'phrase', 'The everyday way to say thanks. Add "daghang" for "very much".', '', ''),
    ('Daghang salamat', 'Thank you very much', '정말 감사합니다', 'jeongmal gamsahamnida', 'greetings', 'phrase', 'A stronger thank you, for a real favor.', '', ''),
    ('Walay sapayan', "You're welcome / no problem", '천만에요', 'cheonmaneyo', 'greetings', 'phrase', 'Reply to "Salamat". Literally "nothing to mind".', '', ''),
    ('Palihug', 'Please', '부탁드립니다', 'butakdeurimnida', 'greetings', 'particle', 'Added to a request to make it polite.', 'Palihug, tabangi ko.', 'Please help me.'),
    ('Pasayloa ko', "Sorry / excuse me", '죄송합니다', 'joesonghamnida', 'greetings', 'phrase', 'Use it to apologise or to get past someone in a crowded place.', '', ''),
    ('Oo', 'Yes', '네', 'ne', 'greetings', 'adverb', 'The plain way to say yes.', '', ''),
    ('Dili', 'No / not', '아니요', 'aniyo', 'greetings', 'adverb', 'Means no, and also "not" before a verb or adjective.', 'Dili ko makasabot.', "I don't understand."),
    ('Sige', 'Okay / go ahead', '알겠어요', 'algesseoyo', 'greetings', 'particle', 'Agreeing to something, or telling someone to go ahead.', '', ''),
    ('Ayaw', "Don't / stop", '하지 마세요', 'haji maseyo', 'greetings', 'particle', 'Use it to refuse politely or stop someone. Add "palihug" to soften it.', 'Ayaw, palihug.', "Please don't."),
    ('Babay', 'Goodbye', '안녕히 가세요', 'annyeonghi gaseyo', 'greetings', 'phrase', 'Casual goodbye borrowed from "bye-bye". The Korean form is said to the person who is leaving.', '', ''),
    ('Unsa imong ngalan?', 'What is your name?', '이름이 뭐예요?', 'ireumi mwoyeyo?', 'greetings', 'question', 'Asking someone their name.', '', ''),
    ('Wala ko kasabot', "I don't understand", '이해가 안 돼요', 'ihaega an dwaeyo', 'greetings', 'phrase', 'Say this when you cannot follow. Locals will usually switch to English or slow down.', '', ''),
    ('Makasabot ka og English?', 'Do you understand English?', '영어 할 수 있어요?', 'yeongeo hal su isseoyo?', 'greetings', 'question', 'A polite way to check before asking for help.', '', ''),
    ('Hinay-hinay', 'Slowly', '천천히', 'cheoncheonhi', 'greetings', 'adverb', 'Ask someone to speak or drive more slowly.', 'Hinay-hinay, palihug.', 'Slowly, please.'),

    # ---- question words
    ('Unsa?', 'What?', '뭐예요?', 'mwoyeyo?', 'questions', 'question', 'Asks about a thing.', 'Unsa ni?', 'What is this?'),
    ('Asa?', 'Where?', '어디예요?', 'eodiyeyo?', 'questions', 'question', 'Asks about a place.', '', ''),
    ('Kinsa?', 'Who?', '누구예요?', 'nuguyeyo?', 'questions', 'question', 'Asks about a person.', '', ''),
    ('Kanus-a?', 'When?', '언제예요?', 'eonjeyeyo?', 'questions', 'question', 'Asks about a time or date.', '', ''),
    ('Ngano?', 'Why?', '왜요?', 'waeyo?', 'questions', 'question', 'Asks for a reason.', '', ''),
    ('Unsaon?', 'How?', '어떻게요?', 'eotteokeyo?', 'questions', 'question', 'Asks how to do something.', '', ''),
    ('Pila?', 'How many?', '몇 개예요?', 'myeot gaeyeyo?', 'questions', 'question', 'Asks for a count. For a price use "Tagpila". "Pila" can also mean a queue.', '', ''),
    ('Naa', 'There is / I have', '있어요', 'isseoyo', 'questions', 'verb', 'Says that something exists or that you have it. Add "ba" to ask a question.', 'Naa bay tubig?', 'Is there water?'),
    ('Wala', 'None / there is not', '없어요', 'eopseoyo', 'questions', 'verb', 'Says that something does not exist. Careful: "wala" also means "left" (direction).', 'Wala koy kuwarta.', 'I have no money.'),

    # ---- directions
    ('Asa ang...?', 'Where is...?', '...어디예요?', '...eodiyeyo?', 'directions', 'phrase', 'The basic way to ask for a place.', 'Asa ang banyo?', 'Where is the bathroom?'),
    ('Wala (left)', 'Left', '왼쪽', 'oenjjok', 'directions', 'noun', 'The left side. The same word also means "none".', '', ''),
    ('Tuo', 'Right', '오른쪽', 'oreunjjok', 'directions', 'noun', 'The right side.', '', ''),
    ('Diretso', 'Straight ahead', '직진', 'jikjin', 'directions', 'adverb', 'Keep going without turning.', '', ''),
    ('Liko sa wala', 'Turn left', '좌회전하세요', 'jwahoejeonhaseyo', 'directions', 'phrase', 'Directions to a driver or a walker.', '', ''),
    ('Liko sa tuo', 'Turn right', '우회전하세요', 'uhoejeonhaseyo', 'directions', 'phrase', 'Directions to a driver or a walker.', '', ''),
    ('Diri', 'Here', '여기', 'yeogi', 'directions', 'adverb', 'This place, near the speaker.', '', ''),
    ('Didto', 'There', '저기', 'jeogi', 'directions', 'adverb', 'That place, away from the speaker.', '', ''),
    ('Duol', 'Near', '가까워요', 'gakkawoyo', 'directions', 'adjective', 'Close by.', '', ''),
    ('Layo', 'Far', '멀어요', 'meoreoyo', 'directions', 'adjective', 'A long way off.', '', ''),
    ('Dalan', 'Road / way', '길', 'gil', 'directions', 'noun', 'A road, path or way.', '', ''),
    ('Banyo', 'Bathroom / toilet', '화장실', 'hwajangsil', 'directions', 'noun', 'Ask for it with "Asa ang banyo?".', '', ''),

    # ---- transport & tickets
    ('Jeepney', 'Jeepney (shared minibus)', '지프니', 'jipeuni', 'transport', 'noun', "Cebu's main shared transport. Routes are shown by a code such as 04L.", '', ''),
    ('Sakay', 'Ride / get on', '타세요', 'taseyo', 'transport', 'verb', 'To board or ride a vehicle.', '', ''),
    ('Para!', 'Stop here!', '세워 주세요', 'sewo juseyo', 'transport', 'phrase', 'Say it to the driver when you want to get off.', '', ''),
    ('Plete', 'Fare', '요금', 'yogeum', 'transport', 'noun', 'The price of a ride.', '', ''),
    ('Habal-habal', 'Motorcycle taxi', '오토바이 택시', 'otobai taeksi', 'transport', 'noun', 'A motorbike with a paying passenger. Agree on the fare before you ride.', '', ''),
    ('Taksi', 'Taxi', '택시', 'taeksi', 'transport', 'noun', 'A metered or app-booked car.', '', ''),
    ('Barko', 'Ship / ferry', '배', 'bae', 'transport', 'noun', 'A boat or ferry.', '', ''),
    ('Pantalan', 'Port / pier', '항구', 'hanggu', 'transport', 'noun', 'Where ferries dock, for example the Cebu piers.', '', ''),
    ('Tugpahanan', 'Airport', '공항', 'gonghang', 'transport', 'noun', 'The Cebuano word for airport; "airport" is also widely understood.', '', ''),
    ('Terminal', 'Bus terminal', '터미널', 'teomineol', 'transport', 'noun', 'Where long-distance buses start.', '', ''),
    ('Tiket', 'Ticket', '표', 'pyo', 'transport', 'noun', 'A ticket for a ferry, bus or flight.', '', ''),
    ('Usa ka tiket paingon sa Bohol, palihug.', 'One ticket to Bohol, please.', '보홀 가는 표 한 장 주세요.', 'Bohol ganeun pyo han jang juseyo.', 'transport', 'phrase', 'Change "Bohol" to your destination.', '', ''),
    ('Unsang oras ang sunod nga biyahe?', 'What time is the next trip?', '다음 출발은 몇 시예요?', 'daeum chulbareun myeot siyeyo?', 'transport', 'question', 'Useful at a ticket counter. "Biyahe" means trip.', '', ''),

    # ---- shopping & money
    ('Tagpila ni?', 'How much is this?', '이거 얼마예요?', 'igeo eolmayeyo?', 'shopping', 'question', 'Ask the price of something.', '', ''),
    ('Mahal', 'Expensive', '비싸요', 'bissayo', 'shopping', 'adjective', 'Too costly.', 'Mahal kaayo!', 'Very expensive!'),
    ('Barato', 'Cheap', '싸요', 'ssayo', 'shopping', 'adjective', 'Low priced.', '', ''),
    ('Tawad', 'Haggle / discount', '깎아 주세요', 'kkakka juseyo', 'shopping', 'verb', 'Asking for a lower price at markets and stalls. Not used in malls.', 'Pwede ba matawaran?', 'Can I get a discount?'),
    ('Bayad', 'Payment / to pay', '계산', 'gyesan', 'shopping', 'noun', 'Paying for something.', '', ''),
    ('Sukli', 'Change (money back)', '거스름돈', 'geoseureumdon', 'shopping', 'noun', 'The coins and notes you get back. Count it.', '', ''),
    ('Kuwarta', 'Money', '돈', 'don', 'shopping', 'noun', 'Cash and money in general.', '', ''),
    ('Piso', 'Peso', '페소', 'peso', 'shopping', 'noun', 'The Philippine currency.', '', ''),
    ('Tindahan', 'Store / shop', '가게', 'gage', 'shopping', 'noun', 'A small shop.', '', ''),
    ('Merkado', 'Market', '시장', 'sijang', 'shopping', 'noun', 'A public market such as Carbon.', '', ''),
    ('Resibo', 'Receipt', '영수증', 'yeongsujeung', 'shopping', 'noun', 'Proof of payment.', '', ''),
    ('Gamay', 'Small', '작아요', 'jagayo', 'shopping', 'adjective', 'Small size.', '', ''),
    ('Dako', 'Big', '커요', 'keoyo', 'shopping', 'adjective', 'Large size.', '', ''),

    # ---- food & drink
    ('Kaon', 'Eat', '먹어요', 'meogeoyo', 'food', 'verb', 'To eat. "Kaon ta!" means "let us eat".', 'Kaon ta!', "Let's eat!"),
    ('Inom', 'Drink', '마셔요', 'masyeoyo', 'food', 'verb', 'To drink.', '', ''),
    ('Gutom', 'Hungry', '배고파요', 'baegopayo', 'food', 'adjective', 'Wanting food.', 'Gutom na ko.', "I'm hungry now."),
    ('Uhaw', 'Thirsty', '목말라요', 'mongmallayo', 'food', 'adjective', 'Wanting a drink.', '', ''),
    ('Tubig', 'Water', '물', 'mul', 'food', 'noun', 'Drinking water.', '', ''),
    ('Lami', 'Delicious', '맛있어요', 'masisseoyo', 'food', 'adjective', 'Say it to compliment a cook.', 'Lami kaayo!', 'Very delicious!'),
    ('Tam-is', 'Sweet', '달아요', 'darayo', 'food', 'adjective', 'A sweet taste.', '', ''),
    ('Maalat', 'Salty', '짜요', 'jjayo', 'food', 'adjective', 'A salty taste.', '', ''),
    ('Mapait', 'Bitter', '써요', 'sseoyo', 'food', 'adjective', 'A bitter taste.', '', ''),
    ('Kan-on', 'Cooked rice', '밥', 'bap', 'food', 'noun', 'Steamed rice, served with almost every meal.', '', ''),
    ('Pagkaon', 'Food / meal', '음식', 'eumsik', 'food', 'noun', 'Food in general.', '', ''),
    ('Lechon', 'Roast pig', '통돼지 구이', 'tongdwaeji gui', 'food', 'noun', "Cebu's famous roast pig, often sold by weight.", '', ''),
    ('Puso', 'Hanging rice', '야자잎에 싼 밥', 'yajaipe ssan bap', 'food', 'noun', 'Rice cooked in a woven coconut-leaf pouch, usually eaten with grilled meat. "Puso" also means heart.', '', ''),

    # ---- emergency & health
    ('Tabang!', 'Help!', '도와주세요!', 'dowajuseyo!', 'emergency', 'phrase', 'Shout it to get attention in danger.', '', ''),
    ('Tawga ang pulis!', 'Call the police!', '경찰을 불러 주세요!', 'gyeongchareul bulleo juseyo!', 'emergency', 'phrase', 'In the Philippines the national emergency number is 911.', '', ''),
    ('Tawga ang ambulansya!', 'Call an ambulance!', '구급차를 불러 주세요!', 'gugeupchareul bulleo juseyo!', 'emergency', 'phrase', 'Ask a bystander to call for medical help.', '', ''),
    ('Pulis', 'Police', '경찰', 'gyeongchal', 'emergency', 'noun', 'Police officer or the police.', '', ''),
    ('Ospital', 'Hospital', '병원', 'byeongwon', 'emergency', 'noun', 'See Essential Services for hospitals and the routes that go to them.', '', ''),
    ('Doktor', 'Doctor', '의사', 'uisa', 'emergency', 'noun', 'A medical doctor.', '', ''),
    ('Sunog', 'Fire', '불이야!', 'buriya!', 'emergency', 'noun', 'Shout "Sunog!" to warn people of a fire.', '', ''),
    ('Emerhensya', 'Emergency', '응급 상황', 'eunggeup sanghwang', 'emergency', 'noun', 'A situation needing urgent help.', '', ''),
    ('Masakiton ko', "I'm sick", '아파요', 'apayo', 'emergency', 'phrase', 'Tells someone you are unwell.', '', ''),
    ('Sakit', 'Pain / hurts', '아프다', 'apeuda', 'emergency', 'noun', 'Point to where it hurts and say "sakit".', '', ''),
    ('Gikawatan ko', "I've been robbed", '도둑맞았어요', 'dudungmajasseoyo', 'emergency', 'phrase', 'Say it to police or bystanders after a theft.', '', ''),
    ('Nawala ko', "I'm lost", '길을 잃었어요', 'gireul ireosseoyo', 'emergency', 'phrase', 'Ask for help finding your way. The same verb also covers lost things.', '', ''),

    # ---- numbers (Sino-Korean, the set used for prices)
    ('Usa', 'One', '일', 'il', 'numbers', 'number', 'Korean shown is the set used for prices and phone numbers.', '', ''),
    ('Duha', 'Two', '이', 'i', 'numbers', 'number', '', '', ''),
    ('Tulo', 'Three', '삼', 'sam', 'numbers', 'number', '', '', ''),
    ('Upat', 'Four', '사', 'sa', 'numbers', 'number', '', '', ''),
    ('Lima', 'Five', '오', 'o', 'numbers', 'number', '', '', ''),
    ('Unom', 'Six', '육', 'yuk', 'numbers', 'number', '', '', ''),
    ('Pito', 'Seven', '칠', 'chil', 'numbers', 'number', '', '', ''),
    ('Walo', 'Eight', '팔', 'pal', 'numbers', 'number', '', '', ''),
    ('Siyam', 'Nine', '구', 'gu', 'numbers', 'number', '', '', ''),
    ('Napulo', 'Ten', '십', 'sip', 'numbers', 'number', '', '', ''),
    ('Gatos', 'One hundred', '백', 'baek', 'numbers', 'number', 'Handy for prices.', '', ''),
    ('Libo', 'One thousand', '천', 'cheon', 'numbers', 'number', 'Handy for prices.', '', ''),

    # ---- time
    ('Karon', 'Now', '지금', 'jigeum', 'time', 'adverb', 'At this moment.', '', ''),
    ('Karong adlawa', 'Today', '오늘', 'oneul', 'time', 'noun', 'This day.', '', ''),
    ('Ugma', 'Tomorrow', '내일', 'naeil', 'time', 'noun', 'The next day.', '', ''),
    ('Kagahapon', 'Yesterday', '어제', 'eoje', 'time', 'noun', 'The day before.', '', ''),
    ('Buntag', 'Morning', '아침', 'achim', 'time', 'noun', '', '', ''),
    ('Udto', 'Noon / midday', '정오', 'jeongo', 'time', 'noun', '', '', ''),
    ('Hapon', 'Afternoon', '오후', 'ohu', 'time', 'noun', '', '', ''),
    ('Gabii', 'Night / evening', '밤', 'bam', 'time', 'noun', '', '', ''),
    ('Oras', 'Time / hour', '시간', 'sigan', 'time', 'noun', '', '', ''),

    # ---- everyday words
    ('Maayo', 'Good', '좋아요', 'joayo', 'general', 'adjective', 'Good, fine or well.', '', ''),
    ('Mao', "That's right", '맞아요', 'majayo', 'general', 'particle', 'Agreeing that something is correct.', '', ''),
    ('Adto', 'Go (to)', '가요', 'gayo', 'general', 'verb', 'To go somewhere. "Adto ta!" means "let us go".', 'Adto ta sa Colon.', "Let's go to Colon."),
    ('Init', 'Hot', '더워요', 'deowoyo', 'general', 'adjective', 'Hot weather or hot things.', 'Init kaayo karon.', "It's very hot today."),
    ('Bugnaw', 'Cold / cool', '추워요', 'chuwoyo', 'general', 'adjective', 'Cool weather, or cold water and drinks.', '', ''),
    ('Ulan', 'Rain', '비', 'bi', 'general', 'noun', 'Rainfall. "Mag-ulan" means it will rain.', '', ''),
    ('Dagat', 'Sea', '바다', 'bada', 'general', 'noun', 'The ocean.', '', ''),
    ('Baybayon', 'Beach / shore', '해변', 'haebyeon', 'general', 'noun', 'The coast.', '', ''),
    ('Balay', 'House / home', '집', 'jip', 'general', 'noun', 'A house or home.', '', ''),
    ('Gwapa / Gwapo', 'Beautiful / handsome', '예뻐요 / 잘생겼어요', 'yeppeoyo / jalsaenggyeosseoyo', 'general', 'adjective', '"Gwapa" for a woman and "gwapo" for a man; used as a compliment.', '', ''),
]


def run():
    for i, (ceb, en, ko, rom, cat, pos, meaning, ex, ex_en) in enumerate(WORDS):
        Word.objects.update_or_create(cebuano=ceb, english=en, defaults=dict(
            korean=ko, romanization=rom, category=cat, part_of_speech=pos, meaning=meaning or '-', example=ex, example_en=ex_en, order=i))
