# 🛡️ NetGuard

**Monitorim i internetit dhe i pajisjeve për biznese të vogla në Kosovë – me lajmërim të menjëhershëm në Viber/SMS.**

> ⚠️ **Prototip demonstrues – të dhënat janë të simuluara.**
> Ky repozitor përmban një prototip të klikueshëm për një projekt universitar (plan biznesi).
> Nuk bëhet asnjë skanim real i rrjetit, nuk ka harduer real dhe nuk dërgohet asnjë mesazh real Viber/SMS.

---

## 📌 Çfarë është NetGuard?

NetGuard është një shërbim me abonim mujor për biznese të vogla – markete, kafene, barnatore, zyre – që **nuk kanë staf IT**.

Një pajisje e vogël e instaluar te biznesi (**NetGuard Box**, shih më poshtë) kontrollon vazhdimisht:

- lidhjen me internetin (online/offline, shpejtësia),
- pajisjet kryesore: **routerin, arkën fiskale, POS-in, printerin, kamerat dhe kompjuterin**.

Kur diçka bie, pronari merr **menjëherë** një mesazh në Viber/SMS, bashkë me **shkakun e mundshëm**:

| Shkaku | Si e dallon NetGuard |
|---|---|
| ⚡ **Rrymë** | Të gjitha pajisjet fiken njëkohësisht; NetGuard kalon në bateri rezervë dhe lajmëron përmes 4G. |
| 🌐 **ISP** | Routeri dhe rrjeti lokal punojnë, por nuk ka lidhje me internetin. |
| 🔧 **Pajisje** | Interneti punon, por një pajisje e caktuar (p.sh. arka fiskale) nuk përgjigjet. |

Shembull lajmërimi:

> ⚠️ NetGuard: Ra interneti nga ISP-ja në Market Demo (14:32). Routeri juaj punon në rregull.

Në fund të muajit, NetGuard gjeneron një **raport** me të gjitha ndërprerjet – përfshirë një raport të veçantë që pronari mund t'ia dërgojë **ISP-së** si dëshmi.

---

## 📦 Pajisja NetGuard Box

- Në produktin real, NetGuard Box është një pllakë **ESP32** me **modem 4G LTE** të integruar (p.sh. LilyGO T-A7670E) dhe një **bateri rezervë 18650**.
- Lidhet me rrjetin e biznesit përmes **Wi-Fi** dhe kontrollon lidhjen me internetin dhe pajisjet e monitoruara (router, arkë fiskale, POS, printer, kamera, kompjuter).
- **4G përdoret vetëm gjatë ndërprerjeve** për të raportuar në cloud, i cili pastaj dërgon lajmërimin Viber/SMS. Kështu përdorimi i internetit mobil është minimal.
- Falë baterisë, Box-i vazhdon të punojë edhe kur bie rryma, prandaj mund të dallojë nëse shkaku ishte **rënia e rrymës**, **ndërprerja nga ISP-ja** apo **problemi me një pajisje**.
- **Në këtë prototip, Box-i dhe të gjitha të dhënat janë të simuluara.**

---

## 🧪 Ky është prototip

- Gjendja e pajisjeve dhe ndërprerjet gjenerohen nga **`simulator.py`** me numra të rastësishëm me *seed* fiks (të dhënat duken njësoj në çdo nisje).
- Historiku i **30 ditëve të fundit** rikrijohet sa herë niset aplikacioni.
- Butonat **"Simulo problem"** në panel ndryshojnë gjendjen live: *Bie rryma*, *Bie interneti (ISP)*, *Arka nuk komunikon*, *Kamera offline*, *Rikthe gjendjen normale*.
- Lajmërimet Viber shfaqen vetëm në ekran (njoftim + mockup telefoni).
- Bizneset **"Market Demo"** dhe **"Barnatore Demo"** janë fiktive.

---

## 🖼️ Pamje nga aplikacioni

> Vendosni pamjet e ekranit në dosjen `docs/screenshots/` me emrat më poshtë.

| Faqja | Pamja |
|---|---|
| Ballina | ![Ballina](docs/screenshots/ballina.png) |
| Paneli | ![Paneli](docs/screenshots/paneli.png) |
| Lajmërimet | ![Lajmërimet](docs/screenshots/lajmerimet.png) |
| Raporti mujor | ![Raporti mujor](docs/screenshots/raporti.png) |
| Raporti për ISP-në (PDF) | ![Raporti ISP](docs/screenshots/raporti-isp.png) |
| Paketat | ![Paketat](docs/screenshots/paketat.png) |
| Lokacionet | ![Lokacionet](docs/screenshots/lokacionet.png) |

---

## ✨ Faqet dhe funksionalitetet

1. **Ballina** – prezantimi, problemi, si funksionon (3 hapa), butoni *Shiko demo*.
2. **Paneli** – për *Market Demo, Prishtinë*: statusi i internetit, shpejtësia (me grafik live të 60 minutave të fundit), uptime, pajisjet me ngjyra (jeshile = punon, portokalli = paralajmërim, e kuqe = problem), diagnoza automatike dhe butonat e simulimit. Përditësohet live çdo 3 sekonda.
3. **Lajmërimet** – historiku me kohë, pajisje, shkak, kohëzgjatje; filtra sipas shkakut; mockup i telefonit me bisedën Viber.
4. **Raporti mujor** – grafiku i ndërprerjeve për ditë (Chart.js), koha totale pa internet, ndarja sipas shkakut (rrymë / ISP / pajisje) dhe butoni **"Shkarko raportin për ISP-në (PDF)"**.
5. **Paketat** – Bazë (15€), Standard (29€), Pro (49€), NetGuard Care (99–149€) + tabela krahasuese.
6. **Lokacionet** – *Barnatore Demo* me 2 lokacione (Prishtinë & Prizren) për të treguar paketën Pro.

> 📄 **PDF-ja:** butoni hap një faqe A4 të përgatitur për printim dhe hap automatikisht dialogun e printimit – zgjidhni **"Ruaj si PDF" / "Save as PDF"**. Nuk nevojitet asnjë librari shtesë.

---

## 🚀 Si ta nisni

Kërkohet **Python 3.9+**.

```bash
pip install -r requirements.txt
python app.py
```

Pastaj hapni në shfletues: **http://127.0.0.1:5000**

Këshilla për prezantim:

1. Hapni **Panelin** dhe klikoni *Bie interneti (ISP)* → statusi bëhet i kuq dhe shfaqet njoftimi "Viber".
2. Klikoni *Rikthe gjendjen normale* → gjithçka kthehet në të gjelbër.
3. Kaloni te **Lajmërimet** dhe **Raporti mujor** për të parë ndërprerjen e regjistruar.
4. Butoni **"↺ Rivendos të dhënat demo"** në fund të faqes rikthen gjendjen fillestare.

Chart.js dhe fontet përfshihen lokalisht (`static/vendor/`, `static/fonts/`), kështu që demo punon **edhe pa internet**.

---

## 🗂️ Struktura e projektit

```
NetGuard/
├── app.py                  # Aplikacioni Flask: faqet dhe API JSON
├── simulator.py            # Simulatori: pajisjet, ndërprerjet, raportet (të dhëna të simuluara)
├── requirements.txt        # Varësitë (vetëm Flask)
├── data/                   # Databaza SQLite (krijohet automatikisht, nuk ruhet në Git)
├── templates/
│   ├── base.html           # Skeleti HTML + banneri "Prototip demonstrues"
│   ├── site.html           # Struktura e faqeve publike (navigim sipër + footer)
│   ├── app.html            # Struktura e aplikacionit (menyja anësore + shiriti sipër)
│   ├── _macros.html        # Komponentë: mockup i telefonit Viber, etiketat e shkakut/statusit
│   ├── index.html          # Ballina
│   ├── dashboard.html      # Paneli
│   ├── alerts.html         # Lajmërimet
│   ├── report.html         # Raporti mujor (Chart.js)
│   ├── report_isp.html     # Raporti për ISP-në (faqe për printim / PDF)
│   ├── packages.html       # Paketat
│   └── locations.html      # Pamja me shumë lokacione (Pro)
├── static/
│   ├── css/style.css       # Dizajni (responsive, ngjyrat e statusit)
│   ├── js/common.js        # Njoftimet, ikonat, menyja në celular
│   ├── js/dashboard.js     # Përditësimi live i panelit, grafiku i shpejtësisë, simulimi
│   ├── img/logo.svg        # Logoja
│   ├── img/icons.svg       # Seti i ikonave SVG (sprite)
│   ├── fonts/              # IBM Plex Sans & IBM Plex Mono (lokale)
│   └── vendor/             # Chart.js
└── docs/screenshots/       # Pamjet e ekranit për README
```

### API (përdoret nga JavaScript-i)

| Metoda | Rruga | Përshkrimi |
|---|---|---|
| `GET` | `/api/status?lokacioni=1` | Gjendja live e një lokacioni |
| `POST` | `/api/simulo` | Simulon një problem: `{"lokacioni": 1, "scenario": "power" \| "isp" \| "fiscal" \| "camera" \| "restore"}` |
| `GET` | `/api/lokacionet` | Gjendja e të gjitha lokacioneve të *Barnatore Demo* |

### Teknologjitë

Python · Flask · SQLite · HTML/CSS · JavaScript (vanilla) · Chart.js · IBM Plex (font, licenca SIL Open Font License)

---

## 👥 Ekipi

- Dua Bilalli
- Pranvera Gashi
- Rrezon Ibishi
- Ruvejda Hamza
- Sara Kyçyku

**Lënda:** Ndërmarrësia dhe Inovacioni
**Fakulteti:** FIEK – Fakulteti i Inxhinierisë Elektrike dhe Kompjuterike, Universiteti i Prishtinës

---

<sub>Prototip demonstrues – të dhënat janë të simuluara. Çmimet janë orientuese dhe pjesë e planit të biznesit të projektit.</sub>
