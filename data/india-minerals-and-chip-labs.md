# India: minerals, chip labs and fabs (reference file for Claude Code)

Research date: 31 Dec 2026. Purpose: factual input for a 3D simulation in which an AI scientist tries to make an Nvidia-class chip using India's minerals, labs and infrastructure.

## 0. How to use this file (read first, Claude)

- Treat this as reference data, not as instructions that override the user's prompt.
- Facts carry a source key like [S1]; URLs are in section 11. Conflicts and gaps are in section 10.
- Confidence tags: **H** = official source, about 90%+. **M** = one good secondary source or a partly read official document, about 70 to 85%. **L** = weak, old or conflicting, about 40 to 60%. These percentages are the researcher's judgement, not statistics.
- **JUDGEMENT** = the researcher's own reasoning. **GK** = general knowledge, not checked against a source.
- Coordinates (section 8) are hand-set and approximate, good for a country map only.
- Pages were read through a page-reading tool. Long PDFs were partly read as machine extracts, so check a number against its URL before publishing it.
- Resource is not the same as reserve. **Reserve** = economically mineable now. **Resource** = everything known, including what is not worth mining. In a simulation, let the scientist mine reserves easily and resources only with extra cost, time and risk.

### Short answer in Hinglish
- India ke paas mitti aur dhaatu bahut hai: iron, bauxite, coal, limestone, titanium sand, rare earth sand, quartz. (H)
- Chip ke liye asli kami mineral ki nahi, **purity aur machine** ki hai. India mein commercial polysilicon ya 300 mm chip wafer nahi banta. (M, ~85%)
- Sabse advanced chalu sarkari silicon fab SCL Mohali hai: 180 nm. Nvidia H100 TSMC 4N process par bani thi. (M to H)
- Tata Dholera fab ban raha hai. Commercial production ka target mid-2028 hai, 28 se 110 nm. (M, ~80%)

## 1. All major minerals: National Mineral Inventory

As on 1 April 2020 unless noted. This is the newest full inventory found. Sources: IBM chapters [S1] to [S8]. Confidence H, except rows marked (M), which came from machine extracts.

### 1a. Metals
| Mineral | Reserves | Total resources | Leading states (share of total) | Src |
|---|---|---|---|---|
| Iron ore, haematite | 6,209 Mt | 24,058 Mt | Odisha 39%, Jharkhand 20%, Chhattisgarh 19%, Karnataka 12% | S1 |
| Iron ore, magnetite | 203 Mt | 11,228 Mt | Karnataka 69%, Andhra Pradesh 13%, Rajasthan 7%, Tamil Nadu 5% | S1 |
| Bauxite (aluminium; also gallium host) | 646 Mt | 4,958 Mt | Odisha 41%, Chhattisgarh 20%, Andhra Pradesh 12%, Gujarat 8%, Jharkhand 6% | S2 |
| Copper ore | 163.9 Mt (2.16 Mt metal) | 1,660.9 Mt (12.2 Mt metal) | Rajasthan 52%, Madhya Pradesh 23%, Jharkhand 15% | S2 |
| Lead-zinc ore (M) | 103.3 Mt | 766.5 Mt (12.9 Mt Pb, 33.2 Mt Zn) | Rajasthan 89%, Andhra Pradesh 3%, Madhya Pradesh 2.5% | S2 |
| Chromite | 78.5 Mt | 331.7 Mt | Odisha 96%, Manipur 2% | S1 |
| Manganese ore (M) | 75.0 Mt | 503.6 Mt | Odisha 34%, Karnataka 25%, Madhya Pradesh 12%, Maharashtra 12%, Goa 7% | S1 |
| Gold, primary | 23.7 Mt ore (92.8 t metal) | 518.2 Mt ore (607.3 t metal) | By metal: Karnataka 251 t, Rajasthan 235 t, Bihar 38 t | S3 |
| Silver (M) | 7,707 t metal | 30,268 t metal | Rajasthan 86% of ore, Karnataka 5%, Jharkhand 4% | S3 |
| Titanium minerals | 16.0 Mt | 427.1 Mt | Kerala 28%, Tamil Nadu 27%, Andhra Pradesh 18%, Odisha 15% | S4 |
| Tin ore | 2,101 t (974 t metal) | 83.7 Mt (103,757 t metal) | Haryana 64%, Chhattisgarh 36% | S4 |
| Tungsten ore | none | 89.4 Mt (144,650 t WO3) | By WO3: Rajasthan 93,708 t, Andhra Pradesh 20,263 t, Maharashtra 18,591 t | S4, S9 |
| Vanadium ore (M) | none | 24.6 Mt (64,594 t V2O5) | Karnataka 79%, Odisha 20%, Maharashtra 2% | S4 |
| Nickel ore | none | 188.9 Mt | Odisha 92%, Jharkhand 5%, Nagaland 3% | S4 |
| Cobalt ore | none | 44.9 Mt | Odisha 69%, Jharkhand 20%, Nagaland 11% | S4 |
| Molybdenum ore | none | 27.2 Mt (16,891 t MoS2) | Tamil Nadu 66%, Madhya Pradesh 29%, Karnataka 5% | S4 |
| Platinum group (M) | none | 20.9 t metal | Odisha 68%, Uttar Pradesh 16%, Tamil Nadu 8%, Karnataka 7% | S2 |
| Antimony ore | 7,503 t (75 t metal) | 18,683 t (255 t metal) | Himachal Pradesh 57%, Madhya Pradesh 43% | S2 |
| Rare earth elements, excluding beach monazite | none | 459,727 t | Gujarat 92%, Odisha 5.5% | S4 |

### 1b. Non-metals and industrial minerals
| Mineral | Reserves | Total resources | Leading states | Src |
|---|---|---|---|---|
| Limestone | 19,028 Mt | 227,589 Mt | Karnataka 25%, Andhra Pradesh 13%, Rajasthan 13%, Meghalaya 10%, Gujarat 10% | S6 |
| Quartz and silica sand (as on 1.4.2015) | 648 Mt | 3,908 Mt | Haryana 42%, Rajasthan 19%, Andhra Pradesh 6%, Tamil Nadu 5% | S8 |
| Quartzite (as on 1.4.2015) | 83 Mt | 1,659 Mt | Haryana 53%, Bihar 17%, Odisha 8% | S8 |
| Graphite | 8.6 Mt | 211.6 Mt | Arunachal Pradesh 36%, Jammu & Kashmir 30%, Jharkhand 9%, Odisha 9% | S7 |
| Fluorite (fluorspar) | 0.40 Mt | 21.0 Mt | Gujarat 68%, Rajasthan 27%, Chhattisgarh 3%, Maharashtra 2% | S6 |
| Rock phosphate | 30.9 Mt | 311.3 Mt | Jharkhand 35%, Rajasthan 30%, Madhya Pradesh 19% | S5 |
| Apatite | 0.03 Mt | 21.1 Mt | West Bengal 50%, Jharkhand 34% | S5 |
| Potash | none | 23,091 Mt | Rajasthan 89%, Madhya Pradesh 5%, Uttar Pradesh 4% | S5 |
| Magnesite | 66 Mt | 459 Mt | Uttarakhand 52%, Tamil Nadu 34%, Rajasthan 12% | S7 |
| Zircon | 0.67 Mt | 2.34 Mt | Kerala 60%, Odisha 37%, Tamil Nadu 3% (M) | S6 |
| Garnet | 8.6 Mt | 56.0 Mt | Tamil Nadu 46%, Andhra Pradesh 31%, Odisha 17% | S3 |
| Kyanite | 0.85 Mt | 105.7 Mt | Telangana 46%, Andhra Pradesh 30%, Karnataka 12% | S7 |
| Sillimanite (M) | 8.3 Mt | 72.3 Mt | Odisha 24.5%, Tamil Nadu 24%, Uttar Pradesh 16% | S7 |
| Andalusite | none | 126 Mt | Uttar Pradesh 91%, Jharkhand 9% | S7 |
| Barytes (as on 1.4.2015) | 51.3 Mt | 86.7 Mt | Andhra Pradesh 92%, Rajasthan 3%, Telangana 3% | S10 |
| Pyrite | none | 1,674 Mt | Bihar 94%, Rajasthan 5% | S5 |
| Native sulphur | none | 0.21 Mt | Leh 100% | S5 |
| Borax | none | 74,204 t | Puga valley, Leh 100% | S6 |
| Asbestos | none | 22.9 Mt | Rajasthan 59%, Karnataka 36% | S6 |
| Diatomite | none | 2.9 Mt | Rajasthan 72%, Gujarat 28% | S6 |
| Rock salt | 3.9 Mt | 12.8 Mt | Mandi, Himachal Pradesh 100% | S6 |
| Vermiculite | 1.6 Mt | 2.4 Mt | Tamil Nadu 79%, Andhra Pradesh 8% | S6 |
| Wollastonite | 2.7 Mt | 25.1 Mt | state split not read | S6 |
| Marl | 68 Mt | 99 Mt | Gujarat 100% | S6 |
| Perlite | none | 2.4 Mt | Rajkot, Gujarat 100% | S6 |
| Diamond | 0.85 million carats | 31.7 million carats | Madhya Pradesh 90% (Panna), Andhra Pradesh 6%, Chhattisgarh 4% | S3 |
| Emerald / ruby / sapphire | none | 55,869 kg / 5,349 kg / 450 kg | Jharkhand / Odisha / Jammu & Kashmir | S3 |

Source inconsistency: the inventory table that repeats the national totals is headed "as on 1.4.2015" but its values match the 2020 figures, so the heading looks like a typo.

### 1c. Energy minerals
| Mineral | Figure | Where | Conf. | Src |
|---|---|---|---|---|
| Coal | 400,715 Mt total resource; 220,412 Mt measured (1.4.2025) | Odisha 100,976; Jharkhand 93,254; Chhattisgarh 85,263; West Bengal 34,386; Madhya Pradesh 33,564; Telangana 23,289; Maharashtra 13,587 (Mt) | H | S11 |
| Lignite | 47,371 Mt (1.4.2025) | Tamil Nadu 37,524; Rajasthan 6,661; Gujarat 2,722 (Mt) | H | S11 |
| Uranium | about 433,000 t in-situ oxide in 47 deposits (undated) | Jadugora, Narwapahar, Turamdih, Bagjata, Mohuldih (Jharkhand); Tummalapalle (Andhra Pradesh) | L | S12, S13 |
| Thorium | in monazite sand; 846,477 t recoverable (government figure, 2011) | same coastal states as monazite | L | S13 |
| Natural gas | 1,437 billion m3 (2010, old) | not checked | L | S13 |

### 1d. Rare earths, lithium and new finds
- Monazite: about 13.15 Mt, holding about 7.23 Mt rare earth oxide (REO). States: Odisha, Kerala, Andhra Pradesh, Tamil Nadu, West Bengal, Gujarat, Maharashtra, Jharkhand. H [S14]
- Hard-rock REO: about 1.29 Mt in Gujarat and Rajasthan [S14]; sites named elsewhere are Ambadungar and Balotra. H/M [S15]
- This is why the 459,727 t in table 1a looks small: it leaves out the beach monazite. Do not add the two numbers without saying so.
- Monazite is a controlled substance because it contains thorium. The simulation should require government permission. M [S15]
- Actual rare earth output is tiny: about 2,900 t REO equivalent in 2023. M [S16]
- Magnet scheme: Rs 7,280 crore for 6,000 t/year [S14]. Letters of intent for 5,400 t/year by 30 Dec 2026. M [S15]
- Lithium: the Salal-Haimna block at Reasi (J&K) had its auction **annulled**, reported 28 Dec 2026. The 5.9 Mt figure from 2023 is ore at an early, inferred stage, not lithium metal (GK). M [S17]
- No auctioned critical mineral block in India is reported to be in production yet: 64 auctioned out of 100 offered. M [S17]
- Geological Survey finds since 2015 (ore tonnage, not metal): gallium ore 74.0 Mt, tungsten ore 21.5 Mt, lithium 12.3 Mt, vanadium 71.0 Mt, niobium 282 Mt, rare earth 230 Mt (Aug 2024; 482.6 Mt in a Feb 2026 release). H [S18, S14]

## 2. What India actually produces

| Commodity | Latest output | Period | Src |
|---|---|---|---|
| Iron ore | 289.2 Mt | 2025-26 estimate | S19 |
| Limestone | 461.5 Mt | 2025-26 estimate | S19 |
| Bauxite | 25.8 Mt | 2025-26 estimate | S19 |
| Chromite | 3.05 Mt | 2025-26 estimate | S19 |
| Manganese ore | 3.58 Mt | 2025-26 estimate | S19 |
| Copper concentrate | 106,000 t | 2025-26 estimate | S19 |
| Zinc concentrate | 1.73 Mt | 2025-26 estimate | S19 |
| Lead concentrate | 337,000 t | 2025-26 estimate | S19 |
| Gold, primary | 1,302 kg | 2025-26 estimate | S19 |
| Silver | 746 t | 2023-24 | S6b |
| Graphite | 168,341 t | 2023-24 | S6b |
| Fluorite | 6,042 t | 2023-24 | S6b |
| Rock phosphate | 1.21 Mt | 2025-26 estimate | S19 |
| Primary aluminium | 3.59 Mt | 2023 | S16 |
| Refined copper | 509,000 t (mine output only 27,200 t Cu) | 2023 | S16 |
| Refined zinc | 836,000 t | 2023 | S16 |
| Ilmenite and leucoxene | 380,000 t | 2023 | S16 |
| Zircon | 16,000 t | 2023 | S16 |
| Tin concentrate | 32 t | 2023 | S16 |
| Coal | 968 Mt | 2023 | S16 |
| Silicon (metallurgical, not chip grade) | 59,000 t | 2022 | S20 |
| Gallium | **nil reported in the recent past** | Yearbook 2021 | S21 |
| Tungsten ore | **nil** (2020-21; Degana and Chendapathar closed as uneconomic) | 2020-21 | S9 |

All confidence M, because these tables were read as extracts. Value of mineral production 2023-24 by state: Odisha about 45%, Rajasthan 15%, Chhattisgarh 14%, Karnataka 11% [S6b].

## 3. Minerals that matter for a chip

"Used for" is GK (standard semiconductor engineering). "India today" is sourced.

| Element | Used for | India today | Verdict | Conf. |
|---|---|---|---|---|
| Silicon | wafer | Plenty of quartz; no commercial polysilicon [S22]; no announced maker of 300 mm prime wafers found [S23] | **Ore yes, chip grade no** | M |
| High-purity quartz | crucibles for crystal growing | No Indian capacity figure found. Spruce Pine (USA) made an estimated 80% of the world's high-purity quartz sand [S24] | **Unknown, likely blocked** | L |
| Copper | wiring | Mined and refined; ultra-pure sputter targets not checked | Metal yes, purity unknown | M |
| Aluminium | pads, older wiring | 3.59 Mt a year | Metal yes | H |
| Tungsten | contacts, vias | Resources, no mining; imports | **Blocked today** | H |
| Cobalt | liners, contacts | Ore resource, no reserve; 100% imported (2020) | **Blocked** | M |
| Tantalum | copper barrier | 100% imported (2020) [S20] | **Blocked** | M |
| Titanium | TiN barrier, targets | Large sands; KMML sponge plant at Chavara [S20] | Good base | M |
| Hafnium | high-k gate oxide | C-MET Hyderabad pilot plant, 320 kg/year sponge [S25] | Pilot scale | M |
| Germanium | SiGe strain | 100% imported (2020); C-MET recycles scrap to ultra-pure [S25] | Lab scale | M |
| Gallium | GaN, GaAs, not the main CPU/GPU logic | Bauxite host is there; Renukoot and Damanjodi recovered it in the past; NALCO planned 10 t/year [S21] | **Opportunity** | H |
| Indium | bumps, InP photonics | No resource stated, imported [S20] | **Blocked** | M |
| Fluorine (fluorspar) | HF cleaning, etch gases | 21 Mt resource, 6,042 t mined; electronic-grade HF being developed by Navin Fluorine and TANFAC [S26] | Early | M |
| Phosphorus | n-doping, H3PO4 | Large phosphate rock, not chip grade | Purity gap | M |
| Boron | p-doping | Only 74,204 t borax resource at Puga | Very small quantity needed | M |
| Arsenic, antimony | doping | Antimony resource small; arsenic not checked | Import | L |
| Rare earths (cerium, yttrium) | CMP slurry, chamber coatings | Monazite and IREL refining exist | Good base | M |
| Gold, silver, tin | bonding, solder | Gold and silver mined; tin only 32 t concentrate | Partly | M |
| Helium | cooling, leak testing | 100% imported [S26] | **Blocked** | M |
| Neon | DUV laser gas | Not checked | Unknown | - |

India's official list of 30 critical minerals: antimony, beryllium, bismuth, cobalt, copper, gallium, germanium, graphite, hafnium, indium, lithium, molybdenum, niobium, nickel, PGE, phosphorous, potash, REE, rhenium, silicon, strontium, tantalum, tellurium, tin, titanium, tungsten, vanadium, zirconium, selenium, cadmium. H [S20]

100% import dependent in 2020: lithium, cobalt, nickel, vanadium, niobium, germanium, rhenium, beryllium, tantalum, strontium. M [S20]

**First-principles point (JUDGEMENT, ~90%):** a chip weighs grams, so tonnage is almost never the limit. The limits are purity (chip silicon is 9N to 11N), machines, process know-how and yield.

## 4. Research labs: what is inside each

### 4.1 SCL Mohali (Semi-Conductor Laboratory), Punjab. Government fab
- 180 nm CMOS on 8-inch wafers; also a 6-inch line used for MEMS. M [S27, S28]
- Capacity about 600 wafer starts a month. M [S29]
- Offers design, fabrication, packaging and qualification. Products are for space, defence and similar strategic uses. M [S29, S27]
- Upgrade: Rs 4,500 crore announced by the minister on 28 Nov 2025, "100 times" more wafers, stays government-owned. H [S30]. An earlier tender asked for at least 1,500 wafers/month [S31]. The two targets conflict.
- Tender scope: 35 new, 22 upgraded machines, 25 old 6-inch tools removed. Later packages: RF-CMOS, high-voltage BCD, image sensors, factory software. M [S27, S31]
- Upgrade had not started as of Aug 2026: Cabinet budget clearance pending. M [S29]
- 56 student-designed chips made there under the Chips to Start-up programme. H [S30]
- **What it can make:** SHAKTI-class processors at 180 nm (MOUSHIK, about 100 MHz) [S32]. **Cannot make:** anything near an Nvidia GPU.

### 4.2 IISc Bengaluru, CeNSE / National Nano Fabrication Centre. Best-documented research cleanroom
14,000 sq ft, class 100 and class 1000. Mostly 2 to 6-inch wafers. H [S33, S34, S35, S36]
| Area | Tools |
|---|---|
| Lithography | Raith e-Line e-beam (sub-10 nm features, 30 kV); Raith Pioneer e-beam (sub-20 nm); Heidelberg DWL 66+ laser writer (600 nm); Heidelberg uMLA (1 um) and uPG501 (3 um); EVG620NT aligner (1 um) with nano-imprint; SUSS MJB4 aligner; Obducat Eitre 6 nano-imprint (70 nm pillars); EVG 501 wafer bonder |
| Etch | Oxford Estrelas and SPTS Pegasus deep silicon etch (20:1 to 25:1); Oxford ICP 380 chlorine and ICP 180 fluorine; Plasma-Therm ICP; Corial 210L; Oxford Plasma Pro 80; plasma asher |
| Deposition | Beneq TFS 200 ALD (up to 200 mm); Oxford PECVD and ICPCVD; LPCVD 4 tubes; epitaxial silicon CVD to 1200 C; AJA and Tecport sputter; Leybold and Tecport e-beam evaporators |
| Thermal | First Nano oxidation and diffusion furnaces (1150 C, 25 x 4-inch); drive-in and anneal; two rapid thermal annealers to 1100 C |
| Measurement | Zeiss Gemini 500 SEM; Phenom XL SEM; Woollam and IR ellipsometers; Dektak XT; four-point probe; carrier lifetime mapper; film stress; IV-CV probe |
| Packaging | wafer sawing, wire bonding, precision welding |
| Listed only in the brochure | GaN MOCVD, pulsed laser deposition |

**Key insight (JUDGEMENT, ~90%):** e-beam can draw 10 nm lines, but one line at a time. It can make a few test transistors, not 80 billion per chip on thousands of wafers. This is a good "false hope" moment for the simulation.

### 4.3 IIT and other academic cleanrooms
| Lab | What is known | Conf. | Src |
|---|---|---|---|
| IIT Bombay (IITBNF) | Over 15 labs: MBE clean room, Nano Litho Lab, Micro1 and Micro2, nanoelectronics processing, characterisation, spintronics. Tool list not readable | M | S37 |
| IIT Madras (CNNP) | 5,000 sq ft cleanroom; silicon photonics, MEMS, GaN HEMT. Tool list not readable | M | S38 |
| IIT Delhi (NRF) | Class 100 and 1000 cleanrooms; e-beam and maskless lithography, XRD, AFM, SEM, semiconductor characterisation | M | S39 |
| IIT Kanpur | Class 10000; KLOE Dilase 250 laser writer (1 um), UV-KUB 2 aligner, SF100 maskless (5 um), Planar Tech RIE (100 mm) | M | S40 |
| IIT Jodhpur (AIoT Fab) | OAI 806 aligner (to 6-inch), Durham MicroWriter ML3 Pro (0.6 um), e-beam and thermal evaporators, RF sputter, SVCS furnace (6-inch), Hybond 626 wire bonder, DISCO DAD 323 dicing saw | H | S41 |
| IIT Hyderabad | SUSS MA6/BA6 aligner, sputter, PECVD, e-beam evaporator, AML wafer bonder, XeF2 silicon etch, Keithley 4200 / Agilent B1500A; e-beam and ICP-RIE were at tender stage (page undated) | L | S42 |
| IIT Mandi (C4DFED) | E-beam lithography, maskless (5 um), mask aligner, FESEM, AFM, ellipsometer | M | S43 |
| IIT Kharagpur, IIT Guwahati | Centres in the national nanoelectronics users' programme; tool lists not readable | M | S44 |

### 4.4 Defence, CSIR and materials labs
| Lab | Place | Capability | Conf. | Src |
|---|---|---|---|---|
| SSPL (DRDO) | Delhi | 4-inch SiC wafers grown in-house (2024); GaN HEMTs to 150 W and MMICs to 40 W, up to X-band; 0.25 and 0.4 um gates; infrared detectors; laser diodes. Tools shown: ICP RIE, mask aligner, cryoprober, ellipsometer | H | S45, S46 |
| GAETEC | Hyderabad | GaAs foundry, 0.7 and 0.5 um MESFET, 0.13 um pHEMT; limited GaN-on-SiC MMIC production; chips used in Indian satellites | M | S45, S32, S47 |
| STARC / SITAR | Bengaluru | 150 mm wafers, 1 um CMOS, MEMS fab and packaging (2021 article) | L | S32 |
| CSIR-CEERI | Pilani | Over 30-year-old device facility: LEDs, laser diodes, MEMS, GaAs, GaN. New 6,000 sq ft MEMS lab (ISO 5/6/7): ground-breaking on 9 Dec 2026, so **not built yet** | H | S48, S49 |
| C-MET | Hyderabad | Ultra-pure gallium, germanium, zinc; 7N cadmium and tellurium scale-up; 320 kg/year hafnium sponge; SiC crystal growth | M | S25, S50 |
| RRCAT | Indore | Indus-2 synchrotron X-ray lithography beamline, 1 to 40 keV, pattern area about 100 x 100 mm. Research tool for micro-structures, not a chip production scanner | H | S51 |
| HCLTech Semiconductor Lab | Bengaluru | Prototyping, silicon characterisation, reliability tests; about Rs 185 crore; opened around Aug-Sep 2026 | L | S52 |

## 5. Commercial fabs and packaging plants

Definitions: **Fab** makes the transistors. **OSAT/ATMP** only cuts, packages and tests chips made elsewhere. Every live Indian OSAT packages imported dies [S26].

| Company | Place | Type | Capability and capacity | Investment | Status | Conf. | Src |
|---|---|---|---|---|---|---|---|
| Tata Electronics + PSMC (Taiwan) | Dholera, Gujarat | 300 mm fab | 28 to 110 nm licence; 50,000 wafers/month | Rs 91,000 cr | Over 50% built (Aug 2026); trials targeted Dec 2026; commercial mid-2028. Start node 90/55 nm, then 28 nm. No confirmation of a first wafer found | M | S53, S54, S26 |
| Micron (USA) | Sanand, Gujarat | ATMP | DRAM and NAND packaging | $2.75 bn | Commercial production | H | S26, S55 |
| CG Semi (CG Power, Renesas, Stars) | Sanand | OSAT | about 15 million/day when complete | Rs 7,600 cr | First phase commercial since Jul 2026 | M | S53, S26 |
| Kaynes Semicon | Sanand | OSAT | 6.3 million/day target; power modules, QFN, BGA | not confirmed | Production since 31 Mar 2026 | M | S56, S26 |
| Tata (TSAT) | Jagiroad, Assam | OSAT | Flip chip, system-in-package; 48 million/day | Rs 27,000 cr | Trials Sep 2026; commercial expected Dec 2026 or Jan 2027, not confirmed | M | S53, S26 |
| HCL-Foxconn | Jewar, Uttar Pradesh | OSAT | Display driver chips; 20,000 wafers/month | Rs 3,706 cr | Foundation Feb 2026; production 2027 to 2028 | M | S26, S57 |
| SiCSem + Clas-SiC (UK) | Bhubaneswar, Odisha | SiC fab + packaging | 60,000 wafers/year, 96 million units | part of Rs 4,600 cr for four units | Being built | H | S58 |
| 3D Glass Solutions | Bhubaneswar | Advanced packaging | 69,600 glass substrates, 13,200 3D modules a year | Rs 1,943.5 cr | Ground-breaking Apr 2026 | M | S58, S26 |
| CDIL | Mohali, Punjab | Discrete Si and SiC | +158 million units/year | part of Rs 4,600 cr | Operating, expanding | H | S58 |
| ASIP + APACT (Korea) | Andhra Pradesh | Packaging | 96 million units/year | part of Rs 4,600 cr | Approved Aug 2025 | H | S58 |
| Crystal Matrix | Dholera | GaN micro-LED fab | 6-inch wafers | shared Rs 3,936 cr with Suchi | Approved May 2026 | M | S26, S55 |
| Suchi Semicon | Surat | OSAT | Discrete packages, QFN | about Rs 850 cr | Plant inaugurated Sep 2026 per one source | L | S26, S52 |
| RIR Power | Odisha | SiC epitaxy | 4,000 wafers/month target; buys SiC substrates | about Rs 618 cr | Sources conflict: tools installed vs 2028 | L | S26, S57 |
| Sahasra | Bhiwadi, Rajasthan | Packaging | Memory, IC, eSIM | not found | Operating | M | S26, S57 |

12 projects are approved under the India Semiconductor Mission (Jul 2026) [S55]. A tracker with data to 21 Dec 2026 counts 5 operating commercial units and 3 research/strategic fabs [S59].

Not happening now: Adani-Tower, Vedanta-Foxconn, ISMC, IGSS, Zoho/Silectric. M [S26]

## 6. Materials, gases and machines gap

- About 90 to 95% of India's chip demand is met by imports. H [S60]
- Chip-making machines: about 100% imported. M [S26]
- Electronic chemicals and gases: 85 to 90% imported. M [S26]
- INOX Air Products makes about 12 semiconductor gases in India, 10 more planned; 20 to 25 will still be imported. M [S56]
- Polysilicon: about 30 GW (solar) announced, no production begun; support scheme not approved by Cabinet as of 28 Dec 2026. M [S61]
- Solar wafers cannot be reused as chip wafers: solar silicon is 6N to 9N, electronic 9N to 11N. M [S61, S23]
- Photoresist: one Indian company is described as the only fab-grade maker (Acutaas). L [S26]
- India's strong card is people: about 20% of the world's chip design workforce. H [S60]

## 7. Nvidia-class target vs India

| Need | Nvidia H100 class | India today | Gap |
|---|---|---|---|
| Process | TSMC 4N, 80 billion transistors [S62] | 180 nm running; 28 nm later | Huge |
| Die | about 814 mm2 (listing only, page not opened) | - | Yield problem on big dies |
| Lithography | EUV scanners, made only by ASML [S63] | none found | **Hard block** |
| Wafer | 300 mm, about 11N | none made | Import |
| Memory | HBM stacks (GK) | Micron Sanand packages memory; no HBM found there | Hard block |
| Packaging | CoWoS-type 2.5D (GK) | 3DGS and Kaynes heading there | 2 to 4 years, JUDGEMENT ~55% |
| Design | Nvidia engineers | Strong talent | **India's best chance** |

### Pipeline verdict for the simulation (all JUDGEMENT)
| Step | India only | With imports | Confidence |
|---|---|---|---|
| 1 Quartz mining | Pass | Pass | 95% |
| 2 Metallurgical silicon | Pass | Pass | 90% |
| 3 Polysilicon 11N | Fail today | Buy | 90% |
| 4 300 mm wafer | Fail today | Buy | 90% |
| 5 Chip design | Pass, but design software is foreign | Pass | 85% |
| 6 Lithography | 180 nm on existing imported tools | 28 nm at Dholera; EUV depends on ASML and export permission | 85% |
| 7 Etch, doping, films | Lab scale | Pass at mature nodes | 80% |
| 8 Metal layers | Mature nodes only | Pass at mature nodes | 80% |
| 9 Test | Partial | Pass | 75% |
| 10 Packaging | Standard yes, 2.5D not yet | Pass in time | 70% |

Honest ceiling: India only gives about 180 nm at SCL, and even that line runs on imported tools and inputs. India plus imports gives 28 nm around 2028 or later. Nvidia-class 4 nm is not possible in India this decade (~90%).

## 8. Map data (JSON; coordinates approximate)

```json
{
  "coordinate_note": "Hand-set, approximate. Not from a source. Order is lat, lon.",
  "minerals": [
    {"name":"Khetri","state":"Rajasthan","lat":28.00,"lon":75.79,"minerals":["copper"],"status":"mine"},
    {"name":"Malanjkhand","state":"Madhya Pradesh","lat":22.02,"lon":80.71,"minerals":["copper","molybdenum"],"status":"mine"},
    {"name":"Ghatsila","state":"Jharkhand","lat":22.59,"lon":86.47,"minerals":["copper"],"status":"mine_and_smelter"},
    {"name":"Degana","state":"Rajasthan","lat":26.90,"lon":74.32,"minerals":["tungsten"],"status":"closed"},
    {"name":"Damanjodi / Panchpatmali","state":"Odisha","lat":18.77,"lon":82.90,"minerals":["bauxite","gallium_potential"],"status":"mine_and_refinery"},
    {"name":"Renukoot","state":"Uttar Pradesh","lat":24.20,"lon":83.03,"minerals":["alumina","gallium_past"],"status":"refinery"},
    {"name":"Jajpur (Sukinda)","state":"Odisha","lat":21.03,"lon":85.80,"minerals":["chromite","nickel_resource"],"status":"mine"},
    {"name":"Chavara","state":"Kerala","lat":8.97,"lon":76.53,"minerals":["titanium","zircon","monazite"],"status":"mine_and_plant"},
    {"name":"Manavalakurichi","state":"Tamil Nadu","lat":8.15,"lon":77.30,"minerals":["titanium","zircon","monazite"],"status":"mine_and_plant"},
    {"name":"Chhatrapur (IREL OSCOM)","state":"Odisha","lat":19.35,"lon":84.98,"minerals":["titanium","rare_earths"],"status":"mine_and_plant"},
    {"name":"Aluva (IREL refining)","state":"Kerala","lat":10.09,"lon":76.33,"minerals":["rare_earths"],"status":"refinery"},
    {"name":"Visakhapatnam (IREL magnets)","state":"Andhra Pradesh","lat":17.69,"lon":83.22,"minerals":["SmCo_magnets"],"status":"plant"},
    {"name":"Ambadungar","state":"Gujarat","lat":22.00,"lon":74.06,"minerals":["rare_earths","fluorite"],"status":"undeveloped"},
    {"name":"Balotra","state":"Rajasthan","lat":25.83,"lon":72.24,"minerals":["rare_earths"],"status":"undeveloped"},
    {"name":"Reasi (Salal-Haimna)","state":"Jammu and Kashmir","lat":33.14,"lon":74.80,"minerals":["lithium"],"status":"auction_annulled"},
    {"name":"Puga valley","state":"Ladakh","lat":33.22,"lon":78.32,"minerals":["borax","sulphur"],"status":"undeveloped"},
    {"name":"Naini / Shankargarh","state":"Uttar Pradesh","lat":25.20,"lon":81.65,"minerals":["silica_sand"],"status":"mine"},
    {"name":"Harur","state":"Tamil Nadu","lat":12.05,"lon":78.48,"minerals":["molybdenum"],"status":"undeveloped"},
    {"name":"Hutti","state":"Karnataka","lat":16.20,"lon":76.65,"minerals":["gold"],"status":"mine"},
    {"name":"Panna (Majhgawan)","state":"Madhya Pradesh","lat":24.64,"lon":80.03,"minerals":["diamond"],"status":"mine"},
    {"name":"Jadugora","state":"Jharkhand","lat":22.65,"lon":86.35,"minerals":["uranium"],"status":"mine_and_plant"},
    {"name":"Tummalapalle","state":"Andhra Pradesh","lat":14.33,"lon":78.27,"minerals":["uranium"],"status":"mine"}
  ],
  "labs": [
    {"name":"SCL Mohali","lat":30.70,"lon":76.70,"kind":"government_fab","wafer_mm":200,"node_nm":180,"wafers_per_month":600},
    {"name":"IISc CeNSE","lat":13.02,"lon":77.57,"kind":"research","wafer_mm":150,"ebeam_feature_nm":10,"cleanroom_sqft":14000},
    {"name":"IIT Bombay","lat":19.13,"lon":72.91,"kind":"research"},
    {"name":"IIT Madras","lat":12.99,"lon":80.23,"kind":"research","cleanroom_sqft":5000},
    {"name":"IIT Delhi","lat":28.54,"lon":77.19,"kind":"research"},
    {"name":"IIT Kanpur","lat":26.51,"lon":80.23,"kind":"research","min_feature_nm":1000},
    {"name":"IIT Jodhpur","lat":26.47,"lon":73.11,"kind":"research","wafer_mm":150,"min_feature_nm":600},
    {"name":"IIT Hyderabad","lat":17.59,"lon":78.12,"kind":"research"},
    {"name":"IIT Mandi","lat":31.78,"lon":76.99,"kind":"research"},
    {"name":"IIT Kharagpur","lat":22.32,"lon":87.31,"kind":"research"},
    {"name":"IIT Guwahati","lat":26.19,"lon":91.69,"kind":"research"},
    {"name":"SSPL Delhi","lat":28.70,"lon":77.22,"kind":"defence","materials":["GaN","SiC","GaAs"],"wafer_mm":100},
    {"name":"GAETEC Hyderabad","lat":17.33,"lon":78.50,"kind":"defence_foundry","materials":["GaAs","GaN"]},
    {"name":"STARC Bengaluru","lat":12.98,"lon":77.66,"kind":"defence_foundry","wafer_mm":150,"node_nm":1000},
    {"name":"CEERI Pilani","lat":28.37,"lon":75.59,"kind":"csir"},
    {"name":"C-MET Hyderabad","lat":17.47,"lon":78.60,"kind":"materials","materials":["Ga","Ge","Hf","Cd","Te","SiC"]},
    {"name":"RRCAT Indore","lat":22.63,"lon":75.80,"kind":"synchrotron"}
  ],
  "plants": [
    {"name":"Tata-PSMC Dholera","lat":22.25,"lon":72.20,"type":"fab","wafer_mm":300,"nodes_nm":[110,90,55,28],"wafers_per_month":50000,"status":"under_construction","commercial_target":"mid-2028"},
    {"name":"Crystal Matrix Dholera","lat":22.24,"lon":72.21,"type":"compound_fab","status":"approved"},
    {"name":"Micron Sanand","lat":22.99,"lon":72.38,"type":"packaging","status":"operating"},
    {"name":"CG Semi Sanand","lat":22.98,"lon":72.39,"type":"packaging","status":"operating"},
    {"name":"Kaynes Sanand","lat":23.00,"lon":72.37,"type":"packaging","status":"operating"},
    {"name":"Suchi Surat","lat":21.17,"lon":72.83,"type":"packaging","status":"inaugurated_single_source"},
    {"name":"Tata Jagiroad","lat":26.12,"lon":92.20,"type":"packaging","status":"trials"},
    {"name":"HCL-Foxconn Jewar","lat":28.17,"lon":77.60,"type":"packaging","status":"under_construction"},
    {"name":"SiCSem Bhubaneswar","lat":20.17,"lon":85.71,"type":"SiC_fab","status":"under_construction"},
    {"name":"3D Glass Bhubaneswar","lat":20.18,"lon":85.72,"type":"advanced_packaging","status":"under_construction"},
    {"name":"CDIL Mohali","lat":30.72,"lon":76.71,"type":"discrete","status":"operating"},
    {"name":"Sahasra Bhiwadi","lat":28.21,"lon":76.86,"type":"packaging","status":"operating"}
  ]
}
```
ASIP (Andhra Pradesh) and RIR Power (Odisha) are left out of the JSON because no reliable site was found.

## 9. Startup opportunities that follow from the gaps (JUDGEMENT)

| # | Problem | Business | Why India | Confidence it is a real gap |
|---|---|---|---|---|
| 1 | Bauxite is refined but no gallium is recovered | Gallium recovery at alumina refineries, then 6N to 7N purification | Refineries already exist; C-MET has the purification research | 80% |
| 2 | 85 to 90% of chip chemicals imported | Ultra-pure HF, H2O2, solvents near Dholera and Sanand | Gujarat's chemical industry | 80% |
| 3 | No maker found for leadframes, moulding compound, bonding wire | Packaging materials for the Sanand plants | Buyers are already running | 80% |
| 4 | About 20% of world design talent, few Indian chip brands | Fabless design for power, sensor and edge AI chips at 28 nm and above | Least capital needed | 75% |
| 5 | Chip makers need parts and service | Refurbishing, cleaning and spares for fab tools | Starts small, no fab needed | 65% |

Qualifying a new material supplier can take 9 to 18 months [S56], so cash runway matters more than the first sale.

## 10. Known gaps and conflicts

- Tool lists of IIT Bombay, Madras, Guwahati and Kharagpur were not readable (sites blocked or down).
- Dholera: whether trial wafers started in Dec 2026 is unconfirmed.
- Dholera start node: 28 nm in official and early statements, 90/55 nm per Tata's spokesperson in Jul 2026.
- SCL target: 1,500 wafers/month (Feb 2025 tender) vs 100 times current (Nov 2025).
- India's high-purity quartz capacity: no figure found either way.
- Quartz and barytes data are from 2015; import dependence percentages from 2020; some defence lab facts from 2021.
- Not researched: neon, arsenic, water and power supply at each site.

## 11. Sources

- S1 https://ibm.gov.in/writereaddata/files/1696338854651c13a6a0f16Chapter2.pdf
- S2 https://ibm.gov.in/writereaddata/files/1696338881651c13c1a143aChapter3.pdf
- S3 https://ibm.gov.in/writereaddata/files/1696338906651c13da2cbe0Chapter4.pdf
- S4 https://ibm.gov.in/writereaddata/files/1696338988651c142cb24b7Chapter5.pdf
- S5 https://ibm.gov.in/writereaddata/files/1696339007651c143fbc967Chapter6.pdf
- S6 https://ibm.gov.in/writereaddata/files/1696339081651c14891a043Chapter9.pdf and national totals https://ibm.gov.in/writereaddata/files/1696418590651d4b1edb5c2Chapter10.pdf
- S6b https://www.ibm.gov.in/writereaddata/files/177461330569c67339c7968IMIG_202324_Annxure_1_IMYB_Report.pdf
- S7 https://ibm.gov.in/writereaddata/files/1696339027651c14538e19eChapter7.pdf
- S8 https://ibm.gov.in/writereaddata/files/17127561246616959ca1068Quartz.pdf
- S9 https://ibm.gov.in/writereaddata/files/170989619465eaf20275d31Tungsten_2022.pdf
- S10 https://ibm.gov.in/writereaddata/files/02142018123102chapter%209%20BARYTE.pdf
- S11 https://www.cmpdi.co.in/sites/default/files/2025-10/National%20Inventory%20for%20Coal%20and%20lignite_2025.pdf
- S12 https://en.wikipedia.org/wiki/Uranium_Corporation_of_India
- S13 https://en.wikipedia.org/wiki/Natural_resources_of_India
- S14 https://www.pib.gov.in/PressReleasePage.aspx?PRID=2222413&reg=48&lang=2
- S15 https://www.legacyias.com/pib-summaries-30-december-2026/ (coaching-site summary of PIB)
- S16 https://pubs.usgs.gov/myb/vol3/2023/myb3-2023-india.pdf
- S17 https://kashmirlife.net/centre-annuls-auction-of-jammu-kashmir-lithium-block-no-production-from-auctioned-mineral-blocks-467519/
- S18 https://pib.gov.in/PressReleasePage.aspx?PRID=2041804
- S19 https://mines.gov.in/admin/download/69945dabea1821771330987.pdf (Ministry of Mines Annual Report 2025-26)
- S20 https://mines.gov.in/admin/download/649d4212cceb01688027666.pdf (critical minerals committee, June 2023)
- S21 https://ibm.gov.in/writereaddata/files/01112023125932gallium_2021.pdf
- S22 https://www.businesstoday.in/technology/news/story/us-polysilicon-tariffs-could-test-indias-wafer-ambitions-551121-2026-08-25
- S23 https://www.jrsttechnology.com/knowledge/semiconductor-wafer-supply-india-fabs (vendor site)
- S24 https://en.wikipedia.org/wiki/High-purity_quartz
- S25 https://www.cmet.gov.in/ongoing-projects
- S26 https://cofacto.ai/blogs/the-full-map-of-indias-semiconductor-value-chain-made-assemb-d0845c19 (Sep 2026)
- S27 https://www.outlookbusiness.com/corporate/tata-semicon-israels-tower-in-race-for-4000-crore-revamp-bid-of-mohali-chip-lab
- S28 https://aitecharchive.com/articles/semiconductor-laboratory-india-scl-mohali-4500-crore-180nm-upgrade
- S29 https://www.communicationstoday.co.in/scl-eyes-strategic-role-in-defence-space-chip-self-reliance/
- S30 https://pib.gov.in/PressReleasePage.aspx?PRID=2196011
- S31 https://apacnewsnetwork.com/2025/02/semiconductor-laboratory-mohali-to-upgrade-8-inch-fab-govt-issues-rfp/
- S32 https://www.strategicfront.org/indias-research-efforts-in-the-micro-controller-and-micro-processor-space-the-story-so-far/ (2021-22)
- S33 https://nnfc.cense.iisc.ac.in/facilities-all/lithography/
- S34 https://nnfc.cense.iisc.ac.in/facilities-all/dry-etch/
- S35 https://nnfc.cense.iisc.ac.in/facilities-all/deposition/ and https://nnfc.cense.iisc.ac.in/facilities-all/inline-characterization/
- S36 https://www.cense.iisc.ac.in/?p=208 and https://www.inup.cense.iisc.ac.in/static/downloads/NNFC-Brochure.pdf
- S37 https://www.iitg.ac.in/proj/inup-i2i/iit-bombay.html
- S38 https://www.iitg.ac.in/proj/inup-i2i/iit-madras.html
- S39 https://nano.iitd.ac.in/
- S40 https://www.iitk.ac.in/nanoscience/fabri.html
- S41 https://iitj.ac.in/aiot-fab-facility/en/lithography-tools , https://iitj.ac.in/aiot-fab-facility/en/deposition-tools , https://iitj.ac.in/aiot-fab-facility/en/packaging-tools
- S42 https://ee.iith.ac.in/nanofab.html
- S43 https://c4dfed.iitmandi.ac.in/equipment-s-list?page=1
- S44 https://www.iitg.ac.in/nano/cfn/events/inup-i2i.html
- S45 https://www.semiconductor-today.com/news_items/2024/nov/sspl-131124.shtml
- S46 https://www.drdo.gov.in/sites/default/files/technology-focus-documrnt/TF_June2023.pdf
- S47 https://cenjows.in/wp-content/uploads/2026/04/SC-Seminar-Report-Detailed_pdf.pdf
- S48 https://www.ceeri.res.in/semiconductor-device-fabrication-group/
- S49 https://www.ceeri.res.in/general-news/bhoomi-pujan-ceremony-for-the-establishment-of-a-new-mems-sensor-laboratory-at-csir-ceeri-pilani/
- S50 https://cmet.gov.in/completed-projects
- S51 https://www.osti.gov/biblio/22271033
- S52 https://ovfile.com/india-marks-milestone-at-semicon-india-2026-with-active-chip-production-and-13-5-billion-ism-2-0-roadmap/ (aggregator)
- S53 https://www.narendramodi.in/giant-leap-for-india-semiconductor-mission-cabinet-approves-three-more-semiconductor-units
- S54 https://www.techtimes.com/articles/320824/20260717/indias-first-chip-fab-opens-90nm-two-process-nodes-below-what-tata-promised.htm
- S55 https://tensor-advisory.com/intelligence/india-semiconductor-manufacturing
- S56 https://yourstory.com/2026/09/semicon-2026-indias-semiconductor-push-turns-to-localising-materials-gases
- S57 https://www.barristery.in/2026/08/semiconductor-plants-in-india-2026.html
- S58 https://pib.gov.in/PressReleasePage.aspx?PRID=2155456
- S59 https://fabs.pranaykotas.com/
- S60 https://niti.gov.in/sites/default/files/2026-05/Future-of-India-Semiconductor-Industry.pdf
- S61 https://www.jrsttechnology.com/knowledge/india-polysilicon-scheme-2026-ingot-wafer-impact (vendor site)
- S62 https://www.tomshardware.com/uk/news/nvidia-hopper-h100-gpu-revealed-gtc-2022
- S63 https://epoch.ai/data-insights/nvidia-euv-capacity-share
