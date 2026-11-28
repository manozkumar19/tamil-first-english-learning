"""Authored Tamil-English grammar rules, examples, contrasts, and index taxonomy for L1-L87."""

from __future__ import annotations

from typing import Any

# Searchable Grammar Index groups (matches specification: Tenses -> Present, Past, Future, etc.)
GRAMMAR_INDEX_CATEGORIES: dict[str, dict[str, Any]] = {
    "Foundations & Sentences": {
        "tamil_label": "அடிப்படை & வாக்கிய அமைப்பு",
        "lesson_ids": ["L1", "L2", "L3", "L4", "L5", "L14", "L15", "L16", "L17", "L43"],
        "keywords": ["letters", "sounds", "greetings", "sentence", "patterns", "questions", "commands", "verbs"],
    },
    "Tenses · Present": {
        "tamil_label": "காலங்கள் · நிகழ்காலம் (Present)",
        "lesson_ids": ["L12", "L18", "L19", "L20", "L34", "L35", "L36"],
        "keywords": ["tenses", "present", "simple present", "present continuous", "present perfect", "do", "does", "be"],
    },
    "Tenses · Past": {
        "tamil_label": "காலங்கள் · இறந்தகாலம் (Past)",
        "lesson_ids": ["L21", "L33", "L37", "L55"],
        "keywords": ["tenses", "past", "simple past", "past continuous", "past perfect", "did", "was", "were", "had"],
    },
    "Tenses · Future": {
        "tamil_label": "காலங்கள் · எதிர்காலம் (Future)",
        "lesson_ids": ["L22", "L23", "L38", "L56", "L57"],
        "keywords": ["tenses", "future", "will", "going to", "future continuous", "future perfect"],
    },
    "Nouns, Pronouns & Articles": {
        "tamil_label": "பெயர்ச்சொல், பிரதிபெயர் & Articles",
        "lesson_ids": ["L6", "L7", "L8", "L9", "L10", "L11", "L24", "L25", "L26", "L51", "L80"],
        "keywords": ["nouns", "pronouns", "articles", "a", "an", "the", "determiners", "count", "mass", "quantifiers"],
    },
    "Prepositions, Adjectives & Adverbs": {
        "tamil_label": "Prepositions, விவரிப்பு & Adverbs",
        "lesson_ids": ["L27", "L28", "L29", "L30", "L66", "L71"],
        "keywords": ["prepositions", "at", "on", "in", "adjectives", "adverbs", "comparison", "degree", "particles"],
    },
    "Modals, Conditionals & Hypotheticals": {
        "tamil_label": "Modals & நிபந்தனை வாக்கியங்கள் (Conditionals)",
        "lesson_ids": ["L31", "L32", "L40", "L41", "L49", "L50", "L61", "L67", "L72", "L73", "L75"],
        "keywords": ["modals", "can", "could", "must", "should", "conditionals", "if", "wish", "would", "subjunctive"],
    },
    "Clauses, Passive & Reported Speech": {
        "tamil_label": "Clauses, Passive Voice & Reported Speech",
        "lesson_ids": ["L39", "L42", "L44", "L45", "L46", "L47", "L48", "L58", "L59", "L60", "L62", "L63", "L64", "L65"],
        "keywords": ["clauses", "relative", "passive", "reported", "gerund", "infinitive", "phrasal", "causative"],
    },
    "Cohesion, Style, Conversation & Editing": {
        "tamil_label": "உரையாடல், நடை & பிழை திருத்தம்",
        "lesson_ids": ["L13", "L52", "L53", "L54", "L68", "L69", "L70", "L74", "L76", "L77", "L78", "L79", "L81", "L82", "L83", "L84", "L85", "L86", "L87"],
        "keywords": ["contractions", "conversation", "word formation", "confused words", "negation", "inversion", "ellipsis", "punctuation", "register"],
    },
}


# Per-parent-lesson Tamil teaching base (L1..L87) for accurate grammatical grounding
PARENT_LESSON_GUIDES: dict[str, dict[str, str]] = {
    "L1": {
        "rule_ta": "ஆங்கிலத்தில் A முதல் Z வரை 26 எழுத்துகள் உள்ளன; Capital (பெரிய எழுத்து) மற்றும் Small (சிறிய எழுத்து) வடிவங்கள் பெயர், வாக்கியத் தொடக்கம் ஆகியவற்றில் முக்கியம்.",
        "sample_en": "My name is Manoj. M-A-N-O-J.",
        "sample_ta": "என் பெயர் மனோஜ். M-A-N-O-J.",
    },
    "L2": {
        "rule_ta": "Vowels (a, e, i, o, u) மற்றும் Consonants ஒலிகளைச் சேர்த்துப் படிப்பதன் மூலம் புதிய சிறிய சொற்களை எளிதாக வாசிக்கலாம்.",
        "sample_en": "The cat sat near the ship.",
        "sample_ta": "பூனை கப்பலுக்கு அருகில் உட்கார்ந்தது.",
    },
    "L3": {
        "rule_ta": "ஒருவரைப் பார்க்கும்போது Hello / Good morning என்று வாழ்த்தி, மரியாதையுடன் பெயர் மற்றும் சிறிய வேண்டுகோளைச் சொல்லலாம்.",
        "sample_en": "Hello! My name is Priya. Nice to meet you.",
        "sample_ta": "வணக்கம்! என் பெயர் பிரியா. உங்களைச் சந்தித்ததில் மகிழ்ச்சி.",
    },
    "L4": {
        "rule_ta": "ஒரு ஆங்கில வாக்கியம் பெரிய எழுத்தில் (Capital letter) தொடங்கி, முழுப் புள்ளி (.) அல்லது கேள்விக்குறி (?) உடன் முடிய வேண்டும்.",
        "sample_en": "I am a student. Where is the library?",
        "sample_ta": "நான் ஒரு மாணவன். நூலகம் எங்கே இருக்கிறது?",
    },
    "L5": {
        "rule_ta": "ஒரே சொல் வாக்கியத்தில் செய்யும் வேலையைப் பொறுத்து Noun (பெயர்) அல்லது Verb (வினை) ஆக மாறும்.",
        "sample_en": "I drink water every morning. Please give me a cold drink.",
        "sample_ta": "நான் தினமும் காலையில் தண்ணீர் குடிக்கிறேன். எனக்கு ஒரு குளிர்பானம் கொடுங்கள்.",
    },
    "L6": {
        "rule_ta": "ஒன்றைக் குறிக்க Singular (book) மற்றும் பலவற்றைக் குறிக்க Plural (-s/-es அல்லது irregular: child -> children) பயன்படுத்துகிறோம்.",
        "sample_en": "One student carried three books and two boxes.",
        "sample_ta": "ஒரு மாணவன் மூன்று புத்தகங்களையும் இரண்டு பெட்டிகளையும் எடுத்துச் சென்றான்.",
    },
    "L7": {
        "rule_ta": "எண்ணக்கூடிய பெயர்கள் (Countable: a pen, two pens) மற்றும் எண்ண முடியாத பொருட்கள் (Uncountable: advice, water -> a piece of advice) ஆகியவற்றை வேறுபடுத்த வேண்டும்.",
        "sample_en": "I need some advice and two notebooks.",
        "sample_ta": "எனக்கு கொஞ்சம் ஆலோசனையும் இரண்டு குறிப்பேடுகளும் தேவை.",
    },
    "L8": {
        "rule_ta": "பெயருக்குப் பதிலாக Pronouns (I, me, he, him, they) பயன்படுத்தி வாக்கியத்தைச் சுருக்கமாகவும் தெளிவாகவும் பேசலாம்.",
        "sample_en": "Arun lost his bag, so we helped him find it.",
        "sample_ta": "அருண் தன் பையைத் தொலைத்துவிட்டான், அதனால் அதைக் கண்டுபிடிக்க நாங்கள் அவனுக்கு உதவினோம்.",
    },
    "L9": {
        "rule_ta": "உடைமையைக் காட்ட பெயருடன் வரும் வடிவம் (my bag) மற்றும் தனித்து வரும் வடிவம் (mine) அல்லது 's பயன்படுத்தலாம்.",
        "sample_en": "That notebook is mine, and this is Ravi's pen.",
        "sample_ta": "அந்தக் குறிப்பேடு என்னுடையது, இது ரவியின் பேனா.",
    },
    "L10": {
        "rule_ta": "அருகில் உள்ள பொருளுக்கு this / these, தூரத்தில் உள்ள பொருளுக்கு that / those மற்றும் பொது/குறிப்பிட்ட பெயருக்கு a/an/the பயன்படும்.",
        "sample_en": "This pen is new, but those books on the shelf are old.",
        "sample_ta": "இந்தப் பேனா புதியது, ஆனால் அலமாரியில் உள்ள அந்தப் புத்தகங்கள் பழையவை.",
    },
    "L11": {
        "rule_ta": "முதல்முறை அறிமுகப்படுத்தும்போது ஒலியின் அடிப்படையில் a / an-உம், இருவருக்கும் தெரிந்ததை மீண்டும் குறிப்பிடும்போது the-உம் பயன்படுத்தவும்.",
        "sample_en": "I saw a dog outside. The dog was very friendly.",
        "sample_ta": "வெளியே ஒரு நாயைப் பார்த்தேன். அந்த நாய் மிகவும் அன்பாக இருந்தது.",
    },
    "L12": {
        "rule_ta": "நிலை அல்லது அடையாளம் சொல்ல am/is/are (இப்போது) மற்றும் was/were (முன்பு), இருப்பதைக் கூற There is/are பயன்படுத்துகிறோம்.",
        "sample_en": "There is a quiet room upstairs, and it is cool today.",
        "sample_ta": "மாடியில் ஒரு அமைதியான அறை இருக்கிறது, இன்று அங்கே குளிர்ச்சியாக இருக்கிறது.",
    },
    "L13": {
        "rule_ta": "பேச்சில் சுருக்க வடிவம் (it's = it is) பயன்படுத்தும்போது apostrophe (') இடத்தை உடைமைச் சொல்லான its உடன் குழப்பக்கூடாது.",
        "sample_en": "It's late, and the bus has lost its mirror.",
        "sample_ta": "நேரமாகிவிட்டது, அந்தப் பேருந்தின் கண்ணாடி உடைந்துவிட்டது.",
    },
    "L14": {
        "rule_ta": "ஆங்கிலத்தில் Subject + Verb + Object என்ற அடிப்படைச் சொல் வரிசை தமிழ் வரிசையிலிருந்து வேறுபட்டது; வினைச்சொல் பெரும்பாலும் Subject-க்குப் பின் வரும்.",
        "sample_en": "Students read English books in the evening.",
        "sample_ta": "மாணவர்கள் மாலையில் ஆங்கிலப் புத்தகங்களை வாசிக்கிறார்கள்.",
    },
    "L15": {
        "rule_ta": "Be வினையுடன் கேள்வி கேட்க am/is/are-ஐ முன்னால் வைக்க வேண்டும்; கட்டளை அல்லது வேண்டுகோளுக்கு base verb-ல் தொடங்கலாம்.",
        "sample_en": "Are you from Coimbatore? Please sit down.",
        "sample_ta": "நீங்கள் கோயம்புத்தூரில் இருந்து வருகிறீர்களா? தயவுசெய்து உட்காருங்கள்.",
    },
    "L16": {
        "rule_ta": "குழுவிற்கு யோசனை கூற Let's + base verb பயன்படுத்தவும்; எதிர்மறை வழிமுறைக்கு Don't + base verb சொல்லலாம்.",
        "sample_en": "Let's take the early bus. Don't forget your ticket.",
        "sample_ta": "நாம் காலைப் பேருந்தில் செல்வோம். உங்கள் டிக்கெட்டை மறந்துவிடாதீர்கள்.",
    },
    "L17": {
        "rule_ta": "ஒவ்வொரு verb-க்கும் base, third-person -s, past, past participle, -ing என ஐந்து முக்கிய வடிவங்கள் காலத்திற்கு ஏற்ப மாறும்.",
        "sample_en": "Write clearly every day; yesterday she wrote two pages.",
        "sample_ta": "தினமும் தெளிவாக எழுதுங்கள்; நேற்று அவர் இரண்டு பக்கங்கள் எழுதினார்.",
    },
    "L18": {
        "rule_ta": "வழக்கமான செயல்கள் மற்றும் பொது உண்மைகளுக்கு Simple Present பயன்படும்; he/she/it உடன் verb-ல் -s/-es சேரும்.",
        "sample_en": "I go to college every day, and she goes by train.",
        "sample_ta": "நான் தினமும் கல்லூரிக்குச் செல்கிறேன், அவர் ரயிலில் செல்கிறார்.",
    },
    "L19": {
        "rule_ta": "Simple Present கேள்வி & மறுப்பில் do / does வந்த பிறகு முதன்மை verb எப்போதும் base வடிவத்தில் (go, work) வர வேண்டும்.",
        "sample_en": "Does she work nearby? No, she does not work here.",
        "sample_ta": "அவர் அருகில் வேலை செய்கிறாரா? இல்லை, அவர் இங்கே வேலை செய்யவில்லை.",
    },
    "L20": {
        "rule_ta": "பேசுகிற இக்கணத்தில் நடக்கும் செயலுக்கும் தற்காலிக நிலைக்கும் am/is/are + verb-ing (Present Continuous) பயன்படுத்துகிறோம்.",
        "sample_en": "She is reading her notes right now.",
        "sample_ta": "அவர் இப்போது தன் குறிப்புகளை வாசித்துக் கொண்டிருக்கிறார்.",
    },
    "L21": {
        "rule_ta": "முடிந்த கடந்த நிகழ்வுகளுக்கு Simple Past verb (worked, went) பயன்படுத்தவும்; did வரும் கேள்வி/மறுப்பில் base verb வரும்.",
        "sample_en": "We visited the museum yesterday. Did you enjoy it?",
        "sample_ta": "நேற்று நாங்கள் அருங்காட்சியகத்திற்குச் சென்றோம். அது உங்களுக்குப் பிடித்ததா?",
    },
    "L22": {
        "rule_ta": "அப்போதே எடுக்கும் முடிவிற்கும் கணிப்பிற்கும் will-உம், ஏற்கனவே திட்டமிட்ட செயலிற்கு going to-உம் பயன்படுத்தலாம்.",
        "sample_en": "I am going to attend the workshop, and I will call you later.",
        "sample_ta": "நான் அந்தப் பயிற்சிப் பட்டறையில் கலந்துகொள்ளப் போகிறேன், பின்னர் உங்களுக்கு அழைப்பேன்.",
    },
    "L23": {
        "rule_ta": "அட்டவணை நேரத்திற்கு Simple Present (leaves at 9) மற்றும் உடனடித் திட்டத்திற்கு Present Continuous / be due to பயன்படும்.",
        "sample_en": "The bus is due to leave at noon.",
        "sample_ta": "பேருந்து மதியம் புறப்பட இருக்கிறது.",
    },
    "L24": {
        "rule_ta": "எண்ணக்கூடிய பன்மைக்கு many / a few-உம், எண்ண முடியாத பொருளுக்கு much / a little-உம், போதுமான அளவிற்கு enough-உம் பயன்படுத்தவும்.",
        "sample_en": "How much sugar and how many cups do we need?",
        "sample_ta": "நமக்கு எவ்வளவு சர்க்கரையும் எத்தனை கோப்பைகளும் தேவை?",
    },
    "L25": {
        "rule_ta": "குழுவில் ஒவ்வொருவரையும் பிரிக்க each / every, இருவரில் ஒருவருக்கு either / neither, மொத்தத்திற்கு both / all பயன்படுகின்றன.",
        "sample_en": "Either of the two buses goes to the college gate.",
        "sample_ta": "இரண்டு பேருந்துகளில் எதுவும் கல்லூரி வாயிலுக்குச் செல்லும்.",
    },
    "L26": {
        "rule_ta": "Determiner வரிசையில் all my friends போன்று அமைக்க வேண்டும்; அடைமொழியாக வரும்போது hyphen-உடன் ஒருமை (a two-day course) வரும்.",
        "sample_en": "Both my sisters joined a two-day spoken English workshop.",
        "sample_ta": "என் சகோதரிகள் இருவரும் இரண்டு நாள் ஆங்கிலப் பேச்சுப் பயிற்சியில் சேர்ந்தார்கள்.",
    },
    "L27": {
        "rule_ta": "நேரம் & இடத்திற்கு at (குறிப்பிட்ட புள்ளி/நேரம்), on (மேற்பரப்பு/நாள்), in (உள்ளே/மாதம்/வருடம்) மற்றும் இயக்கத்திற்கு through/by/until பயன்படும்.",
        "sample_en": "Meet me at the gate on Monday in the morning.",
        "sample_ta": "திங்கட்கிழமை காலையில் வாயிலில் என்னைச் சந்தியுங்கள்.",
    },
    "L28": {
        "rule_ta": "ஆங்கிலத்தில் சில verb-கள் மற்றும் adjective-களுடன் நிலையான prepositions (listen to, wait for, interested in) சேர்ந்து வரும்.",
        "sample_en": "Please listen to the audio and wait for the reply.",
        "sample_ta": "தயவுசெய்து ஒலியைக் கேட்டுப் பதிலுக்காகக் காத்திருங்கள்.",
    },
    "L29": {
        "rule_ta": "இரண்டை ஒப்பிட comparative (-er / more ... than) மற்றும் பலவற்றில் உயர்ந்ததைக் காட்ட superlative (-est / the most) பயன்படுகின்றன.",
        "sample_en": "This explanation is clearer and more helpful than the old one.",
        "sample_ta": "பழையதை விட இந்த விளக்கம் தெளிவாகவும் பயனுள்ளதாகவும் இருக்கிறது.",
    },
    "L30": {
        "rule_ta": "Adverb-கள் செயலின் முறை, அடிக்கடி நிகழும் தன்மை (often, always) மற்றும் அளவை (too = அளவுக்கு அதிகம், enough = போதுமானது) காட்டும்.",
        "sample_en": "The tea is cool enough to drink now, not too hot.",
        "sample_ta": "தேநீர் இப்போது குடிக்கப் போதுமான அளவு சூடாக இருக்கிறது, அதிக சூடாக இல்லை.",
    },
    "L31": {
        "rule_ta": "திறன் கூற can/could-உம், மரியாதையான கோரிக்கை மற்றும் அனுமதிக்கு Could you / May I / Would you like பயன்படுகின்றன.",
        "sample_en": "Could you speak a little slower, please?",
        "sample_ta": "தயவுசெய்து சற்று மெதுவாகப் பேச முடியுமா?",
    },
    "L32": {
        "rule_ta": "உண்மையான பொதுவிதிக்கு Zero Conditional (If + present, present) மற்றும் சாத்தியமான எதிர்கால நிபந்தனைக்கு First Conditional (If + present, will + verb) பயன்படும்.",
        "sample_en": "If it rains this evening, we will practise indoors.",
        "sample_ta": "இன்று மாலை மழை பெய்தால், நாம் உள்ளே பயிற்சி செய்வோம்.",
    },
    "L33": {
        "rule_ta": "கடந்த காலத்தில் ஒரு செயல் நடந்துகொண்டிருந்தபோது மற்றொரு செயல் குறுக்கிட்டதை was/were + -ing கொண்டு விவரிக்கலாம்.",
        "sample_en": "I was studying grammar when my friend called.",
        "sample_ta": "நான் இலக்கணம் படித்துக் கொண்டிருந்தபோது என் நண்பர் அழைத்தார்.",
    },
    "L34": {
        "rule_ta": "முடிந்த செயலின் தாக்கம் இப்போதும் தொடர்ந்தால் have/has + past participle (Present Perfect) பயன்படுத்துகிறோம்; குறிப்பிட்ட கடந்த நேரத்திற்கு Simple Past வரும்.",
        "sample_en": "She has finished three lessons already this week.",
        "sample_ta": "இந்த வாரத்தில் அவர் ஏற்கனவே மூன்று பாடங்களை முடித்துவிட்டார்.",
    },
    "L35": {
        "rule_ta": "முன்பு தொடங்கி இப்போது வரை தொடரும் செயலின் கால அளவைச் சொல்ல have/has been + verb-ing உடன் since/for பயன்படுத்துகிறோம்.",
        "sample_en": "We have been practising English speaking for forty minutes.",
        "sample_ta": "நாம் நாற்பது நிமிடங்களாக ஆங்கிலம் பேசும் பயிற்சி செய்து கொண்டிருக்கிறோம்.",
    },
    "L36": {
        "rule_ta": "ஒரே verb நிலையைக் குறிக்கும்போது simple (I think = என் கருத்து), சிந்திக்கும் செயலைக் குறிக்கும்போது continuous (I am thinking = யோசிக்கிறேன்) ஆக மாறும்.",
        "sample_en": "I think this tool is useful; I am thinking about using it daily.",
        "sample_ta": "இந்தக் கருவி பயனுள்ளது என நினைக்கிறேன்; இதைத் தினமும் பயன்படுத்தலாமா என்று யோசித்துக்கொண்டிருக்கிறேன்.",
    },
    "L37": {
        "rule_ta": "கடந்த காலத்தில் நடந்த இரண்டு நிகழ்வுகளில் முதலில் முடிந்த நிகழ்வைக் காட்ட had + past participle (Past Perfect) பயன்படும்.",
        "sample_en": "Before the bus arrived, Ravi had bought the ticket.",
        "sample_ta": "பேருந்து வருவதற்கு முன்பே ரவி டிக்கெட் வாங்கியிருந்தார்.",
    },
    "L38": {
        "rule_ta": "எதிர்காலத்தில் குறிப்பிட்ட நேரத்தில் ஒரு செயல் தொடர்ந்து நடந்துகொண்டிருக்கும் என்பதை will be + -ing மூலம் கூறலாம்.",
        "sample_en": "At 7 p.m. tomorrow, I will be attending the online class.",
        "sample_ta": "நாளை மாலை 7 மணிக்கு நான் ஆன்லைன் வகுப்பில் கலந்து கொண்டிருப்பேன்.",
    },
    "L39": {
        "rule_ta": "Verb-ன் வகையைப் பொறுத்து object (transitive) அல்லது complement (linking verb: seem/become) தேவைப்படுவதைச் சரியாக அமைக்க வேண்டும்.",
        "sample_en": "She became a confident speaker after daily practice.",
        "sample_ta": "தினசரி பயிற்சிக்குப் பிறகு அவர் தன்னம்பிக்கையான பேச்சாளராக மாறினார்.",
    },
    "L40": {
        "rule_ta": "அறிவுரை கூற should/ought to, சாத்தியத்திற்கு might, கடந்த பழக்கத்திற்கு used to / would ஆகிய modal அமைப்புகள் உதவுகின்றன.",
        "sample_en": "I used to hesitate, so you should practise aloud every day.",
        "sample_ta": "நான் முன்பு தயங்குவேன், எனவே நீங்கள் தினமும் சத்தமாகப் பயிற்சி செய்ய வேண்டும்.",
    },
    "L41": {
        "rule_ta": "mustn't என்பது தடை (செய்யக்கூடாது), don't have to என்பது கட்டாயம் இல்லை (விருப்பம் இருந்தால் செய்யலாம்) என்ற பெரிய பொருள் வேறுபாட்டைக் கொண்டது.",
        "sample_en": "You don't have to hurry, but you mustn't share your password.",
        "sample_ta": "நீங்கள் அவசரப்படத் தேவையில்லை, ஆனால் உங்கள் கடவுச்சொல்லைப் பகிரக்கூடாது.",
    },
    "L42": {
        "rule_ta": "Independent & dependent clause-களை இணைப்பதன் மூலம் Simple, Compound (and/but/so), Complex (because/although) வாக்கியங்களை அமைக்கலாம்.",
        "sample_en": "Although the task was new, she completed it carefully.",
        "sample_ta": "அந்தப் பணி புதியதாக இருந்தாலும், அவர் அதைக் கவனமாக முடித்தார்.",
    },
    "L43": {
        "rule_ta": "வாக்கியத்தில் கட்டாயமாக வேண்டிய object/complement-ஐயும் கூடுதல் தகவல் தரும் adjunct/adverbial-ஐயும் பிரித்து அடையாளம் காணலாம்.",
        "sample_en": "They painted the door green yesterday.",
        "sample_ta": "அவர்கள் நேற்று கதவிற்குப் பச்சை வண்ணம் பூசினார்கள்.",
    },
    "L44": {
        "rule_ta": "காரணம் (because/since), நோக்கம் (so that), முரண்பாடு (although/whereas) ஆகிய உறவுகளை adverbial clauses மூலம் இணைக்கிறோம்.",
        "sample_en": "Take notes carefully so that you can revise quickly.",
        "sample_ta": "விரைவாகத் திருப்புதல் செய்யும்படி குறிப்புகளைக் கவனமாக எழுதுங்கள்.",
    },
    "L45": {
        "rule_ta": "who/which/that கொண்டு ஒரு பெயரை அடையாளப்படுத்தலாம்; I wonder where... போன்ற embedded questions-ல் statement சொல் வரிசை வரும்.",
        "sample_en": "I know a teacher who explains grammar in Tamil. I wonder where she lives.",
        "sample_ta": "தமிழில் இலக்கணம் விளக்கும் ஒரு ஆசிரியரை எனக்குத் தெரியும். அவர் எங்கே வசிக்கிறார் என்று யோசிக்கிறேன்.",
    },
    "L46": {
        "rule_ta": "செய்பவரை விட செயல் முக்கியமானால் Passive voice (be + past participle) பயன்படுத்தி செயலுக்கு உட்பட்ட பொருளை Subject ஆக்கலாம்.",
        "sample_en": "This report is reviewed every semester by the project guide.",
        "sample_ta": "இந்த அறிக்கை ஒவ்வொரு பருவத்திலும் வழிகாட்டியால் சரிபார்க்கப்படுகிறது.",
    },
    "L47": {
        "rule_ta": "சில verb-களுக்குப் பின் to-infinitive (want to learn) வரும்; சிலவற்றிற்கு -ing (enjoy reading) வரும்; stop போன்றவை பொருளை மாற்றும்.",
        "sample_en": "He stopped to send a message, then resumed walking.",
        "sample_ta": "அவர் ஒரு செய்தி அனுப்புவதற்காக நின்றார், பின்னர் நடக்கத் தொடங்கினார்.",
    },
    "L48": {
        "rule_ta": "give போன்ற verb-களில் இரு வரிசைகளும் (give me a pen / give a pen to me) வரும்; explain உடன் எப்போதும் explain something to someone அமைப்பு வரும்.",
        "sample_en": "She sent me a map and explained the route to me.",
        "sample_ta": "அவர் எனக்கு ஒரு வரைபடத்தை அனுப்பி வழியை எனக்கு விளக்கினார்.",
    },
    "L49": {
        "rule_ta": "தற்போது உண்மையல்லாத கற்பனைச் சூழலுக்கு Second Conditional (If + past simple, would + base verb) பயன்படுகிறது.",
        "sample_en": "If I had more free time, I would read two chapters tonight.",
        "sample_ta": "எனக்கு அதிக ஓய்வு நேரம் இருந்திருந்தால், இன்றிரவு இரண்டு அத்தியாயங்கள் படிப்பேன்.",
    },
    "L50": {
        "rule_ta": "முன்னெச்சரிக்கைக்காகச் செய்வதை in case என்றும், நிபந்தனை நிறைவேறினால் மட்டும் நடப்பதை if / only if என்றும் வேறுபடுத்த வேண்டும்.",
        "sample_en": "Carry a pen in case you need to sign the form.",
        "sample_ta": "படிவத்தில் கையொப்பமிடத் தேவைப்படலாம் என்பதால் ஒரு பேனா எடுத்துச் செல்லுங்கள்.",
    },
    "L51": {
        "rule_ta": "Reflexive pronouns (myself), மரியாதையான indirect questions (Could you tell me where...), மற்றும் உறுதிப்படுத்தும் question tags அமைப்புகளைப் பயன்படுத்துகிறோம்.",
        "sample_en": "Could you tell me when the lab opens? You checked it, didn't you?",
        "sample_ta": "ஆய்வகம் எப்போது திறக்கும் என்று சொல்ல முடியுமா? நீங்கள் அதைப் பார்த்தீர்கள் அல்லவா?",
    },
    "L52": {
        "rule_ta": "உரையாடலை இயல்பாகத் தொடர short answers, echo questions, so do I / neither do I, மற்றும் intonation பயன்படுகின்றன.",
        "sample_en": "You said the train leaves at 6:15, didn't you? — Yes, I did.",
        "sample_ta": "ரயில் 6:15-க்கு புறப்படுகிறது என்று சொன்னீர்கள் அல்லவா? — ஆம், சொன்னேன்.",
    },
    "L53": {
        "rule_ta": "Prefix/Suffix சேர்த்து ஒரே வேரிலிருந்து Noun, Adjective, Verb, Adverb என Word Family வடிவங்களை உருவாக்கலாம்.",
        "sample_en": "Your help was very helpful, though the problem looked helpless at first.",
        "sample_ta": "உங்கள் உதவி மிகவும் பயனுள்ளதாக இருந்தது, முதலில் அந்தச் சிக்கல் தீராதது போலத் தெரிந்தாலும்.",
    },
    "L54": {
        "rule_ta": "lend vs borrow, rise vs raise, say vs tell போன்ற குழப்பம் தரும் சொற்களை அவை object எடுக்குமா இல்லையா என்பதை வைத்துச் சரியாகத் தேர்ந்தெடுக்க வேண்டும்.",
        "sample_en": "Could you lend me a pen? Prices rose after the shop raised costs.",
        "sample_ta": "உங்கள் பேனாவை எனக்குக் கடன் தருவீர்களா? கடை விலையை உயர்த்தியதால் விலைகள் உயர்ந்தன.",
    },
    "L55": {
        "rule_ta": "கடந்த காலத்தில் ஒரு நிகழ்விற்கு முன்பு எவ்வளவு நேரமாக ஒரு செயல் தொடர்ந்தது என்று சொல்ல had been + -ing (Past Perfect Continuous) பயன்படும்.",
        "sample_en": "They had been waiting for an hour before the office opened.",
        "sample_ta": "அலுவலகம் திறப்பதற்கு முன் அவர்கள் ஒரு மணி நேரமாகக் காத்திருந்தார்கள்.",
    },
    "L56": {
        "rule_ta": "எதிர்காலத்தில் ஒரு குறிப்பிட்ட காலக்கெடுவிற்குள் செயல் முடிந்திருக்கும் என்பதை will have + past participle (Future Perfect) மூலம் கூறுகிறோம்.",
        "sample_en": "By noon tomorrow, she will have read all ten pages.",
        "sample_ta": "நாளை மதியத்திற்குள் அவர் பத்துப் பக்கங்களையும் வாசித்து முடித்திருப்பார்.",
    },
    "L57": {
        "rule_ta": "எதிர்காலத்தில் ஒரு குறிப்பிட்ட நேரம் வரை எவ்வளவு காலமாக செயல் தொடர்ந்திருக்கும் என்பதை will have been + -ing மூலம் கூறலாம்.",
        "sample_en": "By next month, Manoj will have been coding this app for six weeks.",
        "sample_ta": "அடுத்த மாதத்திற்குள் மனோஜ் இந்தச் செயலியை ஆறு வாரங்களாக உருவாக்கிக் கொண்டிருப்பார்.",
    },
    "L58": {
        "rule_ta": "Modal verbs, Continuous, மற்றும் Perfect tenses-களிலும் Passive voice (be being / have been + past participle) அமைக்க முடியும்.",
        "sample_en": "The offline content pack has been verified for Windows 11.",
        "sample_ta": "ஆஃப்லைன் பாடத் தொகுப்பு Windows 11-க்காகச் சரிபார்க்கப்பட்டுள்ளது.",
    },
    "L59": {
        "rule_ta": "மற்றவர் சொன்னதைக் கூறும்போது (Reported Speech) காலம் பின்னோக்கி மாறும் (backshift) மற்றும் கேள்விகள் statement சொல் வரிசைக்கு மாறும்.",
        "sample_en": "She asked where I lived and told me to confirm my answer.",
        "sample_ta": "நான் எங்கே வசிக்கிறேன் என்று கேட்டு, என் பதிலை உறுதிப்படுத்தும்படி அவர் கூறினார்.",
    },
    "L60": {
        "rule_ta": "Reporting verbs ஒவ்வொன்றும் குறிப்பிட்ட pattern எடுக்கும்: deny + -ing, promise + to, warn against + -ing.",
        "sample_en": "Meena denied taking the key and promised to check the desk.",
        "sample_ta": "மீனா சாவியை எடுத்ததை மறுத்து, மேசையைப் பார்ப்பதாக உறுதியளித்தார்.",
    },
    "L61": {
        "rule_ta": "முடிந்த கடந்த நிகழ்வு வேறொரு மாதிரி நடந்திருந்தால் என்ன ஆகியிருக்கும் என்று கூற Third Conditional (If + had + V3, would have + V3) பயன்படும்.",
        "sample_en": "If we had checked the bus timing earlier, we would have arrived on time.",
        "sample_ta": "நாம் பேருந்து நேரத்தை முன்பே பார்த்திருந்தால், சரியான நேரத்தில் வந்திருப்போம்.",
    },
    "L62": {
        "rule_ta": "Defining relative clause (comma இல்லாமல் அடையாளம் காட்டும்) மற்றும் Non-defining relative clause (comma-உடன் கூடுதல் தகவல் தரும்) ஆகியவற்றின் பொருள் வேறுபாடு முக்கியம்.",
        "sample_en": "The student who practised daily improved fast; Kavya, who sits near the window, won a prize.",
        "sample_ta": "தினமும் பயிற்சி செய்த மாணவர் விரைவாக முன்னேறினார்; ஜன்னல் அருகே அமரும் காவ்யா பரிசு வென்றார்.",
    },
    "L63": {
        "rule_ta": "Formal நடையில் preposition-ஐ relative pronoun முன்னால் வைக்கலாம் (with whom), மற்றும் முழு clause-ஐயும் comma + which கொண்டு தொடரலாம்.",
        "sample_en": "Choose whichever seat you prefer; the room was quiet, which helped everyone.",
        "sample_ta": "நீங்கள் விரும்பும் எந்த இருக்கையையும் தேர்ந்தெடுக்கவும்; அறை அமைதியாக இருந்தது, அது அனைவருக்கும் உதவியது.",
    },
    "L64": {
        "rule_ta": "Gerund (-ing), To-infinitive, Bare infinitive, மற்றும் Participle வடிவங்கள் verb மற்றும் object pattern-க்கு ஏற்ப மாறும்.",
        "sample_en": "Hearing the bell, the students stopped talking to listen.",
        "sample_ta": "மணி ஓசையைக் கேட்டதும், மாணவர்கள் கேட்பதற்காகப் பேசுவதை நிறுத்தினார்கள்.",
    },
    "L65": {
        "rule_ta": "Phrasal verbs (look up, put off) மற்றும் Causative (have/get something repaired = பிறரைக் கொண்டு செய்வித்தல்) அமைப்புகள் முக்கியம்.",
        "sample_en": "I repaired the mic myself, while Ravi had his laptop cleaned.",
        "sample_ta": "நானே மைக்கைச் சரிசெய்தேன், ரவி தன் லேப்டாப்பைச் சுத்தம் செய்வித்தார்.",
    },
    "L66": {
        "rule_ta": "Separable phrasal verb உடன் pronoun (it, them) வந்தால் கட்டாயம் நடுவில் வைக்க வேண்டும் (put it away); inseparable என்றால் பின்னால் வரும் (look after it).",
        "sample_en": "Please put it away before class and look after it well.",
        "sample_ta": "வகுப்பிற்கு முன் அதை ஒதுக்கி வைத்து, அதை நன்றாகப் பார்த்துக் கொள்ளுங்கள்.",
    },
    "L67": {
        "rule_ta": "கடந்த நிகழ்வைப் பற்றிய ஊகம் (must have / might have + V3) மற்றும் வருத்தம்/மதிப்பீட்டிற்கு (should have + V3) past modals பயன்படுகின்றன.",
        "sample_en": "They must have left early, or they should have messaged us.",
        "sample_ta": "அவர்கள் சீக்கிரமே கிளம்பியிருக்க வேண்டும், அல்லது நமக்குச் செய்தி அனுப்பியிருக்க வேண்டும்.",
    },
    "L68": {
        "rule_ta": "நீளமான subject அல்லது indefinite pronoun (everyone, neither) வரும்போது முக்கிய head noun-க்கு ஏற்ப verb மற்றும் singular they/pronoun agreement சரிபார்க்க வேண்டும்.",
        "sample_en": "Everyone in the two classes has submitted their assignment.",
        "sample_ta": "இரு வகுப்புகளிலும் உள்ள அனைவரும் தங்கள் பயிற்சியைச் சமர்ப்பித்துவிட்டார்கள்.",
    },
    "L69": {
        "rule_ta": "பேச்சாளர்/இடம்/நேரம் மாறும்போது this/that, here/there, now/then (deixis) மற்றும் தெளிவற்ற pronoun reference-ஐத் தெளிவுபடுத்த வேண்டும்.",
        "sample_en": "When Ravi called Arun, Arun was already at work there.",
        "sample_ta": "ரவி அருணை அழைத்தபோது, அருண் ஏற்கனவே அங்கே பணியில் இருந்தார்.",
    },
    "L70": {
        "rule_ta": "Not all (சிலர்/சில மட்டும் இல்லை) மற்றும் None (ஒன்றுமே இல்லை) இடையேயான மறுப்பு எல்லை (Scope of negation) வாக்கியப் பொருளை முழுமையாக மாற்றும்.",
        "sample_en": "Not all the lights were on, meaning at least one light was off.",
        "sample_ta": "எல்லா விளக்குகளும் எரியவில்லை; அதாவது குறைந்தது ஒரு விளக்காவது அணைந்திருந்தது.",
    },
    "L71": {
        "rule_ta": "Gradable vs Non-gradable adjectives (very tired vs absolutely exhausted) மற்றும் The more..., the more... ஒப்பீட்டு அமைப்பைப் பயன்படுத்தலாம்.",
        "sample_en": "The more you practise speaking aloud, the more natural it feels.",
        "sample_ta": "நீங்கள் எவ்வளவுக்கு எவ்வளவு சத்தமாகப் பேசிப் பழகுகிறீர்களோ, அவ்வளவுக்கு அவ்வளவு இயல்பாக உணர்வீர்கள்.",
    },
    "L72": {
        "rule_ta": "Mixed conditional (கடந்த முடிவு -> இன்றைய விளைவு) மற்றும் wish / if only மூலம் உண்மைக்கு மாறான விருப்பங்களைக் கூறலாம்.",
        "sample_en": "If she had taken the morning train, she would be in Coimbatore now.",
        "sample_ta": "அவர் காலை ரயிலில் வந்திருந்தால், இப்போது கோயம்புத்தூரில் இருப்பார்.",
    },
    "L73": {
        "rule_ta": "It's time we started, I'd rather you left early, as if he knew போல past வடிவம் இக்கால/எதிர்கால விருப்பம் அல்லது கற்பனையைக் காட்டும்.",
        "sample_en": "I'd rather we left early today; it's time we tested the build.",
        "sample_ta": "நாம் இன்று சீக்கிரம் கிளம்புவதே நல்லது; build-ஐச் சோதிக்க வேண்டிய நேரமாகிவிட்டது.",
    },
    "L74": {
        "rule_ta": "முக்கிய தகவலை வலியுறுத்த Cleft sentences (It was in June that...), Fronting, மற்றும் Negative Inversion (Never have I seen...) பயன்படுகின்றன.",
        "sample_en": "Never have I heard such a clear Tamil grammar explanation.",
        "sample_ta": "இவ்வளவு தெளிவான தமிழ் இலக்கண விளக்கத்தை நான் கேட்டதே இல்லை.",
    },
    "L75": {
        "rule_ta": "Formal கோரிக்கை மற்றும் பரிந்துரைகளில் mandative subjunctive (that the hall remain open / should remain) பயன்படுத்தப்படுகிறது.",
        "sample_en": "They requested that the library remain open until eight.",
        "sample_ta": "நூலகம் எட்டு மணி வரை திறந்திருக்க வேண்டும் என்று அவர்கள் கோரிக்கை விடுத்தார்கள்.",
    },
    "L76": {
        "rule_ta": "Participle clause-ஐப் பயன்படுத்தி வாக்கியத்தைச் சுருக்கும்போது மறைமுக subject-ம் முதன்மை clause-ன் subject-ம் ஒன்றாக இருப்பதை உறுதி செய்ய வேண்டும்.",
        "sample_en": "Walking into the hall, Manoj noticed the open projector.",
        "sample_ta": "அரங்கிற்குள் நுழைந்த மனோஜ், திறந்திருந்த புரொஜெக்டரைக் கவனித்தார்.",
    },
    "L77": {
        "rule_ta": "முதன்மை clause-லிருந்து வேறுபட்ட subject கொண்ட பின்னணி நிகழ்வை With + noun + participle போன்ற detached clause மூலம் சுருக்கமாக எழுதலாம்.",
        "sample_en": "With the lights switched off, the room felt much cooler.",
        "sample_ta": "விளக்குகள் அணைக்கப்பட்ட நிலையில், அறை மிகவும் குளிர்ச்சியாக இருந்தது.",
    },
    "L78": {
        "rule_ta": "தேவையற்ற சொற்களைத் தவிர்த்து parallelism, discourse markers, ellipsis மற்றும் தெளிவான reference மூலம் பத்தியை நேர்த்தியாக அமைக்கலாம்.",
        "sample_en": "The app explains rules clearly, checks answers fairly, and saves progress locally.",
        "sample_ta": "இந்தச் செயலி விதிகளைத் தெளிவாக விளக்கி, பதில்களை நியாயமாகச் சரிபார்த்து, முன்னேற்றத்தை உள்ளேயே சேமிக்கிறது.",
    },
    "L79": {
        "rule_ta": "முன்பு சொன்ன தகவலை மீண்டும் சொல்லாமல் one/ones, do so, Maya did too போன்ற ellipsis & substitution மூலம் இயல்பாகப் பேசலாம்.",
        "sample_en": "I chose the blue notebook, and Maya did too.",
        "sample_ta": "நான் நீல நிறக் குறிப்பேட்டைத் தேர்ந்தெடுத்தேன், மாயாவும் அவ்வாறே செய்தார்.",
    },
    "L80": {
        "rule_ta": "நீண்ட complex noun phrases-களில் உள்ள premodification, postmodification, மற்றும் nominalisation ஆகியவற்றைப் பிரித்து எளிமைப்படுத்தவும் agreement காக்கவும் வேண்டும்.",
        "sample_en": "The rapid expansion of local voice tutors has helped beginners.",
        "sample_ta": "உள்ளூர் குரல் பயிற்சியாளர்களின் விரைவான வளர்ச்சி ஆரம்பநிலை மாணவர்களுக்கு உதவியுள்ளது.",
    },
    "L81": {
        "rule_ta": "பெயருக்கு அடுத்த தகவல் அடையாளப்படுத்தினால் comma வேண்டாம்; கூடுதல் விவரம் என்றால் paired commas/dashes அவசியம் (Apposition).",
        "sample_en": "Our guest, a local poet, read her new poem.",
        "sample_ta": "நம் விருந்தினரான உள்ளூர் கவிஞர் தன் புதிய கவிதையை வாசித்தார்.",
    },
    "L82": {
        "rule_ta": "தெரிந்த தகவலை முன்னாலும் புதிய முக்கிய தகவலை இறுதியிலும் (end focus) அல்லது anticipatory it கொண்டு அமைப்பது வாசிப்பைத் தெளிவாக்கும்.",
        "sample_en": "It is essential to test offline backups before delivery.",
        "sample_ta": "ஒப்படைப்பதற்கு முன் ஆஃப்லைன் காப்புப்பிரதிகளைச் சோதிப்பது அவசியம்.",
    },
    "L83": {
        "rule_ta": "Seems to have left (முன்பே நடந்த செயல்) vs seems to be waiting (இப்போது தொடரும் செயல்) போன்ற perfect & continuous infinitives கால உறவைக் காட்டும்.",
        "sample_en": "He seems to have finished early, while his friend seems to be waiting.",
        "sample_ta": "அவர் சீக்கிரமே முடித்துவிட்டது போல் தெரிகிறது, அவரது நண்பர் காத்திருப்பது போல் தெரிகிறது.",
    },
    "L84": {
        "rule_ta": "Promise to (முதன்மை subject செய்கிறார்) vs Ask someone to (object செய்கிறார்) மற்றும் raising (seems to / is believed to) அமைப்புகளில் செய்பவரை அறிய வேண்டும்.",
        "sample_en": "Mira promised to call Arun, whereas Mira asked Arun to call.",
        "sample_ta": "மீரா அருணுக்கு அழைப்பதாக உறுதியளித்தாள்; ஆனால் மீரா அருணை அழைக்கச் சொன்னாள்.",
    },
    "L85": {
        "rule_ta": "சூழலுக்கு ஏற்ப hedging (seem to / may), மரியாதை, formal vs informal தொனி மற்றும் சரியான collocation தேர்ந்தெடுக்க வேண்டும்.",
        "sample_en": "The preliminary results seem to support our design.",
        "sample_ta": "தொடக்கக்கட்ட முடிவுகள் நம் வடிவமைப்பை ஆதரிப்பது போல் தெரிகிறது.",
    },
    "L86": {
        "rule_ta": "பேச்சு ஆங்கிலத்தின் contractions, chunks, British/American வேறுபாடுகள் மற்றும் செய்தித் தலைப்புகளை முறையான எழுத்து நடையாக மாற்றத் தெரிய வேண்டும்.",
        "sample_en": "Headline: Mayor to visit library -> Formal: The mayor is expected to visit the library.",
        "sample_ta": "செய்தித் தலைப்பு 'Mayor to visit library' என்பது மேயர் நூலகத்திற்கு வர உள்ளார் என்பதைக் குறிக்கிறது.",
    },
    "L87": {
        "rule_ta": "Sentence fragments, comma splices, colon, semicolon, quotation marks மற்றும் spelling பிழைகளைத் திருத்தி வாசிப்புத் தெளிவை மேம்படுத்த வேண்டும்.",
        "sample_en": "She completed the test; then, she reviewed her mistakes carefully.",
        "sample_ta": "அவர் தேர்வை முடித்தார்; பின்னர், தன் தவறுகளைக் கவனமாகச் சரிபார்த்தார்.",
    },
}
