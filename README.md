# AI Calling Agent (Phase 2: Dashboard aur live listening)

Aap browser ke mic se bolte ho, aur ek Hinglish bolne wali female AI agent jawab deti hai. Abhi phone, KYC ya real call kuch nahi hai.

- **AI mujhe beche:** aap client bano aur agent ko test karo.
- **Main AI ko bechu:** AI client banta hai (busy, paise ko lekar sakht, interested, chidchida). Baad mein aapki pitch ko 10 mein se score aur 3 sudhaar milte hain.

Har call ke baad transcript, summary aur recording save hoti hai.

| Page | Kya hota hai |
|---|---|
| Practice | Mic se call karo, ya kisi lead ke naam se practice karo |
| Live call | Chal rahi call mein dono taraf ki awaaz suno, transcript padho, call kaato |
| Leads | Lead jodo, uski sehmati dekho, aur call kyun nahi ho sakti yeh dekho |
| History | Purani calls, recording, report aur kul numbers |
| Settings | Agency ka naam, prices, meeting ka time, call ke niyam |

**Live sunne ke liye:** ek tab mein practice call shuru karo, doosre tab mein **Live call** kholo aur **Awaaz suno** dabao. Dono tab ek hi computer par hain to agent ki awaaz do baar aayegi, isliye headphone lagao aur Live call mein "Agent ki awaaz" ka slider 0 kar do.

## Setup (pehli baar, kareeb 15 minute)

**Kaunsa computer chalega:** Windows 10/11 (64-bit), ya M1/M2/M3 jaisa chip wala Mac jisme macOS 14 ya naya ho. Purane Intel Mac par ek zaroori package (onnxruntime) nahi milta, isliye wahan yeh install nahi hoga.

**1. Code download karo.** GitHub par is branch ko kholo, phir **Code → Download ZIP**. ZIP ko extract karo.

**2. Us folder mein terminal kholo.**
- Windows: folder kholo, upar address bar mein `powershell` likho, Enter dabao.
- Mac: folder par right click, phir **New Terminal at Folder**.

**3. `uv` install karo.** Yeh Python aur baaki sab khud laata hai.

Windows:
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```
Mac ya Linux:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```
Phir terminal band karke usi folder mein dobara kholo.

**4. Sarvam ki API key banao.** https://indus.sarvam.ai par account banao, **API Keys** mein nayi key banao aur copy karo.

**5. `.env` file banao aur kholo.**

Windows:
```powershell
copy .env.example .env
notepad .env
```
Mac:
```bash
cp .env.example .env
open -e .env
```
Do lines bharo, phir save karo:
```
DASHBOARD_PASSWORD=apna-koi-password
SARVAM_API_KEY=yahan-key-paste-karo
```
Key sirf isi file mein daalo. Chat, WhatsApp ya GitHub par kabhi nahi.

**6. App chalao.**
```
uv run python -m app
```
Pehli baar download mein kuch minute lagte hain. Phir Chrome mein http://localhost:7860 kholo. Band karne ke liye terminal mein `Ctrl+C`.

## Naya version lagana

Naya ZIP extract karo. Phir purane folder se `.env`, `data` folder aur `config/agency.yaml` naye folder mein copy kar do. Isse key, purani calls aur aapki details bani rahengi.

## Apni details bharo

Dashboard ke **Settings** page par agency ka naam, prices aur meeting ke time likho (yeh `config/agency.yaml` mein save hota hai). Jo khaali hai, uske liye agent "main confirm karke bataungi" bolegi. Agli call mein nayi details lag jaati hain, restart nahi chahiye.

| Kya badalna hai | Kahan |
|---|---|
| Agent kaise baat kare | `prompts/sales_agent.md` |
| Opening aur fixed lines | `prompts/spoken_lines.yaml` |
| AI client ka mood | `prompts/moods.yaml` |
| Score kaise mile | `prompts/pitch_score.md` |

## Dikkat aaye to

| Kya dikha | Kya karna hai |
|---|---|
| `uv` not recognized | Terminal band karke dobara kholo |
| API key accept nahi hui | `.env` mein key check karo (aage peeche space na ho), app restart karo |
| Mic ki permission nahi mili | Address bar ke lock icon se Mic allow karo |
| Agent khud ko hi rok deti hai | Headphone lagao |
| Address already in use | Purana terminal band karo |

## Leads par "Call nahi ho sakti" kyun likha hai?

App har lead ko niyamon par parakhti hai: sehmati ka record, DND check, do-not-call list, call ka samay, 7 din mein zyada se zyada 2 call, aur 140-series number. Asli leads ke liye calling abhi band hai, aur is version mein phone lagane ka code hai hi nahi. Yeh niyam kanooni salah nahi hain. Asli call se pehle apne operator se aaj ke niyam pakke karo.

## Data aur privacy

- Recording, transcript aur database `data/` folder mein, sirf aapke computer par rehte hain. `.env` aur `data/` GitHub par nahi jaate.
- Awaaz aur text Sarvam ko process karne ke liye bheje jaate hain. `LLM_PROVIDER=anthropic` karoge to text Anthropic ko bhi jaayega.
- Recording 30 din baad apne aap delete hoti hai (`recording_days`). Yeh tab hota hai jab app chal rahi ho.
- Yeh GitHub repo public hai. Apna bhara hua `config/agency.yaml` ya koi key yahan upload mat karna.
- App sirf isi computer se khulti hai, internet se nahi.

## Developers

```
uv run pytest -n auto
```
Tests ek nakli Sarvam server (`tests/fake_sarvam.py`) use karte hain, isliye key ya paisa nahi lagta. Isi wajah se tests asli awaaz ki quality, Hinglish ki samajh ya asli speed ke baare mein kuch saabit nahi karte.
