# Sistem expert pentru pătrunderea în sensul giratoriu

Proiect Sisteme Expert - Pal Roland și Breban Vasile Sergiu, grupa 4.

Aplicația validează o singură manevră: intrarea într-un sens giratoriu semnalizat,
nesemaforizat și nedirijat de polițist. Folosește CLIPS 6.4 prin clipspy 1.0.6,
pe structura Tictac 6.12. Regulile sunt în `DRIVER-AGENT.clp`; Python lansează
motorul, verifică rezultatele și măsoară timpul, fără să ia decizii rutiere.

Sunt **10 reguli de verificare**, plus inițializarea și validarea finală (12 reguli
CLIPS în total), și **6 scenarii × 30 de cadre = 180 de cadre**.
Pal Roland: s1-s3; Breban Vasile Sergiu: s4-s6. Percepțiile sunt simulate în fișiere.

## Rulare exactă pe Windows

1. Descarcă repository-ul ca ZIP și extrage-l sau clonează-l:

   ```powershell
   git clone https://github.com/vasibreban27/SE-Rundabout-ExpertSystem.git
   cd SE-Rundabout-ExpertSystem
   ```

2. Deschide PowerShell în folderul care conține `ruleaza.py`, `RULARE.cmd` și `runtime`.
   Este necesar Windows x64. Python și bibliotecile aplicației sunt incluse în
   `runtime/`; nu trebuie instalate separat și nu este necesar internet la rulare.

3. Execută:

   ```powershell
   .\RULARE.cmd --scenariu s4
   ```

Poți face și dublu clic pe `RULARE.cmd`, care rulează toate cele șase scenarii.
Aplicația este de consolă: afișează decizia și motivele, câte o linie pentru fiecare
cadru. Scripturile `.cmd` așteaptă o tastă la final și păstrează codul de ieșire.

| Comandă | Ce face |
|---|---|
| `.\RULARE.cmd` | Rulează și verifică toate cele 180 de cadre |
| `.\RULARE.cmd --scenariu s4` | Rulează cele 30 de cadre din s4; acceptă s1-s6 |
| `.\VERIFICARE.cmd` | Compară deciziile și motivele celor 180 de cadre cu oracolul |
| `.\TESTE.cmd` | Rulează suita completă de regresie |
| `.\MASURATORI.cmd` | O încălzire + 30 de repetări măsurate pentru fiecare scenariu |

Pentru terminal sau automatizare, fără pauza de la final:

```powershell
.\runtime\python.exe -B ruleaza.py --scenariu s4
.\runtime\python.exe -B ruleaza.py --verifica
.\runtime\python.exe -B teste.py
.\runtime\python.exe -B ruleaza.py --masuratori --k 30 --incalzire 1
```

Ordinea pentru refacerea setului complet de rezultate este: verificare,
măsurători, apoi teste. La succes codul de ieșire este 0; la eroare este nenul.
Testele nu necesită pytest. Înainte de testarea statisticilor trebuie să existe
raportul complet de măsurători (inclus deja în repository).

Rularea obișnuită și verificarea actualizează `log_sN.txt`, `decizii_sN.csv` și
`raport_verificare.json`. Măsurătorile actualizează și `timpi_brut_sN.csv`,
`timpi_sN.csv`, `raport_masuratori.json`. Testele actualizează `raport_regresie.json`.
Datele de intrare și regulile nu sunt modificate de aceste comenzi.

## Demonstrație pentru prezentare

Rulează `.\RULARE.cmd --scenariu s4` și explică tranzițiile:

```text
Cadrul 20: INTERZIS - asteapta, nu patrunde: pieton pe trecere.
Cadrul 21: PERMIS - poate patrunde in sensul giratoriu.
Cadrul 22: INTERZIS - asteapta, nu patrunde: vehicul cu prioritate in sens.
...
Cadrul 25: PERMIS - poate patrunde in sensul giratoriu.
Cadrul 30: INTERZIS - automobilul este deja in sens; intrarea nu se mai aplica.
```

Arată apoi `DRIVER-AGENT.clp`, un cadru din `percepts/scene4/`, verificarea
completă și statisticile din `rezultate/timpi_s4.csv`.
`INTERZIS` poate însemna o restricție, informații insuficiente sau o întrebare
inaplicabilă (automobilul se apropie ori este deja în sens).

## Rezultatele obținute

Set măsurat: **02.12.2026, 21:02 +0200**; **30 repetări/cadru**, după o rulare de încălzire.

| Scenariu | Situație | PERMIS | INTERZIS | Medie (ms) | Dev. std. (ms) | P95 (ms) | Maxim (ms) |
|---|---|---:|---:|---:|---:|---:|---:|
| s1 | Sens liber și apropiere controlată | 22 | 8 | 0.10546 | 0.04380 | 0.17760 | 0.79450 |
| s2 | Vehicul deja în sens | 11 | 19 | 0.13250 | 0.04546 | 0.22340 | 0.41430 |
| s3 | Două vehicule și intervalul de siguranță | 5 | 25 | 0.11542 | 0.02748 | 0.15980 | 0.43360 |
| s4 | Pieton, apoi vehicul prioritar | 6 | 24 | 0.10960 | 0.02187 | 0.14920 | 0.26760 |
| s5 | Coloană și obstacol temporar | 3 | 27 | 0.10712 | 0.01996 | 0.14370 | 0.20990 |
| s6 | Vizibilitate și date insuficiente | 5 | 25 | 0.10821 | 0.03007 | 0.16090 | 0.49780 |

- **180/180 decizii și motive corecte** față de `scenes/asteptat.csv`.
- **58/58 teste trecute**: 41 de cazuri suplimentare, șapte teste de strategii,
  șase teste batch CLIPS și patru verificări pentru structură, ceas, argumente și statistici.
- **1.260 de decizii** verificate cu depth, breadth, lex, mea, complexity, simplicity și random.
- **180 de decizii** verificate suplimentar prin batch-ul CLIPS autonom.
- Exact o linie de afișare pe cadru, inclusiv cu strategii alternative.
- **5400 măsurători**, **0 valori zero**.

Configurație: Windows-11-10.0.26300-SP0; Python 3.12.8; Intel64 Family 6 Model 142 Stepping 12, GenuineIntel;
8 procesoare logice. Rezoluția declarată a ceasului: **100 ns**.
Media, deviația, P95 și maximul din tabel sunt calculate din toate cele 900 de
observații ale fiecărui scenariu; P95 folosește rangul `ceil(0.95 * n)`.

### Ce se cronometrează

Se folosește `time.perf_counter_ns`, un ceas monoton. CLIPS apelează ceasul prin
clipspy, iar diferența dintre nanosecundele întregi este calculată înainte de
conversia în secunde. Sunt incluse copierea percepțiilor, inferența, mesajele
capturate și curățarea credințelor/restricțiilor, inclusiv costul callback-urilor.
Sunt excluse citirea cadrului, încărcarea regulilor, pornirea Python, tipărirea în
consolă și achiziția de la senzori. Nu se scade artificial costul instrumentării.

Pentru fiecare cadru, CSV-urile conțin media, dispersia de eșantion (`k - 1`),
deviația standard, minimul și maximul. Timpii depind de calculator și de încărcare;
aceste rezultate nu măsoară precizia detecției și nu sunt garanții de timp real.

## Documentație PDF

[Deschide documentația pentru prezentare](output/pdf/Documentatie_Sens_Giratoriu.pdf).

Documentul urmează stilul concis al PDF-ului de referință: introducere, scenarii,
reguli, senzori propuși, sintaxa percepțiilor, măsurători, contribuții și bibliografie.
Include media timpului pentru fiecare dintre cele 180 de cadre.

PDF-ul, sursa LaTeX actualizată și acest README se generează din aceleași rapoarte.
După refacerea tuturor măsurătorilor și testelor, folosește un Python obișnuit
(nu runtime-ul minimal inclus) pentru regenerarea documentelor:

```powershell
python -m pip install -r documentatie/requirements.txt
python documentatie/genereaza.py
```

Generarea PDF-ului folosește ReportLab și nu necesită LaTeX. Sursa `.tex` poate
fi compilată separat cu XeLaTeX. Dependențele pentru documente nu sunt necesare
pentru rularea aplicației sau a testelor.

## Structura proiectului

| Fișier / director | Rol |
|---|---|
| `DRIVER-AGENT.clp` | Cele 10 verificări, inițializarea și validarea |
| `headers.clp`, `initials.clp` | Module, șabloane, praguri și fapte inițiale |
| `MAIN-rules.clp`, `PERCEPT-MANAGER.clp` | Succesiunea modulelor, citirea și oprirea la cadrul 30 |
| `AddMomentBelifsGetStartTime.clp` | Pornirea ceasului și copierea percepțiilor |
| `TellDeleteMomentBelifsGetEndTime.clp` | Explicații, afișare, curățare și oprirea ceasului |
| `percepts/scene1` ... `scene6` | Exact t1.clp-t30.clp pentru fiecare scenariu |
| `scenes/scenariul N` | Descriere și rezultat pentru fiecare cadru |
| `scenes/asteptat.csv` | Deciziile și motivele așteptate pentru cele 180 de cadre |
| `ruleaza.py`, `teste.py` | Lansator/măsurători și teste reproductibile |
| `rezultate/` | Decizii, loguri, timpi individuali, statistici și rapoarte JSON |
| `output/pdf/` | Documentația PDF finală |
| `documentatie/` | Generatorul și sursa LaTeX actualizată |
| `runtime/` | Python 3.12.8 x64, clipspy și licențele componentelor |

CSV-urile folosesc delimitatorul `;` și punctul ca separator zecimal.
`MANIFEST.sha256` inventariază fișierele livrate; după modificarea rezultatelor
sau regenerarea documentelor, poate fi actualizat astfel:

```powershell
.\runtime\python.exe -B manifest.py --actualizeaza
.\runtime\python.exe -B manifest.py
```

## Rulare directă în CLIPS

Deschide consola CLIPS cu directorul curent în rădăcina proiectului și execută:

```clips
(batch* "go")
```

Implicit este ales `scene1`. Pentru alt scenariu, modifică `?*perceptsDir*` în
`headers.clp` la `./percepts/sceneN/`. Batch-ul se oprește după cadrul 30 și nu
încearcă t31.clp. Această cale folosește ceasul nativ CLIPS `time`; pentru
măsurători de înaltă rezoluție folosește comanda Python sau `MASURATORI.cmd`.

Alternativ, cu un Python propriu: creează un mediu virtual, instalează
`python -m pip install -r requirements.txt` și rulează `python ruleaza.py`.
Runtime-ul inclus este numai pentru Windows x64.

## Ipoteze și proveniență

Pragurile de **15 km/h**, **40 m** și **5 s** sunt alegeri de modelare.
Nu reprezintă limite legale universale. Aplicația nu controlează un automobil real
și nu implementează senzori, semafoare, polițist, vehicule în regim prioritar,
schimbarea benzii ori ieșirea din sens. O valoare PERMIS confirmă condițiile modelate.

Structura provine din materialul Tictac 6.12 și din
[exemplul Bianca Mitroi / Vlad Ursache](https://github.com/BiancaMitroi/SE-OvertakingExpertSystem/tree/main/Overtaking-Expert-System).
Regulile și scenariile sunt adaptate pentru sensul giratoriu. Bibliografia rutieră,
sursele tehnice și explicația senzorilor propuși sunt în PDF. Licențele runtime-ului
se găsesc în `runtime/` și directoarele `dist-info`.
