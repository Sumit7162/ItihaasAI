"""Download Indian history articles from English Wikipedia (CC BY-SA 4.0) into data/wikipedia.jsonl.

One request at a time, to respect Wikipedia's rate limit. Safe to stop and rerun: it resumes.
"""
import json, re, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "wikipedia.jsonl"
API = "https://en.wikipedia.org/w/api.php?"
SKIP = {"references", "notes", "citations", "sources", "bibliography", "further reading", "external links",
        "see also", "footnotes", "in popular culture", "gallery", "works cited", "explanatory notes", "filmography"}
PAUSE = 2.0  # seconds between requests
TITLES = """
History of India|Outline of ancient India|Indus Valley Civilisation|Harappa|Mohenjo-daro|Dholavira|Lothal|Kalibangan|Rakhigarhi|Mehrgarh|Indus script|Bhimbetka rock shelters|South Asian Stone Age
Vedic period|Rigveda|Vedas|Upanishads|Indo-Aryan migrations|Kuru kingdom|Videha|Mahajanapadas|Varna (Hinduism)|Caste system in India|Mahabharata|Ramayana|Arthashastra|Manusmriti
Magadha|Haryanka dynasty|Bimbisara|Ajatashatru|Shishunaga dynasty|Nanda Empire|Mahapadma Nanda|Dhana Nanda|Vajjika League|Kosala|Avanti (region)|Gandhara
The Buddha|Buddhism|History of Buddhism in India|Mahavira|Jainism|Ajivika|Buddhist councils|Charvaka
Indian campaign of Alexander the Great|Battle of the Hydaspes|Porus|Taxila|Pataliputra|Nalanda mahavihara|Vikramashila
Maurya Empire|Chandragupta Maurya|Bindusara|Ashoka|Chanakya|Kalinga War|Edicts of Ashoka|Megasthenes|Indica (Megasthenes)|Pillars of Ashoka|Lion Capital of Ashoka|Sanchi|Seleucid–Mauryan war
Shunga Empire|Pushyamitra Shunga|Kanva dynasty|Satavahana dynasty|Gautamiputra Satakarni|Kharavela|Indo-Greek Kingdom|Menander I|Indo-Scythians|Western Satraps|Rudradaman I|Indo-Parthian Kingdom|Kushan Empire|Kanishka|Sangam period|Sangam literature|Silk Road|Indo-Roman trade relations
Gupta Empire|Chandragupta I|Samudragupta|Chandragupta II|Kumaragupta I|Skandagupta|Allahabad Pillar inscription|Iron pillar of Delhi|Kalidasa|Aryabhata|Varāhamihira|Brahmagupta|Sushruta|Faxian|Ajanta Caves|Ellora Caves|Vakataka dynasty|Prabhavatigupta|Alchon Huns|Mihirakula|Yashodharman
Harsha|Pushyabhuti dynasty|Xuanzang|Banabhatta|Shashanka|Pala Empire|Dharmapala of Bengal|Sena dynasty|Gurjara-Pratihara dynasty|Mihira Bhoja|Rashtrakuta Empire|Amoghavarsha|Tripartite Struggle|Rajput|Prithviraj Chauhan|Chahamanas of Shakambhari|Paramara dynasty|Bhoja|Chandelas of Jejakabhukti|Khajuraho Group of Monuments|Gahadavala dynasty|Solanki dynasty|Chaulukya dynasty|Karkota dynasty|Lalitaditya Muktapida|Kalhana|Rajatarangini
Chola Empire|Chola dynasty|Rajaraja I|Rajendra I|Brihadisvara Temple, Thanjavur|Chola invasion of Srivijaya|Pandya dynasty|Chera dynasty|Pallava dynasty|Narasimhavarman I|Group of Monuments at Mahabalipuram|Chalukya dynasty|Pulakeshin II|Western Chalukya Empire|Hoysala Kingdom|Kakatiya dynasty|Rudrama Devi|Yadavas of Devagiri|Eastern Ganga dynasty|Konark Sun Temple
Umayyad campaigns in India|Muhammad ibn al-Qasim|Mahmud of Ghazni|Somnath temple|Al-Biruni|Muhammad of Ghor|First Battle of Tarain|Second Battle of Tarain
Delhi Sultanate|Mamluk dynasty (Delhi)|Qutb ud-Din Aibak|Iltutmish|Razia Sultana|Ghiyas ud din Balban|Qutb Minar|Khalji dynasty|Alauddin Khalji|Malik Kafur|Tughlaq dynasty|Muhammad bin Tughluq|Firuz Shah Tughlaq|Ibn Battuta|Timur|Sayyid dynasty|Lodi dynasty|Sikandar Khan Lodi|Ibrahim Khan Lodi|Amir Khusrau|Bahmani Sultanate|Deccan sultanates|Bengal Sultanate|Gujarat Sultanate|Mahmud Gawan
Vijayanagara Empire|Harihara I|Bukka Raya I|Deva Raya II|Krishnadevaraya|Battle of Talikota|Hampi|Rani Durgavati|Maharana Kumbha|Rana Sanga|Kingdom of Mewar|Ahom kingdom|Lachit Borphukan|Battle of Saraighat|Kingdom of Mysore
Bhakti movement|Ramanuja|Adi Shankara|Kabir|Guru Nanak|Mirabai|Tulsidas|Chaitanya Mahaprabhu|Surdas|Tukaram|Dnyaneshwar|Basava|Sufism in India|Mu'in al-Din Chishti|Nizamuddin Auliya
Mughal Empire|Babur|First Battle of Panipat|Battle of Khanwa|Humayun|Sher Shah Suri|Sur Empire|Second Battle of Panipat|Hemu|Akbar|Din-i Ilahi|Mansabdar|Birbal|Todar Mal|Abu'l-Fazl ibn Mubarak|Ain-i-Akbari|Battle of Haldighati|Maharana Pratap|Jahangir|Nur Jahan|Shah Jahan|Mumtaz Mahal|Taj Mahal|Red Fort|Dara Shikoh|Aurangzeb|Bahadur Shah I|Nader Shah's invasion of India|Bahadur Shah Zafar|Mughal architecture|Mughal painting|Fatehpur Sikri|Chand Bibi|Jizya
Maratha Empire|Shivaji|Sambhaji|Rajaram I|Tarabai|Shahu I|Peshwa|Balaji Vishwanath|Bajirao I|Balaji Baji Rao|Third Battle of Panipat|Madhavrao I|Nana Fadnavis|Mahadaji Shinde|Ahilyabai Holkar|Treaty of Purandar (1665)|Afzal Khan (general)|Battle of Pratapgad|Ashta Pradhan|Tanaji Malusare|Mughal–Maratha Wars|First Anglo-Maratha War|Second Anglo-Maratha War|Third Anglo-Maratha War|Jijabai|Kanhoji Angre
Sikhism|Guru Arjan|Guru Hargobind|Guru Tegh Bahadur|Guru Gobind Singh|Khalsa|Banda Singh Bahadur|Sikh Empire|Ranjit Singh|First Anglo-Sikh War|Second Anglo-Sikh War|Duleep Singh|Golden Temple|Misl
Vasco da Gama|Portuguese India|Afonso de Albuquerque|Dutch East India Company|French India|Joseph François Dupleix|Carnatic wars|East India Company|Battle of Plassey|Siraj ud-Daulah|Mir Jafar|Mir Qasim|Battle of Buxar|Robert Clive|Treaty of Allahabad|Great Bengal famine of 1770|Company rule in India|Warren Hastings|Regulating Act 1773|Pitt's India Act|Charles Cornwallis, 1st Marquess Cornwallis|Permanent Settlement|Ryotwari|Mahalwari|Richard Wellesley, 1st Marquess Wellesley|Subsidiary alliance|Hyder Ali|Tipu Sultan|Anglo-Mysore Wars|Lord William Bentinck|James Broun-Ramsay, 1st Marquess of Dalhousie|Doctrine of lapse|Oudh State|Nizam of Hyderabad
Indian Rebellion of 1857|Causes of the Indian Rebellion of 1857|Mangal Pandey|Rani of Jhansi|Tatya Tope|Nana Saheb Peshwa II|Kunwar Singh|Begum Hazrat Mahal|Siege of Delhi|Siege of Lucknow|Vellore Mutiny|Sannyasi rebellion|Santhal rebellion|Birsa Munda|Indigo revolt|Moplah Rebellion|Tilka Manjhi|Kittur Chennamma|Velu Nachiyar|Veerapandiya Kattabomman|Paika Rebellion
British Raj|Government of India Act 1858|Economy of India under the British Raj|Drain theory|Railways in India|History of rail transport in India|Great Famine of 1876–1878|Bengal famine of 1943|Lord Ripon|Robert Bulwer-Lytton, 1st Earl of Lytton|George Curzon, 1st Marquess Curzon of Kedleston|Partition of Bengal (1905)|Swadeshi movement|Ilbert Bill|Vernacular Press Act|English Education Act 1835|Thomas Babington Macaulay|Morley–Minto reforms|Government of India Act 1919|Government of India Act 1935|Lord Mountbatten|Louis Mountbatten, 1st Earl Mountbatten of Burma
Bengal Renaissance|Ram Mohan Roy|Brahmo Samaj|Ishwar Chandra Vidyasagar|Sati (practice)|Dayananda Saraswati|Arya Samaj|Ramakrishna|Swami Vivekananda|Ramakrishna Mission|Jyotirao Phule|Savitribai Phule|Syed Ahmad Khan|Aligarh Movement|Pandita Ramabai|Annie Besant|Narayana Guru|Periyar|Self-Respect Movement|Rabindranath Tagore|Bankim Chandra Chatterjee|Vande Mataram
Indian independence movement|Indian National Congress|Allan Octavian Hume|Dadabhai Naoroji|Gopal Krishna Gokhale|Bal Gangadhar Tilak|Lala Lajpat Rai|Bipin Chandra Pal|Surendranath Banerjee|Sri Aurobindo|All-India Muslim League|Lucknow Pact|Indian Home Rule movement|Ghadar Movement|Khudiram Bose|Anushilan Samiti|Vinayak Damodar Savarkar|Rowlatt Act|Jallianwala Bagh massacre|Khilafat Movement|Non-cooperation movement (1919–1922)|Chauri Chaura incident|Swaraj Party|Simon Commission|Nehru Report|Purna Swaraj|Salt March|Civil disobedience movement|Gandhi–Irwin Pact|Round Table Conferences (India)|Poona Pact|Communal Award|Quit India Movement|Cripps Mission|1946 Cabinet Mission to India|Direct Action Day|Royal Indian Navy mutiny|Indian National Army|Indian National Army trials|Azad Hind|Kakori conspiracy|Hindustan Socialist Republican Association|Chittagong armoury raid|Champaran Satyagraha|Kheda Satyagraha|Bardoli Satyagraha|Satyagraha
Mahatma Gandhi|Assassination of Mahatma Gandhi|Jawaharlal Nehru|Vallabhbhai Patel|Subhas Chandra Bose|Bhagat Singh|Chandra Shekhar Azad|Shivaram Rajguru|Sukhdev Thapar|Ashfaqulla Khan|Ram Prasad Bismil|Surya Sen|Udham Singh|B. R. Ambedkar|Maulana Azad|Abul Kalam Azad|Muhammad Ali Jinnah|Khan Abdul Ghaffar Khan|C. Rajagopalachari|Rajendra Prasad|Sarojini Naidu|Kasturba Gandhi|Aruna Asaf Ali|Usha Mehta|Matangini Hazra|Motilal Nehru|Chittaranjan Das|Madan Mohan Malaviya|V. O. Chidambaram Pillai|Subramania Bharati|Alluri Sitarama Raju|Jayaprakash Narayan|Ram Manohar Lohia|Bhikaji Cama
Partition of India|Indian Independence Act 1947|Radcliffe Line|Lahore Resolution|Two-nation theory|Political integration of India|Princely state|Annexation of Hyderabad|Annexation of Junagadh|Annexation of Goa|Indo-Pakistani war of 1947–1948|Constituent Assembly of India|Constitution of India|Republic Day (India)|Independence Day (India)|Flag of India|Jana Gana Mana|States Reorganisation Act, 1956|Sino-Indian War|Indo-Pakistani war of 1965|Indo-Pakistani war of 1971|Lal Bahadur Shastri|Indira Gandhi|The Emergency (India)|Green Revolution in India|Economic liberalisation in India|History of India (1947–present)|Kargil War|Smiling Buddha|Non-Aligned Movement
"""


def fetch(title):
    q = urllib.parse.urlencode({"action": "query", "format": "json", "formatversion": 2, "redirects": 1,
                                "prop": "extracts|info|pageprops", "ppprop": "disambiguation", "inprop": "url",
                                "explaintext": 1, "exsectionformat": "wiki", "titles": title})
    req = urllib.request.Request(API + q, headers={"User-Agent": "history-corpus-builder/1.0"})
    for attempt in range(6):
        try:
            page = json.load(urllib.request.urlopen(req, timeout=30))["query"]["pages"][0]
            break
        except urllib.error.HTTPError as e:
            time.sleep(float(e.headers.get("Retry-After") or 5 * 2 ** attempt) + 2)
        except Exception:
            time.sleep(2 ** attempt)
    else:
        return title, None, "request failed"
    if page.get("missing"):
        return title, None, "no such article"
    if "disambiguation" in page.get("pageprops", {}):
        return title, None, "disambiguation page"
    if len(page.get("extract", "")) < 1500:
        return title, None, "too short"
    return title, page, ""


def sections(text):
    out, heading, skip = [], "", False
    parts = re.split(r"^(={2,6}) *(.+?) *\1 *$", text, flags=re.M)
    out.append(["Introduction", parts[0].strip()])
    skip_level = 0
    for marks, heading, body in zip(parts[1::3], parts[2::3], parts[3::3]):
        level = len(marks)
        if skip_level and level > skip_level:
            continue
        skip_level = level if heading.strip().lower() in SKIP else 0
        body = re.sub(r"\n{2,}", "\n", body).strip()
        if not skip_level and len(body) > 80:
            out.append([heading, body])
    return out


def main():
    titles = list(dict.fromkeys(t.strip() for line in TITLES.split("\n") for t in line.split("|") if t.strip()))
    rows = [json.loads(line) for line in OUT.read_text(encoding="utf-8").splitlines()] if OUT.exists() else []
    done = {r["requested"] for r in rows}
    seen = {r["title"] for r in rows}
    with open(OUT, "a", encoding="utf-8") as f:
        for title in titles:
            if title in done:
                continue
            _, page, why = fetch(title)
            time.sleep(PAUSE)
            if not page or page["title"] in seen:
                print("skipped:", title, "-", why or "same article as another title", flush=True)
                continue
            seen.add(page["title"])
            f.write(json.dumps({"requested": title, "title": page["title"], "url": page["fullurl"],
                                "revision": page["lastrevid"], "sections": sections(page["extract"])},
                               ensure_ascii=False) + "\n")
            f.flush()
    print(f"{len(seen)} articles from {len(titles)} titles")


if __name__ == "__main__":
    main()
