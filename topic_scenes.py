"""
Topic Scenes & Complete 10-Video Production Scripts
Contains the user's 10 verbatim historical voice-over scripts + SEO metadata +
dedicated Show-Don't-Tell 3D Blender environments, unlit diagrams/maps/signs,
costumed 2D toon cast, and glitch-free Root-parented beat choreography.
"""

import os
from typing import Dict, Any, List, Tuple
from PIL import Image, ImageDraw, ImageFont
import toon_cast


def _draw_poster(
    path: str,
    bg: Tuple[int, int, int],
    border: Tuple[int, int, int],
    lines: List[Tuple[str, Tuple[int, int, int], int]],
    accent_bars: bool = False,
):
    """Generates a crisp 640x360 unlit painted sign/diagram PNG."""
    W, H = 640, 360
    im = Image.new("RGBA", (W, H), bg + (255,))
    d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([10, 10, W - 10, H - 10], radius=20, outline=border + (255,), width=12)
    if accent_bars:
        d.rectangle([28, H - 54, W - 28, H - 30], fill=border + (255,))

    font_path = r"C:\Windows\Fonts\impact.ttf"
    if not os.path.exists(font_path):
        font_path = r"C:\Windows\Fonts\arialbd.ttf"

    y_cur = 38
    for text, col, sz in lines:
        try:
            fnt = ImageFont.truetype(font_path, sz) if os.path.exists(font_path) else ImageFont.load_default()
        except Exception:
            fnt = ImageFont.load_default()
        bb = d.textbbox((0, 0), text, font=fnt)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        d.text(((W - tw) // 2, y_cur), text, fill=col + (255,), font=fnt)
        y_cur += th + 22
    im.save(path)


def get_custom_10_scripts() -> List[Dict[str, Any]]:
    """Returns the user's 10 complete scripts verbatim with tuned YouTube Shorts metadata."""
    raw_specs = [
        {
            "id": "topic_01_cleopatra_pyramid",
            "topic_key": "cleopatra",
            "title": "Cleopatra and the Great Pyramid",
            "suggested_title": "Cleopatra Lived Closer to the Moon Landing Than the Great Pyramid! #Shorts",
            "style": "tall_tale_3d",
            "hook": "Cleopatra lived closer to the first Moon landing than to the building of the Great Pyramid. Here’s how that can be true.",
            "setting": "The Great Pyramid at Giza was built for Pharaoh Khufu around 4,500 years ago. Cleopatra VII lived much later, ruling Egypt in the first century BCE. And Apollo 11 landed on the Moon in 1969.",
            "escalation": "Count the years: more time separates Cleopatra from the pyramid builders than separates Cleopatra from the Moon landing. By the time she was queen, the pyramids had already stood for thousands of years. They were ancient monuments even to her.",
            "mystery": "",
            "pivot": "Cleopatra’s world was also very different from the Egypt of the pyramid age. She lived during the rise of Rome, spoke Greek as part of the Ptolemaic ruling dynasty, and became Egypt’s last active pharaoh.",
            "payoff": "So when we picture Cleopatra beside the pyramids, remember: she wasn’t living in the same era as the people who built them. To her, those giant monuments were already deep history.",
            "citations": "Egypt Ministry of Tourism and Antiquities; NASA Apollo 11 Overview; LiveScience Egyptian Civilization",
            "tags": ["Cleopatra", "Great Pyramid", "Ancient Egypt", "Moon Landing", "Timeline Facts", "History", "Shorts"],
            "sources_urls": [
                "https://egymonuments.gov.eg/monuments/the-great-pyramid/",
                "https://www.nasa.gov/wp-content/uploads/static/history/alsj/a11/a11ov.html",
                "https://www.livescience.com/55578-egyptian-civilization.html",
            ],
        },
        {
            "id": "topic_02_tunguska_asteroid",
            "topic_key": "tunguska",
            "title": "The Asteroid That Flattened a Siberian Forest",
            "suggested_title": "The 1908 Siberian Explosion That Flattened a Forest With Zero Crater #Shorts",
            "style": "night_file_3d",
            "hook": "An explosion over Siberia flattened a forest—and left no crater. So what hit the ground?",
            "setting": "On the morning of June 30, 1908, people in a remote part of Siberia saw a brilliant fireball cross the sky. Then came a tremendous blast. Witnesses far from the site reported a flash and a shockwave; closer to the explosion, people and buildings were knocked down.",
            "escalation": "The blast flattened millions of trees across a huge area. But when researchers finally reached the region, they found no impact crater and no confirmed large fragment from the object.",
            "mystery": "",
            "pivot": "That’s because the leading explanation is that a space rock broke apart high in the atmosphere. Its blast wave and heat did the damage before it could reach the ground. The remote location made the event difficult to investigate: the first successful scientific expedition arrived nearly two decades later.",
            "payoff": "The Tunguska event is a reminder that an asteroid doesn’t need to leave a crater to be dangerous. Sometimes the explosion happens in the sky—and the forest below tells the story.",
            "citations": "NASA History: 115 Years Ago — The Tunguska Asteroid Impact Event",
            "tags": ["Tunguska", "Asteroid", "Siberia 1908", "Space History", "NASA", "History", "Shorts"],
            "sources_urls": ["https://www.nasa.gov/history/115-years-ago-the-tunguska-asteroid-impact-event/"],
        },
        {
            "id": "topic_03_boston_molasses",
            "topic_key": "molasses",
            "title": "Boston's Deadly Wave of Molasses",
            "suggested_title": "Boston's Deadly 1919 Wave of Molasses Flooded the City #Shorts",
            "style": "tall_tale_3d",
            "hook": "A wave of molasses rushed through Boston—and it was deadly.",
            "setting": "On January 15, 1919, a large storage tank burst in the city’s North End. It released about 2.3 million gallons of molasses into nearby streets. The surge damaged buildings, swept away structures, and trapped people and horses in the thick liquid and debris.",
            "escalation": "Rescuers arrived quickly, but moving through the molasses was difficult. The disaster killed 21 people and injured around 150. It became known as the Great Molasses Flood.",
            "mystery": "",
            "pivot": "The company that owned the tank argued that sabotage had caused the explosion. Victims’ families and others challenged that explanation. After years of legal proceedings and testimony, the court found the company responsible. The tank had been poorly built and inadequately inspected.",
            "payoff": "This wasn’t just a freak accident involving an unusual substance. It was a warning about the consequences of storing enormous amounts of material in a crowded neighborhood without proper safety checks. And for months afterward, people in the area reportedly still noticed the smell of molasses.",
            "citations": "History.com: The Great Molasses Flood of 1919",
            "tags": ["Great Molasses Flood", "Boston 1919", "Weird History", "Disaster History", "History", "Shorts"],
            "sources_urls": ["https://www.history.com/articles/the-great-molasses-flood-of-1919"],
        },
        {
            "id": "topic_04_viking_helmets",
            "topic_key": "vikings",
            "title": "Vikings Probably Didn't Wear Horned Helmets",
            "suggested_title": "Vikings Never Wore Horned Helmets — Here's Where the Myth Started #Shorts",
            "style": "tall_tale_3d",
            "hook": "That horned Viking helmet you’ve seen in movies? There’s no good evidence that Viking warriors wore one.",
            "setting": "Archaeologists have found only one complete helmet that can be confidently identified as Viking-era. It was discovered in Norway and dates to around the 10th century. It has an iron cap and protection for the face—but no horns.",
            "escalation": "So how did the horned helmet become part of the Viking image? The look became popular much later. In the 1800s, artists began showing Vikings with horned headgear. Then a costume designer used horned helmets in a famous opera production, helping the image spread even further.",
            "mystery": "",
            "pivot": "There were horned helmets in ancient Europe, but they came from periods before the Viking Age, and they may have been used for ceremonies. That’s not proof that Viking fighters wore them into battle.",
            "payoff": "It makes sense that the image stuck: horns look dramatic on screen. But the archaeological evidence points to a different picture. The famous horned Viking helmet says more about modern costume design than Viking warfare.",
            "citations": "History.com: Did Vikings Really Wear Horned Helmets?",
            "tags": ["Vikings", "Viking Helmet", "History Myths", "Gjermundbu", "Archaeology", "History", "Shorts"],
            "sources_urls": ["https://www.history.com/articles/did-vikings-really-wear-horned-helmets"],
        },
        {
            "id": "topic_05_mary_anning",
            "topic_key": "anning",
            "title": "The Teenager Who Uncovered an Ancient Sea Reptile",
            "suggested_title": "At Age 12, She Uncovered a 200-Million-Year-Old Sea Reptile #Shorts",
            "style": "tall_tale_3d",
            "hook": "When Mary Anning was about 12, she helped uncover a fossil that changed how people imagined life in the distant past.",
            "setting": "Mary lived near Lyme Regis, on England’s southern coast, where storms and erosion exposed fossils in the cliffs. Her brother Joseph found a large fossil skull. Mary then worked to uncover the rest of the skeleton. It turned out to be an enormous marine reptile, about five metres long.",
            "escalation": "The animal was an ichthyosaur. It lived around 200 million years ago, long before humans existed. At the time, scientists were still trying to understand what fossils meant. The idea that entire kinds of animals had once lived and then gone extinct was still gaining acceptance.",
            "mystery": "",
            "pivot": "Mary went on to find, prepare, and sell remarkable fossils, including important ichthyosaur and plesiosaur specimens. Her work helped scientists study prehistoric life, but she was often left out of the recognition given to the men who wrote about her discoveries.",
            "payoff": "Today, Mary Anning is remembered as a pioneering fossil hunter. The cliffs near her home helped reveal a world that had vanished millions of years before her own.",
            "citations": "Natural History Museum: Mary Anning — Unsung Hero",
            "tags": ["Mary Anning", "Ichthyosaur", "Fossils", "Paleontology", "Unsung Heroes", "History", "Shorts"],
            "sources_urls": ["https://www.nhm.ac.uk/discover/mary-anning-unsung-hero.html"],
        },
        {
            "id": "topic_06_1904_marathon",
            "topic_key": "marathon",
            "title": "The Olympic Marathon With a Car Ride",
            "suggested_title": "The 1904 Olympic Marathon Winner Took a Car Ride & Rat Poison! #Shorts",
            "style": "tall_tale_3d",
            "hook": "The first runner to cross the finish line in the 1904 Olympic marathon had taken a ride in a car.",
            "setting": "Fred Lorz ran part of the race, became exhausted, and dropped out. He then rode toward the stadium in a car. When the car broke down, he ran the final stretch and crossed the finish line first. Officials discovered what had happened and disqualified him. Thomas Hicks was declared the winner.",
            "escalation": "But Hicks’s race was strange in its own way. The marathon took place in severe heat on dusty roads, and only one water station was set up. During the race, Hicks was given brandy and strychnine sulphate, which was being used as a stimulant at the time. He was so exhausted that he had to be helped across the finish line.",
            "mystery": "",
            "pivot": "Eighteen of the 32 runners dropped out. The conditions and the bizarre incidents made the race one of the most controversial in Olympic history.",
            "payoff": "So the 1904 marathon wasn’t just a test of endurance. It became a cautionary tale about poor planning, dangerous conditions, and the need for rules in sport.",
            "citations": "International Olympic Committee: The Strange Case of the St Louis 1904 Marathon",
            "tags": ["1904 Olympics", "St Louis Marathon", "Weird History", "Sports History", "Olympics", "History", "Shorts"],
            "sources_urls": ["https://www.olympics.com/ioc/news/the-strange-case-of-the-st-louis-1904-marathon"],
        },
        {
            "id": "topic_07_antikythera",
            "topic_key": "antikythera",
            "title": "The Ancient Greek Machine That Predicted Eclipses",
            "suggested_title": "A 2,000-Year-Old Shipwreck Hid an Ancient Greek Eclipse Calculator #Shorts",
            "style": "night_file_3d",
            "hook": "A shipwreck hid a machine that could track the sky—and it was built more than 2,000 years ago.",
            "setting": "In 1901, divers exploring an ancient shipwreck near the Greek island of Antikythera found a lump of corroded bronze. It didn’t look like much. But inside the broken fragments were traces of a complicated system of gears.",
            "escalation": "The device is now called the Antikythera mechanism. Researchers have found that it could model astronomical cycles, track the movements of celestial bodies, and predict eclipses. In other words, it worked like a mechanical calculator for the heavens.",
            "mystery": "",
            "pivot": "We don’t know exactly who built it, where it was made, or who used it. But the mechanism shows that some ancient Greek engineers could create intricate instruments for studying the sky. For centuries, it lay underwater, broken into pieces. Once recovered, it took generations of research to understand what it could do.",
            "payoff": "Even now, scientists continue examining the fragments. It’s a remarkable reminder that ancient technology could be far more sophisticated than we might expect.",
            "citations": "Smithsonian National Museum of American History: Antikythera Mechanism",
            "tags": ["Antikythera Mechanism", "Ancient Greece", "Shipwreck", "Ancient Technology", "Astronomy", "History", "Shorts"],
            "sources_urls": ["https://americanhistory.si.edu/collections/object/nmah_1818245"],
        },
        {
            "id": "topic_08_roman_concrete",
            "topic_key": "concrete",
            "title": "Why Some Roman Concrete Can Repair Cracks",
            "suggested_title": "Why Ancient Roman Concrete Can Seal Its Own Cracks #Shorts",
            "style": "tall_tale_3d",
            "hook": "Some Roman concrete may be able to help seal its own cracks—and scientists are studying how.",
            "setting": "Roman structures have survived for centuries, including buildings and harbor structures exposed to water and weather. In 2023, researchers examined ancient concrete samples and found tiny, bright fragments of lime in the material. These fragments had often been treated as evidence of poor mixing.",
            "escalation": "The research team proposed another possibility: the lime pieces could help the concrete repair itself. If water enters a crack, it may react with the lime and form new material that fills part of the gap.",
            "mystery": "",
            "pivot": "That doesn’t mean every Roman structure is indestructible, or that all Roman concrete was made the same way. The recipe and ingredients varied. The proposed repair process comes from studying specific samples, and researchers are still investigating exactly how it worked.",
            "payoff": "But it does give us a fascinating clue: what looked like a flaw in the ancient material may have helped some concrete last longer. Sometimes the secret to an old structure isn’t a hidden chamber. It’s in the material itself.",
            "citations": "MIT News (2023): Riddle Solved — Why Roman Concrete Was So Durable",
            "tags": ["Roman Concrete", "Ancient Rome", "MIT Science", "Architecture", "Engineering", "History", "Shorts"],
            "sources_urls": ["https://news.mit.edu/2023/roman-concrete-durability-lime-casts-0106"],
        },
        {
            "id": "topic_09_great_stink",
            "topic_key": "stink",
            "title": "London's Great Stink Helped Reshape the City",
            "suggested_title": "London's 1858 'Great Stink' Forced Parliament to Rebuild the City #Shorts",
            "style": "night_file_3d",
            "hook": "In 1858, the smell of the River Thames became so terrible that even members of Parliament couldn’t ignore it.",
            "setting": "Raw sewage was flowing into the river. That summer, hot weather made the smell even worse. The stench became known as the Great Stink, and it reached the Houses of Parliament, which stood beside the Thames.",
            "escalation": "London had struggled with sewage and disease for years. Repeated cholera outbreaks had raised concerns about public health, but the crisis was difficult to solve. The Great Stink made the problem impossible for lawmakers to avoid.",
            "mystery": "",
            "pivot": "Engineer Joseph Bazalgette led a major project to build new sewers that intercepted sewage and carried it away from central London. The system took years to complete, but it transformed how the city managed waste.",
            "payoff": "The Great Stink didn’t create London’s sanitation problem. It forced people in power to confront it. A river’s smell helped push forward one of the city’s most important public works projects. Sometimes a turning point in history begins with a battle or a speech. This one began with an unbearable smell.",
            "citations": "UK Parliament Archives: Great Stink Reference & London Sewer System",
            "tags": ["Great Stink 1858", "Victorian London", "Joseph Bazalgette", "River Thames", "History", "Shorts"],
            "sources_urls": [
                "https://www.parliament.uk/globalassets/documents/publications-records/house-of-lords-publications/hansard-bound-volumes/hlbv783index.pdf",
                "https://publications.parliament.uk/pa/cm200506/cmselect/cmenvaud/1452/1452.pdf",
            ],
        },
        {
            "id": "topic_10_oxford_tenochtitlan",
            "topic_key": "oxford",
            "title": "Oxford Was Teaching Before Tenochtitlan Was Founded",
            "suggested_title": "Oxford Was Teaching Before the Aztec Capital Even Existed! #Shorts",
            "style": "tall_tale_3d",
            "hook": "When Oxford was already teaching students, the Mexica capital of Tenochtitlan had not yet been founded.",
            "setting": "The University of Oxford has no single confirmed founding date. But Oxford says teaching existed there in some form by 1096. More than two centuries later, around 1325, the Mexica people founded Tenochtitlan on an island in Lake Texcoco. The city became the capital of the Aztec Empire and stood where Mexico City is today.",
            "escalation": "The Mexica origin story says they were guided to the site by a sign: an eagle perched on a cactus. The island location brought challenges, but the Mexica built a remarkable city there, with causeways, canals, and a vast central temple complex.",
            "mystery": "",
            "pivot": "This comparison isn’t about one place being more advanced than another. It shows how different histories unfolded at the same time. While students were learning in medieval Oxford, a great city was just beginning to rise in the Valley of Mexico.",
            "payoff": "History doesn’t move on one timeline. Across the world, people were building, learning, and shaping societies in different ways.",
            "citations": "University of Oxford History; National Geographic: Tenochtitlan",
            "tags": ["Oxford University", "Tenochtitlan", "Aztec Empire", "History Timeline", "History Facts", "History", "Shorts"],
            "sources_urls": [
                "https://www.ox.ac.uk/about/the-university/history",
                "https://education.nationalgeographic.org/resource/tenochtitlan/",
            ],
        },
    ]

    out = []
    for sp in raw_specs:
        parts = [sp["hook"], sp["setting"], sp["escalation"], sp["pivot"], sp["payoff"]]
        full_narration = " ".join(p.strip() for p in parts if p.strip())
        src_lines = "\n".join(f"• {u}" for u in sp["sources_urls"])
        desc = (
            f"{sp['hook']}\n\n"
            f"{sp['escalation']}\n\n"
            f"📚 Sources:\n{src_lines}\n\n"
            f"🔔 Subscribe for daily animated history facts!\n\n"
            + " ".join(f"#{t.replace(' ', '')}" for t in sp["tags"])
        )
        out.append({
            "id": sp["id"],
            "topic_key": sp["topic_key"],
            "title": sp["title"],
            "style": sp["style"],
            "hook": sp["hook"],
            "setting": sp["setting"],
            "escalation": sp["escalation"],
            "mystery": sp["mystery"],
            "pivot": sp["pivot"],
            "payoff": sp["payoff"],
            "loop_outro": "",
            "full_narration": full_narration,
            "narration_speed": 1.07,
            "est_duration": "1:05",
            "word_count": len(full_narration.split()),
            "citations": sp["citations"],
            "suggested_title": sp["suggested_title"],
            "suggested_desc": desc,
            "tags": sp["tags"],
            "voice_preset": "kokoro_studio",
        })
    return out


def prepare_topic_signs(tex_dir: str, topic_key: str) -> Dict[str, str]:
    """Generates unlit story-specific maps, plaques, and diagrams for the given topic."""
    os.makedirs(tex_dir, exist_ok=True)
    signs: Dict[str, str] = {}

    if topic_key == "cleopatra":
        p1 = os.path.join(tex_dir, "sign_cleo_timeline.png")
        _draw_poster(p1, (38, 30, 52), (235, 194, 88), [
            ("GREAT PYRAMID: ~2560 BCE", (255, 224, 130), 42),
            ("CLEOPATRA VII: ~30 BCE", (255, 255, 255), 44),
            ("APOLLO 11 MOON: 1969 CE", (140, 220, 255), 42),
        ], accent_bars=True)
        p2 = os.path.join(tex_dir, "sign_cleo_math.png")
        _draw_poster(p2, (24, 34, 62), (242, 210, 112), [
            ("PYRAMID -> CLEO: 2,530 YRS", (255, 148, 120), 40),
            ("CLEO -> MOON: 1,999 YRS", (145, 245, 165), 42),
            ("CLOSER TO APOLLO 11!", (255, 232, 115), 46),
        ])
        signs["sign_main"] = p1
        signs["sign_sub"] = p2

    elif topic_key == "tunguska":
        p1 = os.path.join(tex_dir, "sign_tunguska_map.png")
        _draw_poster(p1, (34, 42, 38), (238, 186, 94), [
            ("SIBERIA • JUNE 30, 1908", (255, 238, 185), 44),
            ("MILLIONS OF TREES DOWN", (255, 128, 96), 40),
            ("IMPACT CRATER: ZERO", (150, 235, 255), 46),
        ])
        p2 = os.path.join(tex_dir, "sign_tunguska_airburst.png")
        _draw_poster(p2, (32, 28, 46), (255, 165, 82), [
            ("AIRBURST IN SKY", (255, 215, 110), 50),
            ("SHOCKWAVE HIT FOREST", (255, 255, 255), 42),
            ("FIRST EXPEDITION: +20 YRS", (165, 230, 175), 38),
        ])
        signs["sign_main"] = p1
        signs["sign_sub"] = p2

    elif topic_key == "molasses":
        p1 = os.path.join(tex_dir, "sign_molasses_tank.png")
        _draw_poster(p1, (54, 34, 24), (232, 190, 118), [
            ("BOSTON NORTH END • 1919", (255, 235, 200), 44),
            ("2.3 MILLION GALLONS", (255, 175, 92), 48),
            ("MOLASSES STORAGE TANK", (240, 240, 240), 40),
        ])
        p2 = os.path.join(tex_dir, "sign_molasses_court.png")
        _draw_poster(p2, (42, 34, 38), (226, 186, 110), [
            ("GREAT MOLASSES FLOOD", (255, 215, 110), 44),
            ("21 KILLED • 150 INJURED", (255, 112, 98), 44),
            ("COURT: POOR SAFETY CHECKS", (255, 255, 255), 38),
        ])
        signs["sign_main"] = p1
        signs["sign_sub"] = p2

    elif topic_key == "vikings":
        p1 = os.path.join(tex_dir, "sign_viking_real.png")
        _draw_poster(p1, (38, 44, 54), (218, 186, 108), [
            ("GJERMUNDBU HELMET", (255, 235, 175), 48),
            ("10TH CENTURY NORWAY", (255, 255, 255), 40),
            ("REAL VIKING IRON: NO HORNS", (145, 240, 165), 40),
        ])
        p2 = os.path.join(tex_dir, "sign_viking_opera.png")
        _draw_poster(p2, (92, 26, 32), (242, 202, 108), [
            ("1800s OPERA COSTUMES", (255, 224, 122), 46),
            ("INVENTED THE HORNS!", (255, 255, 255), 48),
            ("NOT VIKING WARFARE", (255, 160, 145), 42),
        ])
        signs["sign_main"] = p1
        signs["sign_sub"] = p2

    elif topic_key == "anning":
        p1 = os.path.join(tex_dir, "sign_anning_cliff.png")
        _draw_poster(p1, (44, 52, 62), (234, 204, 134), [
            ("LYME REGIS • AGE 12", (255, 228, 142), 46),
            ("5-METRE SEA REPTILE", (255, 255, 255), 44),
            ("ICHTHYOSAUR • 200M YRS", (140, 225, 255), 42),
        ])
        p2 = os.path.join(tex_dir, "sign_anning_museum.png")
        _draw_poster(p2, (46, 36, 32), (228, 188, 98), [
            ("MARY ANNING (1799-1847)", (255, 225, 128), 44),
            ("PROVED EXTINCTION WAS REAL", (255, 255, 255), 38),
            ("FOSSIL PIONEER", (150, 240, 170), 48),
        ])
        signs["sign_main"] = p1
        signs["sign_sub"] = p2

    elif topic_key == "marathon":
        p1 = os.path.join(tex_dir, "sign_1904_race.png")
        _draw_poster(p1, (238, 228, 202), (178, 44, 44), [
            ("1904 OLYMPIC MARATHON", (38, 34, 46), 46),
            ("ST. LOUIS • 1 WATER STOP", (188, 42, 42), 42),
            ("FRED LORZ TOOK A CAR!", (36, 82, 152), 42),
        ])
        p2 = os.path.join(tex_dir, "sign_1904_winner.png")
        _draw_poster(p2, (38, 46, 36), (234, 198, 88), [
            ("STRYCHNINE + BRANDY", (255, 122, 102), 48),
            ("LORZ DISQUALIFIED", (255, 232, 135), 46),
            ("HICKS CARRIED OVER LINE", (255, 255, 255), 38),
        ])
        signs["sign_main"] = p1
        signs["sign_sub"] = p2

    elif topic_key == "antikythera":
        p1 = os.path.join(tex_dir, "sign_anti_wreck.png")
        _draw_poster(p1, (20, 48, 66), (222, 182, 92), [
            ("ANTIKYTHERA • 1901", (255, 225, 125), 48),
            ("2,000-YEAR-OLD GEARS", (255, 255, 255), 44),
            ("BRONZE SKY CALCULATOR", (145, 235, 255), 42),
        ])
        p2 = os.path.join(tex_dir, "sign_anti_eclipse.png")
        _draw_poster(p2, (24, 24, 48), (242, 198, 86), [
            ("PREDICTED ECLIPSES", (255, 225, 118), 48),
            ("TRACKED SUN & MOON", (255, 255, 255), 44),
            ("ANCIENT GREEK GENIUS", (165, 235, 175), 42),
        ])
        signs["sign_main"] = p1
        signs["sign_sub"] = p2

    elif topic_key == "concrete":
        p1 = os.path.join(tex_dir, "sign_conc_sample.png")
        _draw_poster(p1, (48, 46, 44), (230, 196, 122), [
            ("ROMAN CONCRETE • 2,000 YRS", (255, 232, 165), 42),
            ("TINY WHITE LIME CLASTS", (255, 255, 255), 42),
            ("NOT A FLAW — SELF-HEALING!", (145, 240, 165), 40),
        ])
        p2 = os.path.join(tex_dir, "sign_conc_heal.png")
        _draw_poster(p2, (28, 42, 62), (145, 220, 255), [
            ("WATER ENTERS CRACK", (135, 220, 255), 46),
            ("REACTS WITH LIME", (255, 245, 195), 46),
            ("FILLS & SEALS THE GAP!", (155, 245, 165), 44),
        ])
        signs["sign_main"] = p1
        signs["sign_sub"] = p2

    elif topic_key == "stink":
        p1 = os.path.join(tex_dir, "sign_stink_1858.png")
        _draw_poster(p1, (44, 52, 34), (195, 225, 112), [
            ("LONDON • SUMMER 1858", (255, 238, 175), 46),
            ("THE GREAT STINK", (195, 245, 115), 54),
            ("SEWAGE REACHED PARLIAMENT", (255, 255, 255), 36),
        ])
        p2 = os.path.join(tex_dir, "sign_stink_sewer.png")
        _draw_poster(p2, (48, 36, 32), (228, 186, 108), [
            ("JOSEPH BAZALGETTE", (255, 224, 125), 48),
            ("INTERCEPTOR SEWERS", (255, 255, 255), 44),
            ("REBUILT MODERN LONDON", (150, 240, 175), 42),
        ])
        signs["sign_main"] = p1
        signs["sign_sub"] = p2

    elif topic_key == "oxford":
        p1 = os.path.join(tex_dir, "sign_oxford_1096.png")
        _draw_poster(p1, (42, 36, 54), (228, 194, 108), [
            ("OXFORD TEACHING: 1096", (255, 226, 128), 46),
            ("TENOCHTITLAN: 1325", (155, 245, 165), 46),
            ("200+ YEARS EARLIER!", (255, 255, 255), 42),
        ])
        p2 = os.path.join(tex_dir, "sign_oxford_aztec.png")
        _draw_poster(p2, (28, 56, 52), (242, 198, 92), [
            ("LAKE TEXCOCO • 1325", (255, 228, 130), 46),
            ("EAGLE ON A CACTUS", (255, 255, 255), 46),
            ("AZTEC EMPIRE CAPITAL", (255, 175, 105), 42),
        ])
        signs["sign_main"] = p1
        signs["sign_sub"] = p2

    return signs


def prepare_topic_cast(cast_dir: str, topic_key: str) -> Dict[str, Any]:
    """Builds topic-authentic costumed 2D toon cast sprites for any of the 10 stories."""
    os.makedirs(cast_dir, exist_ok=True)
    sprites: Dict[str, Any] = {}

    if topic_key == "cleopatra":
        sp_kw = dict(jacket="#f2ebe0", pants="#d4a441", hat="egypt_crown", belt="#e6be4c", prop="scroll", facing=1, seed=101)
        c1_kw = dict(jacket="#f0ece4", pants="#d9c6a3", hat="hair", sash="#b83b3b", facing=-1, seed=102)
        c2_kw = dict(jacket="#eef0f4", pants="#c8cdd4", hat="astronaut", belt="#3f6fb5", facing=1, seed=103)
    elif topic_key == "tunguska":
        sp_kw = dict(jacket="#5a4a3a", pants="#322d28", hat="cap", vest="#3c3228", prop="magnifying", facing=1, seed=201)
        c1_kw = dict(jacket="#4a5e48", pants="#2e342d", hat="fedora", tie="#8e3b46", facing=-1, seed=202)
        c2_kw = dict(jacket="#6b4432", pants="#343a48", hat="hair", glasses=True, prop="scroll", facing=1, seed=203)
    elif topic_key == "molasses":
        sp_kw = dict(jacket="#3b4d6b", pants="#242936", hat="fedora", vest="#28354a", tie="#8e3b46", facing=1, seed=301)
        c1_kw = dict(jacket="#7a5a3c", pants="#34302a", hat="cap", facing=-1, seed=302)
        c2_kw = dict(jacket="#2d2b36", pants="#1f1e26", hat="hair", glasses=True, tie="#d4a441", facing=1, seed=303)
    elif topic_key == "vikings":
        sp_kw = dict(jacket="#6b4b38", pants="#3d352e", hat="viking_horn", belt="#3a281d", facing=1, seed=401)
        c1_kw = dict(jacket="#4c5c4a", pants="#343a32", hat="viking_real", belt="#2b2620", facing=-1, seed=402)
        c2_kw = dict(jacket="#8c3b4a", pants="#2d2638", hat="tophat", vest="#59222d", prop="scroll", facing=1, seed=403)
    elif topic_key == "anning":
        sp_kw = dict(jacket="#8c5448", pants="#3d3230", hat="hair_bob", build="kid", prop="chisel", facing=1, seed=501)
        c1_kw = dict(jacket="#4e624a", pants="#343a48", hat="cap", facing=-1, seed=502)
        c2_kw = dict(jacket="#323846", pants="#22252e", hat="tophat", glasses=True, prop="magnifying", facing=1, seed=503)
    elif topic_key == "marathon":
        sp_kw = dict(jacket="#ece8dc", pants="#3f6fb5", hat="hair", belt="#b83b3b", facing=1, seed=601)
        c1_kw = dict(jacket="#f2ece0", pants="#b83b3b", hat="cap", prop="bottle", facing=-1, seed=602)
        c2_kw = dict(jacket="#3b4252", pants="#242936", hat="tophat", prop="trophy", facing=1, seed=603)
    elif topic_key == "antikythera":
        sp_kw = dict(jacket="#3d5a6e", pants="#283844", hat="cap", glasses=True, prop="magnifying", facing=1, seed=701)
        c1_kw = dict(jacket="#e8e0cf", pants="#c2b294", hat="hair", sash="#3f6fb5", prop="scroll", facing=-1, seed=702)
        c2_kw = dict(jacket="#52645a", pants="#2e3832", hat="fedora", facing=1, seed=703)
    elif topic_key == "concrete":
        sp_kw = dict(jacket="#efeae0", pants="#b83b3b", hat="helmet", sash="#d4a441", facing=1, seed=801)
        c1_kw = dict(jacket="#46628a", pants="#2d3442", hat="hair", glasses=True, prop="magnifying", facing=-1, seed=802)
        c2_kw = dict(jacket="#7a624a", pants="#3a3228", hat="cap", prop="chisel", facing=1, seed=803)
    elif topic_key == "stink":
        sp_kw = dict(jacket="#2d323e", pants="#1f222a", hat="tophat", tie="#8e3b46", prop="scroll", facing=1, seed=901)
        c1_kw = dict(jacket="#4e5848", pants="#343a32", hat="fedora", facing=-1, seed=902)
        c2_kw = dict(jacket="#6e4a38", pants="#322824", hat="cap", facing=1, seed=903)
    else:  # oxford
        sp_kw = dict(jacket="#2d3242", pants="#222530", hat="scholar_cap", tie="#b83b3b", prop="book", facing=1, seed=1001)
        c1_kw = dict(jacket="#428268", pants="#c85a38", hat="crown", sash="#e6be4c", facing=-1, seed=1002)
        c2_kw = dict(jacket="#6b5240", pants="#34302a", hat="cap", facing=1, seed=1003)

    # Steady pose banks (no mid-word arm strobing!)
    p_sp = sp_kw.get("prop")
    sp_base = {k: v for k, v in sp_kw.items() if k != "prop"}
    sprites["hero"] = {
        "closed":     toon_cast.render_character_card(os.path.join(cast_dir, "hero_closed.png"), expr="neutral", mouth_override="dash", prop=p_sp, **sp_base),
        "talk_s":     toon_cast.render_character_card(os.path.join(cast_dir, "hero_talk_s.png"), expr="neutral", mouth_override="talk_small", prop=p_sp, **sp_base),
        "talk_o":     toon_cast.render_character_card(os.path.join(cast_dir, "hero_talk_o.png"), expr="neutral", mouth_override="talk_o", prop=p_sp, **sp_base),
        "talk_w":     toon_cast.render_character_card(os.path.join(cast_dir, "hero_talk_w.png"), expr="smile",   mouth_override="talk_wide", prop=p_sp, **sp_base),
        "half_blink": toon_cast.render_character_card(os.path.join(cast_dir, "hero_hblk.png"),   expr="neutral", half_blink=True, mouth_override="dash", prop=p_sp, **sp_base),
        "blink":      toon_cast.render_character_card(os.path.join(cast_dir, "hero_blk.png"),    expr="neutral", blink=True, mouth_override="dash", prop=p_sp, **sp_base),
        "shock":      toon_cast.render_character_card(os.path.join(cast_dir, "hero_shock.png"),  expr="shock",   pose="hands_wide", **sp_base),
    }

    c1_base = {k: v for k, v in c1_kw.items() if k != "prop"}
    sprites["ally"] = {
        "skeptical":  toon_cast.render_character_card(os.path.join(cast_dir, "ally_skep.png"),  expr="skeptical", pose="thinking_chin", look=0.7, **c1_base),
        "shock":      toon_cast.render_character_card(os.path.join(cast_dir, "ally_shock.png"), expr="shock", **c1_kw),
        "grin":       toon_cast.render_character_card(os.path.join(cast_dir, "ally_grin.png"),  expr="grin", wave=0.85, **c1_base),
        "nervous":    toon_cast.render_character_card(os.path.join(cast_dir, "ally_nerv.png"),  expr="nervous", **c1_base),
        "half_blink": toon_cast.render_character_card(os.path.join(cast_dir, "ally_hblk.png"),  expr="neutral", half_blink=True, **c1_base),
        "blink":      toon_cast.render_character_card(os.path.join(cast_dir, "ally_blk.png"),   expr="neutral", blink=True, **c1_base),
    }

    sprites["set2_actor"] = {
        "open":       toon_cast.render_character_card(os.path.join(cast_dir, "s2_open.png"),  expr="grin" if topic_key in ("oxford", "antikythera", "anning", "concrete") else "shock", **c2_kw),
        "skeptical":  toon_cast.render_character_card(os.path.join(cast_dir, "s2_skep.png"),  expr="skeptical", pose="hand_on_hip", **{k: v for k, v in c2_kw.items() if k != "prop"}),
        "blink":      toon_cast.render_character_card(os.path.join(cast_dir, "s2_blk.png"),   expr="neutral", blink=True, **c2_kw),
    }

    return sprites


def build_topic_blender_snippet(topic_key: str, signs: Dict[str, str], total_frames: int, f_set: int, f_esc: int, f_piv: int, f_pay: int) -> str:
    """
    Returns clean Blender Python code constructing Set 1 (x=0), Set 2 (S2X=72),
    and returning SHOT_KEYS customized to the topic's [Visuals: ...] progression.
    """
    sign_main_r = signs.get("sign_main", "")
    sign_sub_r = signs.get("sign_sub", "")

    # Common unlit sign helper + Set 2 isolation constant S2X = 72.0
    common = f'''
S2X = 72.0
mat_sand      = make_toon_mat("SandMat",   color=(0.88, 0.74, 0.50, 1.0))
mat_limestone = make_toon_mat("LimeStone", color=(0.86, 0.78, 0.62, 1.0))
mat_moon      = make_toon_mat("MoonGrey",  color=(0.66, 0.68, 0.74, 1.0))
mat_space     = make_toon_mat("SpaceDark", color=(0.04, 0.06, 0.14, 1.0), emit=1.05)
mat_forest_gr = make_toon_mat("ForestGr",  color=(0.30, 0.48, 0.24, 1.0))
mat_molasses  = make_toon_mat("Molasses",  color=(0.24, 0.13, 0.08, 1.0))
mat_sea_deep  = make_toon_mat("SeaDeep",   color=(0.14, 0.42, 0.62, 1.0))
mat_concrete  = make_toon_mat("RomanConc", color=(0.74, 0.71, 0.66, 1.0))
mat_lime_wht  = make_toon_mat("LimeClast", color=(0.98, 0.96, 0.90, 1.0), emit=0.9)
mat_thames    = make_toon_mat("ThamesMud", color=(0.36, 0.40, 0.22, 1.0))
mat_turq      = make_toon_mat("LakeTurq",  color=(0.22, 0.62, 0.68, 1.0))
mat_flame     = make_toon_mat("FlameEmit", color=(1.0, 0.58, 0.18, 1.0), emit=2.6)
mat_sign_main = make_unlit_tex_mat("SignMainMat", r"{sign_main_r}")
mat_sign_sub  = make_unlit_tex_mat("SignSubMat",  r"{sign_sub_r}")

def add_sign_board(name, mat_s, loc, scale_xy=(3.2, 1.8), rot_z=0.0):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc)
    p = mark_noink(bpy.context.active_object, name=name)
    p.rotation_euler = (math.radians(90), 0, math.radians(rot_z))
    p.scale = (scale_xy[0], scale_xy[1], 1.0)
    p.visible_shadow = False
    p.data.materials.append(mat_s)
    return p
'''

    if topic_key == "cleopatra":
        body = f'''
# SET 1: Giza Desert + Great Pyramid + Egyptian Columns + Timeline Sign
bpy.ops.mesh.primitive_plane_add(size=54, location=(0, 8, 0))
g1 = mark_world(bpy.context.active_object); g1.data.materials.append(mat_sand)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=11.0, radius2=0.15, depth=12.5, location=(0, 18.0, 6.2))
pyr = mark_world(bpy.context.active_object); pyr.rotation_euler[2] = math.radians(45); pyr.data.materials.append(mat_limestone)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=6.5, radius2=0.15, depth=7.5, location=(-11.5, 22.0, 3.7))
pyr2 = mark_world(bpy.context.active_object); pyr2.rotation_euler[2] = math.radians(45); pyr2.data.materials.append(mat_limestone)
for cx in (-3.6, 3.6):
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.45, depth=5.2, location=(cx, 7.2, 2.6))
    c = mark_world(bpy.context.active_object); c.data.materials.append(mat_limestone)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.72, depth=0.45, location=(cx, 7.2, 5.25))
    cap = mark_world(bpy.context.active_object); cap.data.materials.append(mat_gold)
add_sign_board("SignCleoMain", mat_sign_main, (-0.2, 6.4, 2.9), (3.6, 2.0))

# SET 2: 1969 Apollo 11 Moon Surface + Lunar Lander + Flag + Math Comparison Sign
bpy.ops.mesh.primitive_plane_add(size=24, location=(S2X, 4.0, 0))
g2 = mark_world(bpy.context.active_object); g2.data.materials.append(mat_moon)
bpy.ops.mesh.primitive_plane_add(size=24, location=(S2X, 12.0, 6.0))
bg_sp = mark_world(bpy.context.active_object); bg_sp.rotation_euler[0] = math.radians(90); bg_sp.data.materials.append(mat_space)
for sx, sz in ((-3.2, 6.2), (-1.4, 7.1), (0.8, 6.6), (2.7, 7.0), (-2.4, 4.8), (2.9, 5.1), (0.2, 5.4)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.06, location=(S2X + sx, 11.4, sz))
    st = mark_noink(bpy.context.active_object, f"Star_{{sx}}"); st.data.materials.append(mat_lime_wht)
# Lunar Module (Gold foil descent stage + thruster + silver ascent cabin + radar dish + 4 legs)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 1.1, 4.8, 1.35))
lm_bot = mark_world(bpy.context.active_object); lm_bot.scale = (2.1, 2.1, 1.0); lm_bot.data.materials.append(mat_gold)
bpy.ops.mesh.primitive_cone_add(radius1=0.45, radius2=0.18, depth=0.65, location=(S2X + 1.1, 4.8, 0.52))
lm_nozz = mark_world(bpy.context.active_object); lm_nozz.data.materials.append(mat_lamp_iron)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 1.1, 4.8, 2.35))
lm_top = mark_world(bpy.context.active_object); lm_top.scale = (1.5, 1.5, 1.0); lm_top.data.materials.append(mat_steel)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=(S2X + 1.1, 4.8, 3.15))
lm_dish = mark_world(bpy.context.active_object); lm_dish.scale = (1.0, 1.0, 0.45); lm_dish.data.materials.append(mat_trim)
for lx in (-0.95, 0.95):
    for ly in (-0.95, 0.95):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.06, depth=1.2, location=(S2X + 1.1 + lx, 4.8 + ly, 0.6))
        lg = mark_world(bpy.context.active_object); lg.data.materials.append(mat_lamp_iron)
# Lunar Flagpole
bpy.ops.mesh.primitive_cylinder_add(radius=0.04, depth=2.3, location=(S2X - 1.5, 3.8, 1.15))
fp = mark_world(bpy.context.active_object); fp.data.materials.append(mat_steel)
bpy.ops.mesh.primitive_plane_add(size=1.0, location=(S2X - 1.0, 3.8, 1.95))
fl = mark_world(bpy.context.active_object); fl.rotation_euler[0] = math.radians(90); fl.scale = (1.0, 0.62, 1.0); fl.data.materials.append(mat_banner)
add_sign_board("SignCleoSub", mat_sign_sub, (S2X + 0.0, 5.2, 3.9), (3.5, 1.95))

HERO_LOC = (-0.85, 2.4, 0.0)
ALLY_LOC = (1.45, 3.2, 0.0)
S2_ACTOR_LOC = (S2X - 0.85, 2.8, 0.0)
SHOT_KEYS = [
    (1,              (-0.85, -1.60, 1.48), (-0.65, 2.6, 1.35), 42.0, 4.2, 2.8, False),
    ({f_set}-1,      (-0.65, -0.80, 1.52), (-0.65, 2.6, 1.38), 46.0, 3.4, 2.6, False),
    ({f_set},        (-2.60, -7.20, 3.80), (0.00, 12.0, 4.20), 28.0, 18.0, 8.0, True),
    ({f_esc}-1,      (-1.60, -5.20, 3.20), (0.00, 10.0, 3.80), 32.0, 15.0, 7.0, False),
    ({f_esc},        (-0.35, -4.10, 1.85), (0.00, 6.4, 2.05), 28.0, 10.5, 5.2, True),
    ({f_piv}-1,      (-0.15, -2.90, 1.85), (0.00, 6.4, 2.15), 32.0, 9.3, 4.4, False),
    ({f_piv},        (S2X - 0.30, -4.40, 1.85), (S2X + 0.1, 4.4, 2.10), 29.0, 8.8, 5.0, True),
    ({f_pay}-1,      (S2X - 0.10, -2.80, 1.75), (S2X + 0.1, 4.4, 2.25), 34.0, 7.2, 4.2, False),
    ({f_pay},        (S2X - 0.15, -3.90, 2.20), (S2X + 0.0, 4.8, 2.80), 28.0, 8.7, 5.6, True),
    ({total_frames}, (S2X + 0.00, -2.60, 2.15), (S2X + 0.0, 4.8, 2.95), 32.0, 7.4, 4.8, False),
]
'''

    elif topic_key == "tunguska":
        body = f'''
# SET 1: Siberian Pine Forest + Blazing Meteor + Fallen Outward Trees Zone
bpy.ops.mesh.primitive_plane_add(size=56, location=(0, 10, 0))
g1 = mark_world(bpy.context.active_object); g1.data.materials.append(mat_forest_gr)
def add_pine(px, py, h=4.5, fallen_deg=0.0, dir_z=0.0):
    if fallen_deg > 10:
        bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=1.0, radius2=0.05, depth=h, location=(px, py, 0.75))
        t = mark_world(bpy.context.active_object); t.rotation_euler = (math.radians(fallen_deg), 0, dir_z); t.data.materials.append(mat_wood)
    else:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=1.6, location=(px, py, 0.8))
        tr = mark_world(bpy.context.active_object); tr.data.materials.append(mat_wood)
        for zi, (rad, zc) in enumerate(((1.35, 2.0), (1.05, 3.0), (0.72, 3.9))):
            bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=rad, radius2=0.08, depth=1.6, location=(px, py, zc))
            cn_t = mark_world(bpy.context.active_object); cn_t.data.materials.append(mat_green2 if zi % 2 else mat_green1)

for tx, ty in ((-4.8, 7.5), (4.8, 8.0), (-6.5, 13.5), (6.5, 14.0), (-2.5, 16.0), (2.8, 16.5)):
    add_pine(tx, ty, 4.6)
# Flattened outward tree zone around x=0, y=10 (visible after blast!)
for fi, ang in enumerate((0.4, 1.1, 1.9, 2.6, -0.5, -1.2, -2.0)):
    add_pine(math.cos(ang) * 2.8, 10.0 + math.sin(ang) * 2.4, 4.2, fallen_deg=84.0, dir_z=ang)
# Glowing Fireball Meteor high in sky
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.15, location=(-2.5, 15.0, 9.2))
met = mark_noink(bpy.context.active_object, "MeteorFireball"); met.data.materials.append(mat_flame)
bpy.ops.mesh.primitive_cone_add(radius1=1.1, radius2=0.05, depth=6.5, location=(-5.0, 16.5, 11.2))
tail = mark_noink(bpy.context.active_object, "MeteorTail"); tail.rotation_euler = (0, math.radians(-58), math.radians(-22)); tail.data.materials.append(mat_amber_glow)
add_sign_board("SignTungMain", mat_sign_main, (0.0, 6.2, 2.5), (3.5, 1.95))

# SET 2: Scientific Expedition Tent & Map Table ("Airburst in Sky -> Zero Crater")
bpy.ops.mesh.primitive_plane_add(size=22, location=(S2X, 4.0, 0))
g2 = mark_world(bpy.context.active_object); g2.data.materials.append(mat_forest_gr)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.6, radius2=0.1, depth=2.6, location=(S2X - 2.4, 5.4, 1.3))
tent = mark_world(bpy.context.active_object); tent.rotation_euler[2] = math.radians(45); tent.data.materials.append(mat_cloth_cr)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 1.0, 3.6, 0.85))
tbl = mark_world(bpy.context.active_object); tbl.scale = (2.0, 1.1, 0.14); tbl.data.materials.append(mat_wood)
add_sign_board("SignTungSub", mat_sign_sub, (S2X + 0.6, 4.4, 2.6), (3.5, 1.95))

HERO_LOC = (0.85, 2.2, 0.0)
ALLY_LOC = (-1.35, 2.5, 0.0)
S2_ACTOR_LOC = (S2X - 0.85, 2.6, 0.0)
SHOT_KEYS = [
    (1,              (-0.90, -2.20, 1.60), (-1.35, 2.5, 1.45), 40.0, 4.8, 2.8, False),
    ({f_set}-1,      (-0.60, -1.30, 1.65), (-1.35, 2.5, 1.45), 45.0, 3.9, 2.6, False),
    ({f_set},        (-2.20, -6.50, 3.60), (-0.80, 13.0, 5.40), 28.0, 19.0, 7.0, True),
    ({f_esc}-1,      (-1.20, -4.80, 3.10), (-0.50, 11.0, 4.20), 31.0, 16.0, 6.5, False),
    ({f_esc},        (-1.40, -4.20, 3.80), (0.00, 7.8, 1.60),  29.0, 12.2, 5.0, True),
    ({f_piv}-1,      (-0.70, -2.50, 2.90), (0.00, 6.8, 2.00),  33.0, 9.4, 4.2, False),
    ({f_piv},        (S2X - 0.40, -3.80, 1.75), (S2X + 0.1, 4.0, 1.95), 30.0, 7.8, 4.2, True),
    ({f_pay}-1,      (S2X - 0.10, -2.20, 1.70), (S2X + 0.1, 4.0, 2.15), 35.0, 6.2, 3.6, False),
    ({f_pay},        (S2X - 0.25, -3.50, 2.00), (S2X + 0.2, 4.4, 2.30), 29.0, 7.9, 5.0, True),
    ({total_frames}, (S2X + 0.00, -2.40, 1.90), (S2X + 0.2, 4.4, 2.40), 33.0, 6.8, 4.4, False),
]
'''

    elif topic_key == "molasses":
        body = f'''
# SET 1: 1919 Boston Brick North End + Giant Steel Molasses Tank + Rushing Brown Wave!
bpy.ops.mesh.primitive_plane_add(size=54, location=(0, 8, 0))
g1 = mark_world(bpy.context.active_object); g1.data.materials.append(mat_cobble)
build_detailed_house("Bos1", -7.5, 9.0, 5.4, 5.0, 8.2, mat_wall_brick, mat_roof_slate, mat_shutter_bl, math.radians(-12))
build_detailed_house("Bos2",  7.5, 9.2, 5.4, 5.0, 8.6, mat_wall_brick, mat_roof_slate, mat_shutter_gr, math.radians(12))
# Giant Steel Storage Tank (with rupture base + surging glossy brown Molasses Wave!)
bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=3.4, depth=7.5, location=(0.0, 12.5, 3.75))
tank = mark_world(bpy.context.active_object); tank.data.materials.append(mat_steel)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 5.2, 0.95))
wave_m = mark_world(bpy.context.active_object); wave_m.scale = (8.2, 6.2, 1.85); wave_m.data.materials.append(mat_molasses)
bpy.ops.mesh.primitive_cylinder_add(radius=0.95, depth=8.2, location=(0.0, 2.4, 1.25))
crest = mark_world(bpy.context.active_object); crest.rotation_euler[1] = math.radians(90); crest.data.materials.append(mat_molasses)
add_sign_board("SignMolMain", mat_sign_main, (0.0, 8.8, 4.8), (3.8, 2.1))

# SET 2: Boston Superior Courtroom Bench & Ruling Plaque
bpy.ops.mesh.primitive_plane_add(size=20, location=(S2X, 4.0, 0))
g2 = mark_world(bpy.context.active_object); g2.data.materials.append(mat_planks)
bpy.ops.mesh.primitive_plane_add(size=16, location=(S2X, 6.5, 3.2))
bw = mark_world(bpy.context.active_object); bw.rotation_euler[0] = math.radians(90); bw.data.materials.append(mat_parlor)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.5, 4.2, 0.85))
jbench = mark_world(bpy.context.active_object); jbench.scale = (3.4, 1.1, 1.6); jbench.data.materials.append(mat_wood)
add_sign_board("SignMolSub", mat_sign_sub, (S2X + 0.2, 5.6, 3.1), (3.6, 2.0))

HERO_LOC = (1.65, 1.2, 0.0)
ALLY_LOC = (-1.55, 1.0, 0.0)
S2_ACTOR_LOC = (S2X - 1.25, 2.5, 0.0)
SHOT_KEYS = [
    (1,              (-1.10, -2.80, 1.60), (-1.55, 1.0, 1.35), 40.0, 4.0, 2.8, False),
    ({f_set}-1,      (-0.85, -1.90, 1.62), (-1.55, 1.0, 1.35), 45.0, 3.1, 2.6, False),
    ({f_set},        (-2.20, -6.50, 3.60), (0.00, 9.0, 3.60),  28.0, 15.6, 7.5, True),
    ({f_esc}-1,      (-1.10, -4.40, 2.80), (0.00, 7.5, 2.80),  32.0, 12.0, 6.0, False),
    ({f_esc},        (-0.80, -3.20, 2.10), (0.20, 2.5, 1.30),  33.0, 5.8, 3.8, True),
    ({f_piv}-1,      (0.40, -1.80, 1.90),  (0.60, 2.2, 1.35),  37.0, 4.2, 3.2, False),
    ({f_piv},        (S2X - 0.30, -3.80, 1.75), (S2X + 0.0, 4.5, 2.10), 29.0, 8.3, 4.8, True),
    ({f_pay}-1,      (S2X + 0.05, -2.30, 1.70), (S2X + 0.0, 4.5, 2.30), 34.0, 6.8, 4.0, False),
    ({f_pay},        (S2X - 0.20, -3.40, 2.00), (S2X + 0.1, 4.8, 2.60), 30.0, 8.2, 5.0, True),
    ({total_frames}, (S2X + 0.00, -2.50, 1.90), (S2X + 0.1, 4.8, 2.75), 33.0, 7.3, 4.4, False),
]
'''

    elif topic_key == "vikings":
        body = f'''
# SET 1: Nordic Misty Fjord + Timber Longhouse + Stone Pedestal with REAL Hornless Iron Helmet
bpy.ops.mesh.primitive_plane_add(size=54, location=(0, 8, 0))
g1 = mark_world(bpy.context.active_object); g1.data.materials.append(mat_grass)
bpy.ops.mesh.primitive_plane_add(size=50, location=(0, 28, -0.05))
sea = mark_world(bpy.context.active_object); sea.data.materials.append(mat_sea_deep)
build_detailed_house("VikingHall", -6.5, 12.0, 7.2, 5.8, 5.5, mat_wall_terra, mat_roof_slate, mat_shutter_bl, math.radians(-16), timber=True)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.45, 3.2, 0.65))
ped = mark_world(bpy.context.active_object); ped.scale = (1.1, 1.1, 1.3); ped.data.materials.append(mat_stone)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.38, location=(1.45, 3.2, 1.55))
helm = mark_world(bpy.context.active_object); helm.scale = (1.0, 1.0, 0.85); helm.data.materials.append(mat_steel)
add_sign_board("SignVikMain", mat_sign_main, (1.45, 4.6, 2.9), (3.4, 1.9))

# SET 2: 1876 Wagnerian Opera Stage (Red Velvet Curtains + Footlights + Costume Designer!)
bpy.ops.mesh.primitive_plane_add(size=18, location=(S2X, 4.0, 0))
g2 = mark_world(bpy.context.active_object); g2.data.materials.append(mat_planks)
bpy.ops.mesh.primitive_plane_add(size=16, location=(S2X, 6.5, 3.2))
bw = mark_world(bpy.context.active_object); bw.rotation_euler[0] = math.radians(90); bw.data.materials.append(mat_banner)
for cx_o in (-2.8, 2.8):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + cx_o, 5.8, 2.8))
    cur = mark_world(bpy.context.active_object); cur.scale = (1.1, 0.4, 5.6); cur.data.materials.append(mat_curtain)
add_sign_board("SignVikSub", mat_sign_sub, (S2X + 0.0, 5.4, 3.3), (3.6, 2.0))

HERO_LOC = (-0.95, 2.1, 0.0)
ALLY_LOC = (0.35, 3.2, 0.0)
S2_ACTOR_LOC = (S2X - 0.90, 2.6, 0.0)
SHOT_KEYS = [
    (1,              (-0.95, -2.00, 1.50), (-0.95, 2.1, 1.35), 42.0, 4.1, 2.8, False),
    ({f_set}-1,      (-0.80, -1.20, 1.55), (-0.95, 2.1, 1.40), 46.0, 3.3, 2.6, False),
    ({f_set},        (0.40, -2.40, 1.85),  (1.00, 3.6, 1.80),  32.0, 6.1, 4.2, True),
    ({f_esc}-1,      (0.65, -1.30, 1.80),  (1.20, 3.6, 2.00),  35.0, 5.0, 3.6, False),
    ({f_esc},        (S2X - 0.40, -4.00, 1.80), (S2X + 0.0, 4.5, 2.20), 29.0, 8.5, 4.8, True),
    ({f_piv}-1,      (S2X - 0.10, -2.40, 1.75), (S2X + 0.0, 4.5, 2.35), 34.0, 6.9, 3.8, False),
    ({f_piv},        (-1.80, -5.80, 3.10), (0.30, 4.5, 1.70),  30.0, 10.5, 6.0, True),
    ({f_pay}-1,      (-0.90, -4.10, 2.40), (0.40, 3.8, 1.60),  34.0, 8.0, 5.0, False),
    ({f_pay},        (S2X - 0.25, -3.50, 2.00), (S2X + 0.0, 4.8, 2.60), 30.0, 8.3, 5.2, True),
    ({total_frames}, (S2X + 0.05, -2.40, 1.95), (S2X + 0.0, 4.8, 2.75), 34.0, 7.2, 4.6, False),
]
'''

    elif topic_key == "anning":
        body = f'''
# SET 1: Lyme Regis Cliffs + Ocean Waves + Embedded 3D Fossil Ichthyosaur Skeleton!
bpy.ops.mesh.primitive_plane_add(size=54, location=(0, 8, 0))
g1 = mark_world(bpy.context.active_object); g1.data.materials.append(mat_sand)
bpy.ops.mesh.primitive_plane_add(size=50, location=(-18, 12, -0.05))
sea = mark_world(bpy.context.active_object); sea.data.materials.append(mat_sea_deep)
# Stepped Limestone Cliff Wall
for cz_i, (cw, cy_c, cz_h) in enumerate(((14.0, 11.5, 4.5), (12.0, 13.5, 8.5), (10.0, 15.5, 12.0))):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.0, cy_c, cz_h / 2.0))
    cl = mark_world(bpy.context.active_object); cl.scale = (cw, 3.5, cz_h); cl.data.materials.append(mat_limestone)
# Fossil Slab with Giant Skeleton Skull + Vertebrae + Ribs!
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.5, 4.8, 0.55))
slab = mark_world(bpy.context.active_object); slab.scale = (4.6, 1.8, 1.0); slab.data.materials.append(mat_stone)
bpy.ops.mesh.primitive_cone_add(radius1=0.35, radius2=0.04, depth=1.6, location=(-1.1, 4.5, 1.15))
skull = mark_world(bpy.context.active_object); skull.rotation_euler[1] = math.radians(-90); skull.data.materials.append(mat_trim)
for vi in range(7):
    bpy.ops.mesh.primitive_cube_add(size=0.28, location=(-0.1 + vi * 0.42, 4.5, 1.15))
    vb = mark_world(bpy.context.active_object); vb.scale = (0.6, 1.8, 0.5); vb.data.materials.append(mat_trim)
add_sign_board("SignAnningMain", mat_sign_main, (0.6, 5.8, 3.2), (3.6, 2.0))

# SET 2: Natural History Museum Hall + Glass Case + Pioneer Plaque
bpy.ops.mesh.primitive_plane_add(size=20, location=(S2X, 4.0, 0))
g2 = mark_world(bpy.context.active_object); g2.data.materials.append(mat_planks)
bpy.ops.mesh.primitive_plane_add(size=16, location=(S2X, 6.5, 3.2))
bw = mark_world(bpy.context.active_object); bw.rotation_euler[0] = math.radians(90); bw.data.materials.append(mat_parlor)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.6, 4.2, 0.75))
mped = mark_world(bpy.context.active_object); mped.scale = (3.0, 1.3, 1.5); mped.data.materials.append(mat_stone)
add_sign_board("SignAnningSub", mat_sign_sub, (S2X + 0.2, 5.4, 3.1), (3.6, 2.0))

HERO_LOC = (-1.35, 2.6, 0.0)
ALLY_LOC = (1.65, 2.9, 0.0)
S2_ACTOR_LOC = (S2X - 1.15, 2.6, 0.0)
SHOT_KEYS = [
    (1,              (-1.35, -1.60, 1.35), (-1.35, 2.6, 1.15), 40.0, 4.2, 2.8, False),
    ({f_set}-1,      (-1.05, -0.90, 1.38), (-1.35, 2.6, 1.15), 45.0, 3.5, 2.6, False),
    ({f_set},        (-1.40, -3.50, 2.20), (0.20, 4.6, 1.40),  29.0, 8.2, 4.8, True),
    ({f_esc}-1,      (-0.60, -2.10, 1.95), (0.30, 4.6, 1.55),  33.0, 6.8, 4.0, False),
    ({f_esc},        (-0.80, -4.20, 2.30), (0.50, 5.8, 2.20),  29.0, 10.1, 5.2, True),
    ({f_piv}-1,      (-0.20, -3.00, 2.15), (0.50, 5.8, 2.30),  33.0, 8.8, 4.5, False),
    ({f_piv},        (S2X - 0.30, -3.80, 1.80), (S2X + 0.1, 4.5, 2.20), 29.0, 8.3, 4.8, True),
    ({f_pay}-1,      (S2X + 0.05, -2.40, 1.75), (S2X + 0.1, 4.5, 2.35), 34.0, 6.9, 4.0, False),
    ({f_pay},        (S2X - 0.15, -3.40, 2.00), (S2X + 0.1, 4.8, 2.60), 30.0, 8.2, 5.0, True),
    ({total_frames}, (S2X + 0.05, -2.40, 1.95), (S2X + 0.1, 4.8, 2.75), 33.0, 7.2, 4.4, False),
]
'''

    elif topic_key == "marathon":
        body = f'''
# SET 1: 1904 Dusty Marathon Course + Vintage Car + Strychnine/Brandy Aid Table!
bpy.ops.mesh.primitive_plane_add(size=54, location=(0, 8, 0))
g1 = mark_world(bpy.context.active_object); g1.data.materials.append(mat_sand)
# 1904 Vintage Horseless Carriage Car at (-2.2, 4.5)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-2.1, 4.8, 0.72))
cbody = mark_world(bpy.context.active_object); cbody.scale = (2.2, 1.25, 0.65); cbody.data.materials.append(mat_banner)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-2.5, 4.8, 1.32))
chood = mark_world(bpy.context.active_object); chood.scale = (1.1, 1.18, 0.55); chood.data.materials.append(mat_lamp_iron)
for wx in (-2.9, -1.3):
    for wy in (4.1, 5.5):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.35, depth=0.14, location=(wx, wy, 0.35))
        wh = mark_world(bpy.context.active_object); wh.rotation_euler[0] = math.radians(90); wh.data.materials.append(mat_wood)
# Finish Banner Posts
for px in (-2.6, 2.6):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=4.4, location=(px, 6.2, 2.2))
    p = mark_world(bpy.context.active_object); p.data.materials.append(mat_wood)
add_sign_board("Sign1904Main", mat_sign_main, (0.0, 6.2, 3.6), (4.0, 1.9))

# SET 2: Stadium Podium + Trainer Aid Table ("Strychnine + Brandy")
bpy.ops.mesh.primitive_plane_add(size=20, location=(S2X, 4.0, 0))
g2 = mark_world(bpy.context.active_object); g2.data.materials.append(mat_grass)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 1.2, 4.4, 0.45))
pod = mark_world(bpy.context.active_object); pod.scale = (2.0, 1.4, 0.9); pod.data.materials.append(mat_gold)
add_sign_board("Sign1904Sub", mat_sign_sub, (S2X + 0.0, 5.4, 3.1), (3.6, 2.0))

HERO_LOC = (0.45, 2.2, 0.0)
ALLY_LOC = (1.85, 2.7, 0.0)
S2_ACTOR_LOC = (S2X + 1.2, 4.0, 0.90)
SHOT_KEYS = [
    (1,              (-0.80, -2.50, 1.65), (-0.80, 4.2, 1.25), 34.0, 6.7, 4.0, False),
    ({f_set}-1,      (-0.50, -1.50, 1.60), (-0.80, 4.2, 1.25), 38.0, 5.7, 3.6, False),
    ({f_set},        (-1.40, -4.60, 2.40), (0.00, 5.2, 2.30),  29.0, 9.9, 5.2, True),
    ({f_esc}-1,      (-0.80, -3.20, 2.15), (0.00, 5.2, 2.40),  33.0, 8.4, 4.6, False),
    ({f_esc},        (0.65, -2.20, 1.75),  (1.20, 2.5, 1.35),  36.0, 4.7, 3.2, True),
    ({f_piv}-1,      (0.85, -1.20, 1.70),  (1.20, 2.5, 1.40),  41.0, 3.7, 2.8, False),
    ({f_piv},        (S2X - 0.30, -3.80, 1.85), (S2X + 0.3, 4.5, 2.20), 29.0, 8.3, 4.8, True),
    ({f_pay}-1,      (S2X + 0.05, -2.40, 1.80), (S2X + 0.3, 4.5, 2.40), 34.0, 6.9, 4.0, False),
    ({f_pay},        (S2X - 0.15, -3.60, 2.10), (S2X + 0.2, 4.8, 2.60), 30.0, 8.4, 5.2, True),
    ({total_frames}, (S2X + 0.05, -2.60, 2.00), (S2X + 0.2, 4.8, 2.75), 33.0, 7.4, 4.6, False),
]
'''

    elif topic_key == "antikythera":
        body = f'''
# SET 1: Deep Blue Underwater Shipwreck + Amphorae + Interlocking Rotating 3D Gears!
bpy.ops.mesh.primitive_plane_add(size=54, location=(0, 8, 0))
g1 = mark_world(bpy.context.active_object); g1.data.materials.append(mat_sand)
bpy.ops.mesh.primitive_plane_add(size=36, location=(0, 16, 6.5))
bgw = mark_world(bpy.context.active_object); bgw.rotation_euler[0] = math.radians(90); bgw.data.materials.append(mat_sea_deep)
# Sunken wooden hull ribs
for rx in (-3.2, -1.8, -0.4, 1.0, 2.4):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(rx, 10.5, 1.8))
    rb = mark_world(bpy.context.active_object); rb.scale = (0.35, 0.55, 3.8); rb.rotation_euler[1] = math.radians(rx * 8); rb.data.materials.append(mat_wood)
# Giant 3D Bronze Antikythera Gears (animated continuous rotation!)
gears = []
for gx, gy, gz, rad, teeth in ((-0.4, 4.6, 2.4, 1.05, 12), (1.1, 4.6, 2.9, 0.72, 8)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=rad, depth=0.18, location=(gx, gy, gz))
    gr = mark_world(bpy.context.active_object); gr.rotation_euler[0] = math.radians(90); gr.data.materials.append(mat_gold)
    gears.append(gr)
for f in range(1, {total_frames} + 1, 6):
    for gi, gr in enumerate(gears):
        gr.rotation_euler[1] = f * (0.04 if gi == 0 else -0.06)
        gr.keyframe_insert(data_path="rotation_euler", index=1, frame=f)
add_sign_board("SignAntiMain", mat_sign_main, (0.2, 6.2, 4.2), (3.6, 2.0))

# SET 2: Celestial Observatory Model (Sun + Earth + Moon Eclipse Alignment!)
bpy.ops.mesh.primitive_plane_add(size=20, location=(S2X, 4.0, 0))
g2 = mark_world(bpy.context.active_object); g2.data.materials.append(mat_planks)
bpy.ops.mesh.primitive_plane_add(size=22, location=(S2X, 10.0, 5.0))
sp_bg = mark_world(bpy.context.active_object); sp_bg.rotation_euler[0] = math.radians(90); sp_bg.data.materials.append(mat_space)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.85, location=(S2X - 1.5, 4.8, 2.4))
sun_m = mark_noink(bpy.context.active_object, "EclipseSun"); sun_m.data.materials.append(mat_flame)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.25, location=(S2X + 0.1, 4.8, 2.4))
mn_m = mark_world(bpy.context.active_object); mn_m.data.materials.append(mat_moon)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.52, location=(S2X + 1.5, 4.8, 2.4))
ea_m = mark_world(bpy.context.active_object); ea_m.data.materials.append(mat_sea_deep)
add_sign_board("SignAntiSub", mat_sign_sub, (S2X + 0.0, 5.6, 4.1), (3.6, 2.0))

HERO_LOC = (-1.65, 2.2, 0.0)
ALLY_LOC = (1.65, 2.6, 0.0)
S2_ACTOR_LOC = (S2X - 1.55, 2.2, 0.0)
SHOT_KEYS = [
    (1,              (-1.40, -2.20, 1.55), (-1.40, 2.6, 1.35), 40.0, 4.8, 3.0, False),
    ({f_set}-1,      (-1.10, -1.30, 1.58), (-1.40, 2.6, 1.38), 44.0, 3.9, 2.8, False),
    ({f_set},        (-0.80, -3.50, 2.20), (0.20, 4.8, 2.40),  29.0, 8.3, 4.8, True),
    ({f_esc}-1,      (-0.30, -2.00, 2.10), (0.20, 4.8, 2.55),  34.0, 6.8, 4.0, False),
    ({f_esc},        (-0.30, -3.40, 2.15), (0.20, 5.2, 2.60),  29.0, 8.6, 4.8, True),
    ({f_piv}-1,      (0.00, -2.20, 2.20),  (0.20, 5.2, 2.75),  33.0, 7.4, 4.2, False),
    ({f_piv},        (S2X - 0.30, -4.00, 2.00), (S2X + 0.0, 4.8, 2.80), 29.0, 8.8, 5.0, True),
    ({f_pay}-1,      (S2X + 0.05, -2.60, 2.05), (S2X + 0.0, 4.8, 2.95), 33.0, 7.4, 4.2, False),
    ({f_pay},        (S2X - 0.15, -3.50, 2.15), (S2X + 0.0, 5.0, 3.10), 30.0, 8.5, 5.2, True),
    ({total_frames}, (S2X + 0.05, -2.50, 2.10), (S2X + 0.0, 5.0, 3.25), 34.0, 7.5, 4.6, False),
]
'''

    elif topic_key == "concrete":
        body = f'''
# SET 1: Roman Harbor Stone Arches + Ocean Waves + Cutaway Self-Healing Concrete Block!
bpy.ops.mesh.primitive_plane_add(size=54, location=(0, 8, 0))
g1 = mark_world(bpy.context.active_object); g1.data.materials.append(mat_stone)
bpy.ops.mesh.primitive_plane_add(size=50, location=(0, 22, -0.05))
sea = mark_world(bpy.context.active_object); sea.data.materials.append(mat_sea_deep)
for ax in (-3.2, 0.0, 3.2):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ax, 10.5, 2.2))
    col = mark_world(bpy.context.active_object); col.scale = (1.1, 1.1, 4.4); col.data.materials.append(mat_limestone)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 10.5, 4.6))
lint = mark_world(bpy.context.active_object); lint.scale = (8.2, 1.2, 0.85); lint.data.materials.append(mat_limestone)
# Foreground Concrete Block with Bright White Lime Clasts + Crack
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.2, 4.2, 1.05))
cblk = mark_world(bpy.context.active_object); cblk.scale = (2.6, 1.4, 1.7); cblk.data.materials.append(mat_concrete)
for lcx, lcz in ((-0.5, 1.35), (0.3, 0.75), (0.85, 1.45), (-0.15, 1.05)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.14, location=(0.2 + lcx, 3.48, lcz))
    lc = mark_noink(bpy.context.active_object, f"LimeClast_{{lcx}}"); lc.data.materials.append(mat_lime_wht)
add_sign_board("SignConcMain", mat_sign_main, (0.2, 5.2, 3.1), (3.6, 2.0))

# SET 2: 2023 MIT Self-Healing Reaction Diagram + Sample Table
bpy.ops.mesh.primitive_plane_add(size=20, location=(S2X, 4.0, 0))
g2 = mark_world(bpy.context.active_object); g2.data.materials.append(mat_planks)
bpy.ops.mesh.primitive_plane_add(size=16, location=(S2X, 6.5, 3.2))
bw = mark_world(bpy.context.active_object); bw.rotation_euler[0] = math.radians(90); bw.data.materials.append(mat_parlor)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.5, 4.0, 0.82))
ltbl = mark_world(bpy.context.active_object); ltbl.scale = (2.4, 1.1, 0.14); ltbl.data.materials.append(mat_trim)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 0.5, 4.0, 1.25))
smpl = mark_world(bpy.context.active_object); smpl.scale = (1.1, 0.7, 0.65); smpl.data.materials.append(mat_concrete)
add_sign_board("SignConcSub", mat_sign_sub, (S2X + 0.1, 5.2, 3.0), (3.6, 2.0))

HERO_LOC = (-1.65, 2.4, 0.0)
ALLY_LOC = (1.85, 2.6, 0.0)
S2_ACTOR_LOC = (S2X - 1.25, 2.4, 0.0)
SHOT_KEYS = [
    (1,              (-1.40, -2.00, 1.55), (-1.40, 2.6, 1.35), 40.0, 4.6, 2.8, False),
    ({f_set}-1,      (-1.10, -1.10, 1.60), (-1.40, 2.6, 1.38), 45.0, 3.7, 2.6, False),
    ({f_set},        (-0.80, -3.20, 1.95), (0.20, 4.2, 1.55),  30.0, 7.4, 4.5, True),
    ({f_esc}-1,      (-0.30, -1.80, 1.85), (0.20, 4.2, 1.55),  35.0, 6.0, 3.8, False),
    ({f_esc},        (-0.40, -4.10, 2.00), (0.20, 5.2, 2.10),  29.0, 9.3, 5.0, True),
    ({f_piv}-1,      (0.00, -2.80, 2.05),  (0.20, 5.2, 2.25),  33.0, 8.0, 4.4, False),
    ({f_piv},        (S2X - 0.30, -3.80, 1.80), (S2X + 0.1, 4.5, 2.20), 29.0, 8.3, 4.8, True),
    ({f_pay}-1,      (S2X + 0.05, -2.30, 1.75), (S2X + 0.1, 4.5, 2.35), 34.0, 6.9, 4.0, False),
    ({f_pay},        (S2X - 0.15, -3.40, 2.00), (S2X + 0.1, 4.8, 2.55), 30.0, 8.2, 5.0, True),
    ({total_frames}, (S2X + 0.05, -2.40, 1.95), (S2X + 0.1, 4.8, 2.70), 33.0, 7.2, 4.4, False),
]
'''

    elif topic_key == "stink":
        body = f'''
# SET 1: 1858 River Thames + Gothic Houses of Parliament + Big Ben Clock Tower!
bpy.ops.mesh.primitive_plane_add(size=54, location=(0, 8, 0))
g1 = mark_world(bpy.context.active_object); g1.data.materials.append(mat_cobble)
bpy.ops.mesh.primitive_plane_add(size=36, location=(0, 8.5, 0.02))
river = mark_world(bpy.context.active_object); river.scale = (1.2, 0.25, 1.0); river.data.materials.append(mat_thames)
build_detailed_house("ParlMain", -2.5, 16.5, 9.5, 5.2, 8.8, mat_wall_ochre, mat_roof_slate, mat_shutter_bl, 0.0)
# Big Ben Clock Tower!
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(4.2, 16.5, 6.5))
bb_t = mark_world(bpy.context.active_object); bb_t.scale = (2.2, 2.2, 13.0); bb_t.data.materials.append(mat_wall_ochre)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.6, radius2=0.1, depth=3.8, location=(4.2, 16.5, 14.9))
bb_r = mark_world(bpy.context.active_object); bb_r.rotation_euler[2] = math.radians(45); bb_r.data.materials.append(mat_roof_slate)
bpy.ops.mesh.primitive_cylinder_add(radius=0.75, depth=0.1, location=(4.2, 15.35, 11.2))
clk = mark_noink(bpy.context.active_object, "ClockFace"); clk.rotation_euler[0] = math.radians(90); clk.data.materials.append(mat_amber_glow)
add_sign_board("SignStinkMain", mat_sign_main, (0.0, 10.5, 4.5), (3.8, 2.1))

# SET 2: Grand Arched Victorian Brick Underground Sewer Tunnel (Bazalgette!)
bpy.ops.mesh.primitive_plane_add(size=20, location=(S2X, 4.0, 0))
g2 = mark_world(bpy.context.active_object); g2.data.materials.append(mat_stone)
bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=3.4, depth=10.0, location=(S2X, 6.0, 2.4))
tun = mark_world(bpy.context.active_object); tun.rotation_euler[0] = math.radians(90); tun.data.materials.append(mat_wall_brick)
add_sign_board("SignStinkSub", mat_sign_sub, (S2X + 0.0, 5.2, 3.0), (3.6, 2.0))

HERO_LOC = (-1.15, 2.4, 0.0)
ALLY_LOC = (1.35, 2.6, 0.0)
S2_ACTOR_LOC = (S2X - 1.25, 2.4, 0.0)
SHOT_KEYS = [
    (1,              (-1.15, -2.00, 1.55), (-1.15, 2.4, 1.35), 40.0, 4.4, 2.8, False),
    ({f_set}-1,      (-0.85, -1.10, 1.60), (-1.15, 2.4, 1.38), 45.0, 3.5, 2.6, False),
    ({f_set},        (-2.00, -5.80, 3.40), (0.60, 12.5, 5.20), 27.0, 18.4, 8.0, True),
    ({f_esc}-1,      (-1.00, -4.00, 2.80), (0.60, 11.0, 4.60), 31.0, 15.1, 7.0, False),
    ({f_esc},        (-0.80, -3.40, 2.40), (0.00, 10.5, 4.20), 29.0, 14.0, 6.0, True),
    ({f_piv}-1,      (-0.20, -2.00, 2.20), (0.00, 10.5, 4.30), 33.0, 12.6, 5.0, False),
    ({f_piv},        (S2X - 0.30, -3.80, 1.80), (S2X + 0.0, 4.5, 2.20), 29.0, 8.3, 4.8, True),
    ({f_pay}-1,      (S2X + 0.05, -2.30, 1.75), (S2X + 0.0, 4.5, 2.35), 34.0, 6.9, 4.0, False),
    ({f_pay},        (S2X - 0.15, -3.50, 2.00), (S2X + 0.0, 4.8, 2.55), 30.0, 8.2, 5.0, True),
    ({total_frames}, (S2X + 0.05, -2.50, 1.95), (S2X + 0.0, 4.8, 2.70), 33.0, 7.3, 4.4, False),
]
'''

    else:  # oxford vs tenochtitlan
        body = f'''
# SET 1: 1096 Medieval Stone Oxford Hall (Arches, Desks, Books, Comparison Sign)
bpy.ops.mesh.primitive_plane_add(size=54, location=(0, 8, 0))
g1 = mark_world(bpy.context.active_object); g1.data.materials.append(mat_planks)
build_detailed_house("OxfordQuad", 0.0, 12.5, 11.0, 5.2, 8.8, mat_wall_ochre, mat_roof_slate, mat_shutter_bl, 0.0)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.2, 3.6, 0.82))
oxdesk = mark_world(bpy.context.active_object); oxdesk.scale = (2.1, 0.95, 0.14); oxdesk.data.materials.append(mat_wood)
for bi in range(4):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(1.2, 3.6, 0.96 + bi * 0.14))
    ob = mark_world(bpy.context.active_object); ob.scale = (0.48, 0.36, 0.12); ob.data.materials.append(mat_book_red if bi % 2 == 0 else mat_book_blue)
add_sign_board("SignOxMain", mat_sign_main, (0.0, 6.2, 3.1), (3.6, 2.0))

# SET 2: Lake Texcoco Island & Tenochtitlan Stepped Aztec Pyramid (1325)
bpy.ops.mesh.primitive_plane_add(size=24, location=(S2X, 5.0, 0.0))
g2 = mark_world(bpy.context.active_object); g2.data.materials.append(mat_turq)
# Causeway + Island Plaza + Stepped Aztec Pyramid
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X, 4.0, 0.12))
isl = mark_world(bpy.context.active_object); isl.scale = (9.0, 7.0, 0.25); isl.data.materials.append(mat_stone)
for step_i, (sw, sh, sz) in enumerate(((4.6, 1.1, 0.65), (3.4, 1.1, 1.75), (2.2, 1.1, 2.85))):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 1.2, 6.2, sz))
    az = mark_world(bpy.context.active_object); az.scale = (sw, sw * 0.85, sh); az.data.materials.append(mat_limestone)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(S2X + 1.2, 6.2, 3.75))
tmp = mark_world(bpy.context.active_object); tmp.scale = (1.3, 1.2, 0.85); tmp.data.materials.append(mat_banner)
add_sign_board("SignOxSub", mat_sign_sub, (S2X - 0.6, 4.8, 3.3), (3.5, 1.95))

HERO_LOC = (-1.15, 2.4, 0.0)
ALLY_LOC = (2.15, 3.2, 0.0)
S2_ACTOR_LOC = (S2X - 1.55, 2.6, 0.0)
SHOT_KEYS = [
    (1,              (-1.15, -1.80, 1.55), (-1.15, 2.4, 1.35), 40.0, 4.2, 2.8, False),
    ({f_set}-1,      (-0.85, -0.90, 1.58), (-1.15, 2.4, 1.38), 45.0, 3.3, 2.6, False),
    ({f_set},        (-1.40, -4.50, 2.40), (0.00, 6.0, 2.60),  29.0, 10.6, 5.2, True),
    ({f_esc}-1,      (-0.60, -3.00, 2.15), (0.00, 6.0, 2.75),  33.0, 9.0, 4.5, False),
    ({f_esc},        (S2X - 0.60, -4.60, 2.30), (S2X + 0.4, 5.4, 2.40), 28.0, 10.0, 5.6, True),
    ({f_piv}-1,      (S2X + 0.10, -3.20, 2.15), (S2X + 0.5, 5.6, 2.55), 32.0, 8.8, 4.8, False),
    ({f_piv},        (-1.20, -3.60, 2.15), (0.00, 6.2, 3.10),  30.0, 9.8, 5.0, True),
    ({f_pay}-1,      (-0.40, -2.20, 2.15), (0.00, 6.2, 3.10),  34.0, 8.4, 4.2, False),
    ({f_pay},        (S2X - 0.40, -4.20, 2.25), (S2X + 0.2, 5.2, 2.80), 29.0, 9.4, 5.2, True),
    ({total_frames}, (S2X + 0.00, -2.90, 2.20), (S2X + 0.2, 5.2, 2.90), 33.0, 8.1, 4.6, False),
]
'''

    return common + "\n" + body
