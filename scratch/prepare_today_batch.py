import json
import os
import sys
sys.path.insert(0, os.path.abspath("."))

import audio_studio
import story_planner
import story_director
import qa_critic
from config import OUTPUT_DIR

TODAY_VIDEOS = [
    {
        "slug": "today_01_julius_caesar",
        "title": "The Man Who Was Killed for Saving Rome?",
        "narration": (
            "What if the people who killed a dictator accidentally created an empire? "
            "On March 15, 44 BC, Julius Caesar entered the Roman Senate. He had no idea that several senators were waiting to kill him. "
            "Just a few years earlier, Caesar had become one of Rome's most powerful military leaders. He defeated his enemies in a civil war and returned to Rome with enormous political power. "
            "He introduced reforms, gave land to veterans, changed the calendar and reduced certain debts. "
            "But many senators feared him. "
            "Caesar had been appointed dictator for life. He controlled the army, influenced the Senate and received honors that made some Romans believe he wanted to become king. "
            "And Rome hated the idea of kings. "
            "A group of senators, including Brutus and Cassius, decided that killing Caesar would save the Republic. "
            "When Caesar entered the Senate, the conspirators surrounded him. Then the attacks began. "
            "Ancient accounts describe Caesar being stabbed repeatedly. The famous story says he looked toward Brutus and spoke the words, Et tu, Brute? But the exact words he said are uncertain. "
            "Caesar died that day. "
            "The conspirators expected the people of Rome to celebrate their freedom. Instead, they faced anger, political chaos and another civil war. "
            "Caesar's adopted heir, Octavian, joined forces with Mark Antony and Lepidus. Together, they defeated the assassins. "
            "Eventually, Octavian defeated Antony and Cleopatra and became Rome's first emperor, Augustus. "
            "The Republic that the assassins claimed to protect never truly returned. "
            "But here's the disturbing question: Did Caesar's killers actually defend Roman freedom, or did their assassination destroy the last chance of saving it?"
        ),
    },
    {
        "slug": "today_02_cleopatra_propaganda",
        "title": "Cleopatra Was Not the Woman You Think She Was",
        "narration": (
            "History may have lied to you about Cleopatra. "
            "For centuries, Cleopatra has been remembered as a beautiful queen who used romance to control powerful Roman men. "
            "But there is another side to her story. "
            "Cleopatra VII ruled Egypt during one of the most dangerous periods in ancient history. "
            "Rome was expanding, and Egypt was becoming increasingly dependent on Roman political support. "
            "Cleopatra first became involved with Julius Caesar. Their relationship helped her regain the throne after a struggle with her brother, Ptolemy XIII. "
            "After Caesar's assassination, Cleopatra formed an alliance with another powerful Roman leader: Mark Antony. "
            "Together, they had children and planned to protect their political power in the eastern Mediterranean. "
            "But their greatest enemy was Octavian, Caesar's adopted heir. "
            "Octavian needed to defeat Antony, but he also needed the Roman public to support his war. "
            "So he presented Cleopatra as a dangerous foreign queen who had supposedly captured Antony's mind and threatened Rome itself. "
            "This political campaign helped turn their conflict into a story about a Roman hero fighting an evil foreign queen. "
            "In 31 BC, Octavian's forces defeated Antony and Cleopatra at the Battle of Actium. "
            "The following year, both Antony and Cleopatra died, and Egypt became part of the Roman Empire. "
            "But notice something interesting. Much of the image we inherited of Cleopatra comes from writers and political traditions connected to the side that defeated her. "
            "She was not simply a romantic figure. She was a ruler trying to protect her kingdom in a world dominated by Rome. "
            "And now the question is: If Cleopatra had won, would history remember Octavian as a hero, or as the man who tried to destroy her kingdom?"
        ),
    },
    {
        "slug": "today_03_salem_witch_trials",
        "title": "The Court That Executed People for Being Witches",
        "narration": (
            "Imagine being accused of something you cannot prove you didn't do. "
            "In 1692, something terrifying happened in Salem, Massachusetts. "
            "A group of young girls began experiencing strange fits and accused people in their community of practicing witchcraft. "
            "At first, the accusations seemed limited. But soon, the entire community became consumed by fear. "
            "Neighbors accused neighbors. Families were divided. Even respected members of society were arrested. "
            "The authorities established a special court to investigate the accusations. But there was a serious problem with the evidence. "
            "Witnesses were allowed to describe seeing the accused person's spirit attacking them in dreams or visions. "
            "This became known as spectral evidence. Imagine standing in court while someone claims that your invisible spirit attacked them. How could you possibly defend yourself? "
            "Nineteen people were hanged. One man, Giles Corey, was pressed to death with heavy stones after refusing to enter a plea. Several others died in prison. "
            "More than 150 people were accused during the crisis. "
            "Eventually, Governor William Phips dissolved the special court, and the use of spectral evidence was rejected in the later proceedings. "
            "The trials ended, but the damage was already done. "
            "Today, Salem is remembered as one of the most disturbing examples of what happens when fear becomes stronger than evidence. "
            "But there is something even more disturbing. The people involved did not necessarily think they were committing injustice. Many genuinely believed they were protecting their community from evil. "
            "So what is more dangerous: a society that believes in monsters, or a society that becomes willing to destroy innocent people to find them?"
        ),
    },
    {
        "slug": "today_04_congo_rubber_king",
        "title": "The King Who Turned an Entire Country Into a Rubber Factory",
        "narration": (
            "One European king became incredibly wealthy from a country he did not even visit. "
            "His name was Leopold II of Belgium. "
            "In 1885, he gained control over a huge territory in Central Africa known as the Congo Free State. "
            "He presented his project to the world as a humanitarian mission. He claimed he wanted to fight slavery, bring civilization and improve life in Africa. "
            "But the reality was horrifying. "
            "During the late nineteenth century, the global demand for rubber exploded because of growing industries, including bicycle and automobile manufacturing. "
            "Congo had enormous natural rubber resources. Leopold's administration and private companies forced local communities to collect rubber under brutal quotas. "
            "People who failed to meet those quotas could face imprisonment, beatings, hostage-taking and death. "
            "The Force Publique, the armed force of the Congo Free State, enforced this system. "
            "One of the most disturbing practices involved severed hands. Soldiers were required to account for ammunition, and severed hands were used as proof that bullets had not been wasted. Hands were also cut from living people as punishment and intimidation. "
            "Missionaries, investigators and reformers eventually exposed the violence to the outside world. "
            "British consul Roger Casement published an investigative report in 1904. Reformers such as E. D. Morel helped build an international campaign against the system. "
            "In 1908, the Belgian government took control of the territory from Leopold. But the suffering had already been enormous. "
            "Estimates of the population loss vary greatly, and historians cannot establish one exact death toll. "
            "Here is the question that makes this history so uncomfortable: How could a ruler who publicly claimed to be bringing civilization to Africa become associated with one of the most brutal colonial systems in modern history?"
        ),
    },
    {
        "slug": "today_05_haitian_revolution",
        "title": "The Slave Revolution That Terrified the World",
        "narration": (
            "What happens when the people treated as property decide to become free? "
            "In 1791, one of the most important revolutions in world history began in the French colony of Saint-Domingue, now Haiti. "
            "At the time, Saint-Domingue was one of the richest colonies in the world. Its wealth came from sugar and coffee plantations, powered by the forced labor of enslaved Africans. The conditions were brutal. "
            "Then came the French Revolution, which spread ideas about liberty and equality. But there was a contradiction. How could France talk about human rights while millions of people in its colonies remained enslaved? "
            "In August 1791, a major uprising began among enslaved people in Saint-Domingue. "
            "The revolution developed into a complicated conflict involving enslaved rebels, free people of color, French forces, Spanish forces and British forces. "
            "One of its most important leaders was Toussaint Louverture. He helped build a powerful revolutionary army and eventually took control of much of the colony. "
            "In 1802, Napoleon sent a large French expedition to restore French control. Toussaint was captured and deported to France, where he died in prison in 1803. "
            "But the revolution did not end. Jean-Jacques Dessalines and other leaders continued fighting. "
            "On January 1, 1804, Haiti declared independence. It became the first independent Black republic and the first country established through a successful revolution by enslaved people. "
            "Yet its freedom came with a terrible price. France later demanded a massive financial indemnity from Haiti in exchange for recognizing its independence. Haiti agreed to pay, creating a debt burden that damaged its economy for generations. "
            "And here is the question: Why did a revolution that proved freedom was possible become a source of fear and punishment for the very people who had won it?"
        ),
    },
    {
        "slug": "today_06_atomic_bomb_1945",
        "title": "Was the Atomic Bomb Really Necessary?",
        "narration": (
            "Two cities were destroyed by weapons the world had never seen before. But was it the only way to end the war? "
            "In August 1945, World War Two was approaching its final stage. Germany had already surrendered, but Japan was still fighting. "
            "On August 6, the United States dropped an atomic bomb on Hiroshima. Three days later, another atomic bomb was dropped on Nagasaki. "
            "The destruction was catastrophic. Buildings disappeared. Fires spread across entire districts. Thousands of people died immediately, while many more suffered from injuries and radiation sickness. "
            "The exact death toll remains uncertain, but the human cost was enormous. "
            "President Harry Truman defended the decision as a way to end the war and avoid a potentially devastating invasion of Japan. "
            "Supporters argue that the bombings forced Japan to surrender and prevented even greater losses. "
            "But critics question whether the bombings were necessary. They point out that Japan was already under enormous military pressure, its cities had been heavily bombed, and the Soviet Union entered the war against Japan on August 8. "
            "Some historians argue that Soviet entry, the atomic attacks and internal Japanese political struggles all played important roles in the surrender. "
            "Japan announced its surrender on August 15, 1945. But the debate did not end. "
            "There is no single universally accepted answer to what would have happened without the bombs. "
            "And that leaves us with one of the hardest questions in modern history: If using a weapon against civilians can shorten a war, does that make the decision morally justified?"
        ),
    },
    {
        "slug": "today_07_titanic_1912",
        "title": "Titanic: The Disaster That Could Have Been Less Deadly",
        "narration": (
            "The Titanic was called practically unsinkable. But it sank on its very first voyage. "
            "On April 10, 1912, the Titanic left Southampton, England, carrying more than 2,200 passengers and crew members. It was one of the largest and most luxurious ships ever built. "
            "But on the night of April 14, the ship struck an iceberg in the North Atlantic. The collision damaged several compartments below the waterline. Water began flooding into the ship. "
            "At first, many passengers did not understand how serious the situation was. Then came the evacuation. "
            "But the Titanic did not carry enough lifeboat capacity for everyone on board. There were only enough lifeboat seats for about half the people aboard. "
            "Another major problem was confusion during the evacuation. Some lifeboats left with empty seats, while many passengers were unable to reach safety. "
            "The ship sank in the early hours of April 15. More than 1,500 people died. "
            "And the tragedy exposed serious failures in maritime safety. During the American Senate investigation, witnesses were questioned about ice warnings, ship speed, lifeboat shortages, emergency procedures and the response of nearby ships. "
            "The disaster led to major changes in international maritime safety rules, including requirements for lifeboats and continuous radio watches. "
            "But Titanic's story is not just about an iceberg. It is also about decisions, preparation and how people respond when disaster strikes. "
            "If the warnings had been taken more seriously and every passenger had had a place in a lifeboat, how many lives could have been saved?"
        ),
    },
    {
        "slug": "today_08_aztec_conquest",
        "title": "The Aztec Empire Was Not Defeated by 500 Spaniards Alone",
        "narration": (
            "You have probably heard that a few hundred Spanish soldiers destroyed the mighty Aztec Empire. But that story leaves out something extremely important. "
            "In 1519, Hernan Cortes arrived in Mexico with a relatively small Spanish expedition. He encountered the powerful Mexica Empire, whose capital was Tenochtitlan. "
            "The city was enormous, wealthy and highly developed. But the Spanish were not fighting alone. "
            "Many Indigenous communities had serious conflicts with Aztec rule. One of the most important groups was the Tlaxcalans, who became major allies of Cortes. "
            "Their warriors, knowledge of the region and military support were essential to the Spanish campaign. "
            "The Spanish also had horses, steel weapons and firearms. But another enemy was spreading through the region: smallpox. "
            "The disease had been introduced to the Americas through European contact and devastated Indigenous populations who had no previous exposure to it. "
            "In 1520, smallpox weakened the population of Tenochtitlan. The following year, Spanish forces and their Indigenous allies surrounded the city. They cut off supplies and attacked by land and water. "
            "After months of fighting, Tenochtitlan fell in August 1521. The Aztec Empire was destroyed, and Spanish colonial rule expanded across the region. "
            "But the popular story of a tiny European army defeating an enormous empire by itself is misleading. Indigenous allies were not just spectators. They were central participants in the conquest. "
            "And now consider this: If the Spanish had not found powerful Indigenous allies, would the Aztec Empire have survived the invasion?"
        ),
    },
    {
        "slug": "today_09_constantinople_1453",
        "title": "The Empire That Fell After Surviving a Thousand Years",
        "narration": (
            "This city survived centuries of wars, but one young ruler finally broke its defenses. "
            "The city was Constantinople, capital of the Byzantine Empire. It had been one of the most important cities in the world for more than a thousand years. "
            "Its massive defensive walls had protected it from countless attacks. But in 1453, a new enemy arrived. "
            "The Ottoman Sultan Mehmed II wanted to capture the city. He was only 21 years old. He brought a powerful army and enormous cannons capable of damaging the city's famous walls. "
            "The Byzantine emperor, Constantine XI, had far fewer soldiers and desperately needed help from Western Europe. Some European forces and volunteers arrived, but the defenders were heavily outnumbered. "
            "The Ottoman siege began in April 1453. For weeks, the city resisted. The defenders repaired damaged walls while Ottoman cannons continued firing. "
            "Mehmed even found a way to move Ottoman ships overland into the Golden Horn, bypassing the harbor defenses. "
            "On May 29, the Ottomans launched their final assault. The defenses collapsed, and Ottoman soldiers entered the city. "
            "Constantine XI died during the fighting, although the exact circumstances of his death remain uncertain. "
            "The city was captured, and the Byzantine Empire came to an end. Mehmed entered Constantinople and made it an important center of the Ottoman Empire. "
            "The conquest was a turning point in world history. But the fall of the city raises a fascinating question: If Constantinople had received stronger military support from Western Europe, could the Byzantine Empire have survived for another century?"
        ),
    },
    {
        "slug": "today_10_french_revolution_terror",
        "title": "The Revolution That Started by Promising Freedom and Ended in Terror",
        "narration": (
            "A revolution began by demanding freedom, but eventually started executing people in the name of that freedom. "
            "In 1789, France was facing a serious crisis. The government was deeply in debt, food prices were rising, and ordinary people were angry about inequality. "
            "French society was divided into three estates. The clergy and nobility enjoyed privileges, while the common people carried much of the tax burden. "
            "In July 1789, revolutionaries stormed the Bastille, a symbol of royal authority. The revolution spread. "
            "The monarchy was eventually abolished, and King Louis XVI was executed in January 1793. "
            "But France was surrounded by enemies, facing internal rebellions and struggling to protect the new republic. "
            "A revolutionary government called the Committee of Public Safety gained enormous power. One of its leading figures was Maximilien Robespierre. He argued that extraordinary measures were needed to defend the revolution. "
            "This period became known as the Reign of Terror. Thousands of people were executed, including political opponents and people accused of being enemies of the revolution. The guillotine became a symbol of the period. "
            "In June 1794, a new law made trials before the Revolutionary Tribunal even more dangerous by restricting defendants' rights and allowing convictions with limited evidence. "
            "Eventually, Robespierre lost political support. On July 27, 1794, he was arrested. The following day, he was executed. The Terror began to end. "
            "But the French Revolution did not create a stable democracy immediately. Political instability continued, eventually helping Napoleon Bonaparte rise to power. "
            "And here is the final question: When a revolution claims to fight tyranny, how does it decide when its own use of violence has gone too far?"
        ),
    },
]


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    queue = []
    vault_path = os.path.join(str(OUTPUT_DIR), "scripts_vault.json")
    vault = []
    if os.path.exists(vault_path):
        try:
            vault = json.load(open(vault_path, "r", encoding="utf-8"))
        except Exception:
            vault = []

    for idx, item in enumerate(TODAY_VIDEOS):
        sid = item["slug"]
        title = item["title"]
        narration = " ".join(item["narration"].split())
        seo = story_planner.generate_youtube_metadata(title, narration)

        print(f"[{idx+1}/10] Preparing audio & 3D plan: {title}")
        voice_wav, v_st, duration, words = audio_studio.prepare_voice_and_words(
            narration, sid, voice_preset="kokoro_studio"
        )
        plan = story_planner.build_short_plan_from_script(
            title=title,
            script_text=narration,
            words=words,
            duration=duration,
            fps=30,
            show_captions=True,
        )
        misses = qa_critic.verify_camera_coverage(plan)
        if misses:
            print(f"  [!] CAMERA COVERAGE MISSES ({len(misses)}): {misses[:3]}")
        else:
            print(f"  [+] Camera coverage verified: 0 misses across {len(plan['shots'])} shots ({duration:.1f}s)")

        plan_path = os.path.join(str(OUTPUT_DIR), f"plan_{sid}.json")
        with open(plan_path, "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=2, ensure_ascii=False)

        is_dark = any(w in narration.lower() for w in ("killed", "fear", "horrifying", "terror", "guillotine", "sank", "atomic", "execution", "witch", "brutal"))
        mix_wav = audio_studio.finish_plan_soundtrack(v_st, words, duration, plan, sid, is_dark=is_dark)

        entry = {
            "id": sid,
            "title": title,
            "full_narration": narration,
            "voice_preset": "kokoro_studio",
            "word_count": len(narration.split()),
            "est_duration": f"{int(duration // 60)}:{int(duration % 60):02d}",
            "suggested_title": seo["youtube_title"],
            "suggested_desc": seo["description"],
            "tags": seo["tags"],
            "batch_date": "2026-12-02",
        }
        vault = [v for v in vault if v.get("id") != sid]
        vault.insert(idx, entry)

        queue.append({
            "index": idx + 1,
            "script_id": sid,
            "title": title,
            "youtube_title": seo["youtube_title"],
            "description": seo["description"],
            "tags": seo["tags"],
            "plan_path": plan_path,
            "mix_wav": mix_wav,
            "duration": round(duration, 2),
            "frames": plan["durationFrames"],
            "shots": len(plan["shots"]),
            "video_filename": f"short_{sid}.mp4",
        })

    audio_studio.release_audio_models()

    with open(vault_path, "w", encoding="utf-8") as f:
        json.dump(vault, f, indent=2, ensure_ascii=False)
    queue_path = os.path.join(str(OUTPUT_DIR), "today_queue.json")
    with open(queue_path, "w", encoding="utf-8") as f:
        json.dump(queue, f, indent=2, ensure_ascii=False)
    print(f"[+] Prepared all 10 scripts cleanly -> {queue_path}")


if __name__ == "__main__":
    main()
