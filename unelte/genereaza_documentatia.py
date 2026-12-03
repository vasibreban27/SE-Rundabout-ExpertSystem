"""Genereaza PDF-ul, sursa LaTeX si README-ul din aceleasi rezultate masurate.

Necesita Python obisnuit si dependentele din unelte/requirements-documentatie.txt.
Motorul aplicatiei si testele nu depind de ReportLab.
"""
from __future__ import annotations

import csv
from datetime import datetime
from html import escape
import json
from pathlib import Path
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Preformatted

ROOT = Path(__file__).resolve().parents[1]
REPORT = json.loads((ROOT/'rezultate/raport_masuratori.json').read_text())
TESTS = json.loads((ROOT/'rezultate/raport_regresie.json').read_text())
ITEMS = REPORT['scenarii']
K = REPORT['k']
DATE = datetime.fromisoformat(REPORT['data_executiei_iso']).strftime('%d.%m.%Y, %H:%M %z')
SCENARIOS = [
    ('s1', 'Sens liber și apropiere controlată', 'Pal Roland',
     'Automobilul reduce viteza. Cadrul 7 refuză intrarea la 18 km/h; cadrul 8 o permite la exact 15 km/h. Intrarea rămâne permisă în cadrele 8-29.'),
    ('s2', 'Vehicul deja în sens', 'Pal Roland',
     'Un vehicul circulă în sens pe o traiectorie conflictuală. Automobilul așteaptă până la cadrul 18 inclusiv. Din cadrul 19, vehiculul a ieșit din zona relevantă și intrarea este permisă.'),
    ('s3', 'Două vehicule și intervalul de siguranță', 'Pal Roland',
     'Sunt urmărite două vehicule succesive, vizibile simultan în cadrele 13-14. La cadrul 24, timpul până la conflict este exact 5 s și intrarea este refuzată; la cadrul 25, valoarea de 5,2 s permite intrarea.'),
    ('s4', 'Pieton, apoi vehicul prioritar', 'Breban Vasile Sergiu',
     'Pietonul traversează în cadrele 7-20. Cadrul 21 permite intrarea, însă un vehicul prioritar o blochează din nou în cadrele 22-24. Cadrele 25-29 sunt permise.'),
    ('s5', 'Coloană și obstacol temporar', 'Breban Vasile Sergiu',
     'Spațiul de după intrare este blocat în cadrele 6-23. În cadrele 7-10 există și un obstacol. Intrarea este permisă la cadrul 24, refuzată pentru un vehicul în 25-27 și permisă din nou în 28-29.'),
    ('s6', 'Vizibilitate și date insuficiente', 'Breban Vasile Sergiu',
     'Vizibilitatea este redusă până la cadrul 13; urmează senzori degradați în 14-18, acoperire parțială în 19-23 și viteză necunoscută la 24. Din cadrul 25 există exact 40 m vizibilitate și date complete.'),
]
RULES = [
    ('R01', 'Inițializare preventivă', 'La începutul fiecărui cadru, manevra este implicit INTERZISĂ.'),
    ('R02', 'Date insuficiente', 'Refuz dacă lipsesc măsurări esențiale, senzorii sunt degradați sau acoperirea este parțială.'),
    ('R03', 'Sens neconfirmat', 'Refuz dacă nu este confirmat sensul giratoriu semnalizat.'),
    ('R04', 'Zona de intrare', 'Întrebarea despre pătrundere este aplicabilă numai la linia de intrare.'),
    ('R05', 'Viteză', 'Refuz dacă viteza automobilului depășește 15 km/h.'),
    ('R06', 'Vizibilitate', 'Refuz dacă zona relevantă observabilă este mai mică de 40 m.'),
    ('R07', 'Intersecție blocată', 'Refuz dacă spațiul imediat după intrare este ocupat.'),
    ('R08', 'Vehicul prioritar', 'Refuz pentru orice vehicul deja în sens, pe traiectorie conflictuală, cu timp până la conflict de cel mult 5 s.'),
    ('R09', 'Pieton prioritar', 'Refuz pentru un pieton aflat pe trecerea marcată, în conflict cu traiectoria proprie.'),
    ('R10', 'Obstacol', 'Refuz dacă un obstacol ocupă traiectoria de pătrundere.'),
    ('R11', 'Obiect incomplet', 'Refuz dacă un participant observat nu are toate atributele necesare evaluării.'),
    ('R12', 'Validare finală', 'Permite intrarea numai dacă toate condițiile obligatorii sunt îndeplinite și nu există nicio restricție.'),
]
SOURCES = [
    ('Codul rutier al României - OUG nr. 195/2002 privind circulația pe drumurile publice, republicată, art. 56 și art. 57 alin. (3)-(4). Portal Legislativ.', 'https://legislatie.just.ro/Public/DetaliiDocument/312713'),
    ('Regulamentul de aplicare a Codului rutier, aprobat prin HG nr. 1391/2006, art. 135 lit. d) și h). Portal Legislativ.', 'https://legislatie.just.ro/Public/DetaliiDocument/285008'),
    ('Bianca Mitroi și Vlad Ursache, Overtaking-Expert-System și documentația PDF de referință. Schelet: Tictac 6.12, material de laborator.', 'https://github.com/BiancaMitroi/SE-OvertakingExpertSystem/tree/main/Overtaking-Expert-System'),
    ('CLIPS, Basic Programming Guide, versiunea 6.4.2.', 'https://www.clipsrules.net/documentation/v642/bpg642.pdf'),
    ('clipspy 1.0.6, Python bindings for CLIPS.', 'https://pypi.org/project/clipspy/1.0.6/'),
    ('Python 3.12, time.perf_counter_ns și get_clock_info.', 'https://docs.python.org/3.12/library/time.html#time.perf_counter_ns'),
    ('Ouster OS1, fișă tehnică rev. D, v2.2: LiDAR și măsurarea distanței.', 'https://data.ouster.io/downloads/datasheets/datasheet-revd-v2p2-os1.pdf'),
    ('Bosch Mobility, Wheel-speed sensor: măsurarea vitezei roților.', 'https://www.bosch-mobility.com/en/solutions/sensors/wheel-speed-sensor/'),
]


def tex_escape(text):
    replacements = {'\\': r'\textbackslash{}', '&': r'\&', '%': r'\%', '$': r'\$', '#': r'\#',
                    '_': r'\_', '{': r'\{', '}': r'\}', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}
    return ''.join(replacements.get(c, c) for c in text)


def plain(text):
    return re.sub('<[^>]*>', '', text).replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&')


def register_fonts():
    windows = Path('C:/Windows/Fonts')
    if (windows/'times.ttf').exists():
        regular, bold, mono = windows/'times.ttf', windows/'timesbd.ttf', windows/'consola.ttf'
    else:
        # Fonturi TrueType uzuale pe Linux; fonturile sunt incluse in PDF.
        linux = Path('/usr/share/fonts/truetype')
        regular, bold, mono = (linux/'liberation2/LiberationSerif-Regular.ttf',
                               linux/'liberation2/LiberationSerif-Bold.ttf',
                               linux/'dejavu/DejaVuSansMono.ttf')
    for name, path in [('Body', regular), ('BodyBold', bold), ('Code', mono)]:
        pdfmetrics.registerFont(TTFont(name, str(path)))
    pdfmetrics.registerFontFamily('Body', normal='Body', bold='BodyBold', italic='Body', boldItalic='BodyBold')


def build_documents():
    register_fonts()
    body = ParagraphStyle('body', fontName='Body', fontSize=10.4, leading=13.1, spaceAfter=6)
    heading = ParagraphStyle('heading', parent=body, fontName='BodyBold', fontSize=13.2, leading=16, spaceBefore=9, spaceAfter=7, keepWithNext=True)
    small = ParagraphStyle('small', parent=body, fontSize=9.0, leading=11.2, spaceAfter=4)
    cell = ParagraphStyle('cell', parent=body, fontSize=9.2, leading=11.5, spaceAfter=0)
    title = ParagraphStyle('title', parent=body, fontSize=19, leading=23, alignment=TA_CENTER, spaceAfter=9)
    subtitle = ParagraphStyle('subtitle', parent=body, alignment=TA_CENTER, fontSize=11, leading=15, spaceAfter=14)
    code_style = ParagraphStyle('code', fontName='Code', fontSize=8.2, leading=10.7, spaceAfter=8, leftIndent=5)
    story = []
    latex = [r'\documentclass[10pt,a4paper]{article}', r'\usepackage[margin=20mm]{geometry}',
             r'\usepackage{fontspec}', r'\setmainfont{TeX Gyre Termes}', r'\setmonofont{Latin Modern Mono}',
             r'\usepackage{array,booktabs,hyperref}', r'\hypersetup{hidelinks}',
             r'\setlength{\parindent}{0pt}', r'\setlength{\parskip}{5pt}', r'\begin{document}']

    def p(text, compact=False):
        story.append(Paragraph(text, small if compact else body))
        latex.append(tex_escape(plain(text))+'\n')

    def h(text):
        story.append(Paragraph(text, heading))
        latex.append(r'\subsection*{'+tex_escape(text)+'}')

    def code(text):
        story.append(Preformatted(text, code_style))
        latex.extend([r'\begin{verbatim}', text, r'\end{verbatim}'])

    def table(rows, widths, dense=False):
        style = small if dense else cell
        data = [[Paragraph(escape(str(value)), style) for value in row] for row in rows]
        t = Table(data, colWidths=[w*mm for w in widths], repeatRows=1, hAlign='LEFT')
        t.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LINEABOVE', (0, 0), (-1, 0), .7, colors.black),
            ('LINEBELOW', (0, 0), (-1, 0), .5, colors.black), ('LINEBELOW', (0, -1), (-1, -1), .6, colors.black),
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f2f2f2')),
            ('TOPPADDING', (0, 0), (-1, -1), 2 if dense else 4),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 1 if dense else 4),
            ('LEFTPADDING', (0, 0), (-1, -1), 4), ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ]))
        story.extend([t, Spacer(1, 7)])
        latex.append(r'{\small\begin{tabular}{@{}'+' '.join(f'p{{{w/10-.25:.2f}cm}}' for w in widths)+r'@{}}\toprule')
        for i, row in enumerate(rows):
            latex.append(' & '.join(tex_escape(str(v)) for v in row)+r' \\'+(r'\midrule' if i == 0 else ''))
        latex.append(r'\bottomrule\end{tabular}}'+'\n')

    def page():
        story.append(PageBreak()); latex.append(r'\clearpage')

    story.append(Spacer(1, 5*mm))
    story.append(Paragraph('Validarea pătrunderii în sensul giratoriu', title))
    story.append(Paragraph('Proiect Sisteme Expert<br/>Pal Roland și Breban Vasile Sergiu - grupa 4', subtitle))
    latex.extend([r'\begin{center}\Large Validarea pătrunderii în sensul giratoriu\end{center}',
                  r'\begin{center}Pal Roland și Breban Vasile Sergiu - grupa 4\end{center}'])
    h('1. Introducere')
    p('Aplicația validează o singură manevră: intrarea într-un sens giratoriu semnalizat, nesemaforizat și nedirijat de un polițist. Agentul primește percepții simulate și decide, pentru fiecare cadru, <b>PERMIS</b> sau <b>INTERZIS</b>, cu motivele refuzului. Deciziile sunt calculate exclusiv în CLIPS; Python lansează motorul, verifică rezultatele și măsoară duratele.')
    h('2. Scenarii de test')
    p('Sunt șase scenarii a câte 30 de cadre, în total 180. Cadrele 1-6 descriu apropierea, 7-29 situația la intrare, iar cadrul 30 automobilul deja în sens. După intrare, întrebarea nu se mai aplică și se raportează INTERZIS cu explicația corespunzătoare. Pasul nominal de 0,2 s reprezintă ordonarea datelor sintetice, nu o simulare fizică.')
    for s, name, owner, text in SCENARIOS:
        p(f'<b>{s}: {name}.</b> {text}')
    h('3. Contribuții')
    p('Repartizarea scenariilor: <b>Pal Roland - s1, s2, s3</b>; <b>Breban Vasile Sergiu - s4, s5, s6</b>. Fișierul scenes/echipa.json înregistrează aceeași repartizare. Regulile, integrarea, testele, măsurătorile și documentația sunt componente comune ale proiectului.')

    page()
    h('4. Reguli și detalii tehnice')
    p('Baza de cunoștințe este în src/DRIVER-AGENT.clp: <b>10 reguli de verificare</b> (R02-R11), plus inițializarea preventivă R01 și validarea finală R12. Inițial, manevra este refuzată; permisiunea este emisă numai dacă există toate datele necesare și nicio restricție. Fundamentul legislativ al regulilor rutiere îl constituie Codul rutier [1] și regulamentul său de aplicare [2].')
    table([['Regulă', 'Condiție', 'Interpretare în limbaj natural'], *RULES], [16, 37, 117])
    p('<b>Praguri:</b> viteza de 15 km/h și vizibilitatea de 40 m sunt admise. Un vehicul conflictual la exact 5 s impune așteptarea. Valorile 15 km/h, 40 m și 5 s sunt alegeri tehnice ale modelului, nu limite legale universale. Un interval peste 5 s nu transferă prioritatea celui care intră; modelul presupune că acesta nu stânjenește vehiculul prioritar.')
    h('4.1. Fluxul aplicației')
    p('Se păstrează structura Tictac 6.12 din materialul de laborator și din exemplul [3]. Motorul este CLIPS 6.4, accesat prin clipspy 1.0.6 [4]-[5]. MAIN alternează modulele PERCEPT-MANAGER și AGENT. La fiecare cadru sunt încărcate percepțiile, copiate în credințe temporare, evaluate regulile și afișată decizia; apoi datele temporare sunt șterse.')
    p('Saliențele ordonează etapele: cronometru 96, copiere 93, inițializare 89, restricții 0, permisiune -10, afișare -49/-50, închiderea etapei -51, curățare -85/-86, oprirea cronometrului -92. Afișarea este condiționată de decision-phase, astfel încât ștergerea credințelor nu mai poate genera mesaje suplimentare.')
    h('4.2. Domeniul și limitele modelului')
    p('Instantaneele sunt complete și independente; nu există control asupra accelerației sau direcției. Nu sunt modelate semafoare, polițist, vehicule în regim prioritar, schimbarea benzii ori ieșirea din sens. Lipsa informației produce refuz preventiv. Pragul temporal este o simplificare și nu înlocuiește evaluarea unei traiectorii reale.')

    page()
    h('5. Senzori și obținerea percepțiilor')
    p('<b>În implementarea actuală nu sunt conectați senzori reali.</b> Datele sunt scrise în fișiere .clp. Tabelul arată cum ar putea fi obținute într-o implementare fizică; timpul de achiziție și precizia percepției nu au fost măsurate în proiect.')
    table([
        ['Senzor / componentă propusă', 'Percepții furnizate și rol'],
        ['Cameră și clasificator', 'Clase de vehicule, pietoni, obstacole; indicator de sens giratoriu și trecere marcată.'],
        ['LiDAR și urmărire temporală [7]', 'Distanțe și mișcare, apoi estimarea traiectoriei și a timpului până la conflict (ttc_s).'],
        ['Viteză roți, odometrie/CAN [8]', 'Viteza automobilului propriu (speed_kmh).'],
        ['Fuziune cameră-LiDAR și hartă locală', 'Zona automobilului, spațiul liber după intrare și zona relevantă observabilă.'],
        ['Autodiagnostic și verificarea acoperirii', 'Starea sistemului (health) și observarea completă sau parțială a zonei (coverage).'],
    ], [59, 111])
    h('6. Sintaxa percepțiilor')
    p('Fiecare fapt reprezintă un triplet obiect-proprietate-valoare. Identitățile fixe sunt ego, roundabout1, entry1, road1, sensors1 și crossing1. Participanții au identități distincte (car1, car2, person1, obstacle1). Credințele folosesc sloturile bel_pobj, bel_pname, bel_pval și bel_type=moment.')
    table([
        ['Proprietate', 'Valori / unitate'],
        ['isa', 'ego_vehicle, vehicle, roundabout, entry_segment, road, sensor_system, marked_crosswalk, pedestrian, obstacle'],
        ['zone; recognized', 'approach / entry_line / inside_circle; yes / no'],
        ['speed_kmh; visibility_m', 'Număr nenegativ în km/h, respectiv metri; unknown pentru valoare indisponibilă'],
        ['state; health; coverage', 'free / blocked; ok / degraded; complete / partial'],
        ['location', 'Vehicul: circulating / exited; pieton: on_crosswalk / sidewalk / cleared'],
        ['relative_path; ttc_s', 'conflict / clear; timp nenegativ până la conflict, în secunde'],
        ['crossing', 'Identitatea trecerii marcate asociate pietonului'],
    ], [49, 121])
    code('(ag_percept (percept_pobj ego)\n  (percept_pname speed_kmh) (percept_pval 15))\n(ag_percept (percept_pobj car1)\n  (percept_pname ttc_s) (percept_pval 5.0))')
    p('Lansatorul respinge proprietăți duplicate, valori negative, obiecte fără clasă și text care nu respectă schema. Un obiect observat cu atribute lipsă este evaluat de reguli ca informație insuficientă.', compact=True)

    page()
    h('7. Măsurarea performanței și rezultatele testelor')
    p(f'Protocol: o rulare de încălzire, apoi <b>{K} repetări măsurate</b> pentru fiecare scenariu, în medii CLIPS noi. Sunt 6 × 30 × {K} = <b>{6*30*K:,} măsurători</b>. Ceasul time.perf_counter_ns [6] este monoton; diferența dintre două valori întregi în nanosecunde se calculează înainte de conversia în secunde. Rezoluția raportată pe această configurație este {REPORT["ceas"]["rezolutie_s"]*1e9:g} ns.')
    p('Intervalul măsurat începe înainte de copierea percepțiilor și se termină după inferență, generarea textului capturat și curățarea credințelor/restricțiilor. Include costul apelurilor CLIPS-Python pentru ceas și captură. Exclude citirea fișierului cadrului, încărcarea regulilor, pornirea Python, afișarea în consolă și senzorii. În consola CLIPS autonomă, ceasul nativ time rămâne disponibil; rezultatele de mai jos provin din lansatorul Python.')
    p('Pentru fiecare cadru se calculează media, dispersia de eșantion și deviația standard: media = Σx/k; s² = Σ(x - media)²/(k - 1); s = √s². P95 este valoarea de rang ceil(0,95 × n) din observațiile ordonate ale scenariului.')
    table([['Scenariu', 'PERMIS / INTERZIS', 'Medie (ms)', 'Dev. std. (ms)', 'P95 (ms)', 'Max. (ms)'],
           *[[i['scenariu'], f"{i['permise']} / {i['refuzate']}", f"{i['medie_s']*1000:.5f}",
              f"{i['deviatie_standard_s']*1000:.5f}", f"{i['p95_s']*1000:.5f}", f"{i['max_s']*1000:.5f}"] for i in ITEMS]],
          [20, 38, 28, 29, 27, 28])
    p(f'<b>Configurație:</b> {REPORT["platforma"]}; Python {REPORT["python"]}; CLIPS 6.4/clipspy 1.0.6; {REPORT["procesoare_logice"]} procesoare logice; {REPORT["procesor"]}. Execuție: {DATE}.', compact=True)
    p(f'<b>Rezultat:</b> 180/180 decizii și motive corecte; {TESTS["teste"]}/{TESTS["teste"]} teste trecute, incluzând 41 de cazuri suplimentare, șapte strategii (1.260 de decizii) și toate cele șase scenarii prin batch CLIPS. Nicio afișare duplicată; {sum(i["valori_zero"] for i in ITEMS)} timpi zero din {6*30*K:,}. Acestea sunt verificări pe date sintetice, nu o măsurare a preciziei în trafic real.')
    h('8. Rulare și interpretarea rezultatelor')
    p('Pe Windows x64, din rădăcina proiectului, lângă RULARE.cmd, runtime-ul inclus permite rularea fără instalări globale:')
    code('.\\RULARE.cmd --scenariu s5\n.\\unelte\\VERIFICARE.cmd\n.\\unelte\\TESTE.cmd\n.\\unelte\\MASURATORI.cmd')
    p('Programul afișează în consolă o singură linie pentru fiecare dintre cele 30 de cadre ale unui scenariu: numărul cadrului, decizia PERMIS sau INTERZIS și, în caz de refuz, motivul sau motivele. La final se afișează numărul de cadre verificate și totalul deciziilor din fiecare categorie.', compact=True)
    p('Exemplu de ieșire pentru scenariul s5 (extras):', compact=True)
    code('Cadrul 23: INTERZIS - asteapta, nu patrunde: intersectia este blocata.\nCadrul 24: PERMIS - poate patrunde in sensul giratoriu.\nCadrul 25: INTERZIS - asteapta, nu patrunde: vehicul cu prioritate in sens.\nCadrul 28: PERMIS - poate patrunde in sensul giratoriu.\nCadrul 29: PERMIS - poate patrunde in sensul giratoriu.\nCadrul 30: INTERZIS - automobilul este deja in sens; intrarea nu se mai aplica.\nScenariul 5: 30 cadre verificate, 3 PERMIS / 27 INTERZIS.')
    p('Cadrul 30 nu indică o interdicție de circulație în sens, ci faptul că manevra de intrare nu mai este aplicabilă. Deciziile și statisticile se găsesc în rezultate/decizii_sN.csv și rezultate/timpi_sN.csv. Timpii variază cu încărcarea calculatorului; după măsurători noi se regenerează documentele.', compact=True)

    page()
    h('9. Timpii medii pentru fiecare cadru')
    p(f'Valori în milisecunde, media celor {K} repetări. Dispersia, deviația standard, minimul și maximul fiecărui cadru sunt în rezultate/timpi_sN.csv; observațiile individuale sunt în timpi_brut_sN.csv.', compact=True)
    stats = []
    for i in range(1, 7):
        with (ROOT/f'rezultate/timpi_s{i}.csv').open() as f:
            stats.append(list(csv.DictReader(f, delimiter=';')))
    table([['Cadru', 's1 (ms)', 's2 (ms)', 's3 (ms)', 's4 (ms)', 's5 (ms)', 's6 (ms)'],
           *[[t, *[f"{float(s[t-1]['medie_ms']):.5f}" for s in stats]] for t in range(1, 31)]],
          [17, 25.5, 25.5, 25.5, 25.5, 25.5, 25.5], dense=True)
    h('Bibliografie')
    for i, (label, url) in enumerate(SOURCES, 1):
        story.append(Paragraph(f'[{i}] <a href="{escape(url, quote=True)}" color="black">{escape(label)}</a>', small))
        latex.append(f'[{i}] '+r'\href{'+url+'}{'+tex_escape(label)+'}\n\n')
    p('Referințele sunt accesibile prin linkurile din PDF. Nu se atribuie proiectului performanțe de detecție sau timpi ai unor senzori neimplementați.', compact=True)

    output = ROOT/'documentatie/Documentatie_Sens_Giratoriu.pdf'
    output.parent.mkdir(parents=True, exist_ok=True)

    def footer(canvas, doc):
        canvas.setFont('Body', 9)
        canvas.drawCentredString(A4[0]/2, 12*mm, str(doc.page))

    doc = SimpleDocTemplate(str(output), pagesize=A4, rightMargin=20*mm, leftMargin=20*mm,
                            topMargin=17*mm, bottomMargin=18*mm,
                            title='Validarea pătrunderii în sensul giratoriu',
                            author='Pal Roland; Breban Vasile Sergiu')
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    latex.append(r'\end{document}')
    (ROOT/'documentatie/Documentatie_Sens_Giratoriu.tex').write_text('\n'.join(latex)+'\n', encoding='utf-8')
    return output


def build_readme():
    rows = '\n'.join(f"| {i['scenariu']} | {SCENARIOS[n][1]} | {i['permise']} | {i['refuzate']} | {i['medie_s']*1000:.5f} | {i['deviatie_standard_s']*1000:.5f} | {i['p95_s']*1000:.5f} | {i['max_s']*1000:.5f} |" for n, i in enumerate(ITEMS))
    readme = r'''# Sistem expert pentru pătrunderea în sensul giratoriu

Proiect Sisteme Expert - Pal Roland și Breban Vasile Sergiu, grupa 4.

Aplicația primește percepții simulate și decide pentru fiecare cadru dacă intrarea
într-un sens giratoriu este **PERMISĂ** sau **INTERZISĂ**, explicând refuzul.
Deciziile sunt calculate exclusiv prin regulile din `src/DRIVER-AGENT.clp`.
Motor: CLIPS 6.4 / clipspy 1.0.6, pe structura Tictac 6.12.

**10 reguli de verificare**, plus inițializare și validare (12 reguli CLIPS în total).
**6 scenarii × 30 de cadre = 180 de cadre**: Pal Roland - s1-s3;
Breban Vasile Sergiu - s4-s6. Repartizarea este în `scenes/echipa.json`.

## Cum rulezi

Pe **Windows x64**, descarcă și extrage repository-ul sau clonează-l:

```powershell
git clone https://github.com/vasibreban27/SE-Rundabout-ExpertSystem.git
cd SE-Rundabout-ExpertSystem
.\RULARE.cmd --scenariu s4
```

Python și bibliotecile necesare sunt incluse în `runtime/`. Nu trebuie instalat
nimic separat și nu este necesar internet la rulare. Aplicația rulează în consolă.
Dublu clic pe **RULARE.cmd** pornește toate scenariile; `--scenariu` acceptă s1-s6.
Scripturile `.cmd` așteaptă o tastă la final.

Din rădăcina proiectului:

| Comandă | Rezultat |
|---|---|
| `.\RULARE.cmd` | Rulează și verifică toate cele 180 de cadre |
| `.\RULARE.cmd --scenariu s4` | Rulează cele 30 de cadre din s4 |
| `.\unelte\VERIFICARE.cmd` | Compară deciziile și motivele cu rezultatele așteptate |
| `.\unelte\TESTE.cmd` | Rulează toate cele 58 de teste |
| `.\unelte\MASURATORI.cmd` | O încălzire + 30 de repetări măsurate/scenariu |

Fără pauză la final, pentru terminal sau automatizare:

```powershell
.\runtime\python.exe -B src\ruleaza.py --scenariu s4
.\runtime\python.exe -B src\ruleaza.py --verifica
.\runtime\python.exe -B tests\teste.py
.\runtime\python.exe -B src\ruleaza.py --masuratori --k 30 --incalzire 1
```

Rularea/verificarea actualizează logurile, deciziile și raportul de verificare din
`rezultate/`. Măsurătorile actualizează și timpii/statisticile; testele actualizează
raportul de regresie. Pentru refacerea setului complet: verificare, măsurători,
apoi teste. Codul de ieșire este 0 la succes și nenul la eroare.

## Regulile sistemului expert

Regulile sunt implementate în [`src/DRIVER-AGENT.clp`](src/DRIVER-AGENT.clp),
iar pragurile de modelare sunt definite în [`src/headers.clp`](src/headers.clp).

| ID | Regulă CLIPS | Condiție și efect |
|---|---|---|
| R01 | `init-entry` | Inițializează fiecare decizie ca INTERZISĂ (refuz preventiv). |
| R02 | `incomplete-context` | Refuză intrarea dacă senzorii sunt degradați, acoperirea este incompletă sau lipsesc date esențiale valide. |
| R03 | `unconfirmed-roundabout` | Refuză intrarea dacă sensul giratoriu nu este confirmat. |
| R04 | `outside-entry-area` | Refuză validarea dacă automobilul nu se află la linia de intrare. |
| R05 | `entry-speed-too-high` | Refuză intrarea la o viteză mai mare de 15 km/h. |
| R06 | `insufficient-visibility` | Refuză intrarea dacă vizibilitatea este sub 40 m. |
| R07 | `blocked-entry` | Refuză intrarea dacă spațiul necesar este blocat. |
| R08 | `circulating-vehicle-conflict` | Refuză intrarea dacă un vehicul din sens are traiectorie conflictuală și TTC (timp estimat până la conflict) de cel mult 5 s. |
| R09 | `pedestrian-on-crosswalk` | Refuză intrarea dacă un pieton se află pe o trecere marcată, pe o traiectorie conflictuală. |
| R10 | `obstacle-on-entry-path` | Refuză intrarea dacă există un obstacol pe traiectoria de pătrundere. |
| R11 | `incomplete-object` | Refuză intrarea dacă un vehicul, pieton sau obstacol observat nu are toate informațiile necesare. |
| R12 | `validate-roundabout-entry` | Permite intrarea numai dacă toate condițiile obligatorii sunt îndeplinite și nu există nicio restricție. |

R01 stabilește decizia implicită, R02–R11 colectează restricțiile, iar R12
validează manevra după verificări. Dacă sunt identificate mai multe restricții,
toate motivele sunt raportate. Se afișează o singură decizie pentru fiecare cadru.
INTERZIS poate indica o restricție, date insuficiente sau o întrebare inaplicabilă.

## Scenariile de testare

Fiecare scenariu conține 30 de cadre consecutive, cu un pas nominal de 0,2 s.
Scenariile acoperă atât condiții favorabile, cât și situații de conflict,
date incomplete și valori la limitele pragurilor de modelare.

| Scenariu | Situație simulată | Cadre PERMIS | Responsabil |
|---|---|---|---|
| [s1](scenes/scenariul%201) | Sens liber; reducerea vitezei de la 18 km/h la pragul de 15 km/h. | t8–t29 | Pal Roland |
| [s2](scenes/scenariul%202) | Așteptarea unui vehicul deja în sens, până la eliberarea zonei de conflict. | t19–t29 | Pal Roland |
| [s3](scenes/scenariul%203) | Două vehicule succesive; intervalul de 5 s este refuzat, iar cel de 5,2 s este acceptat în model. | t25–t29 | Pal Roland |
| [s4](scenes/scenariul%204) | Pieton pe trecere, urmat de un vehicul prioritar în sens. | t21, t25–t29 | Breban Vasile Sergiu |
| [s5](scenes/scenariul%205) | Coloană la intrare, obstacol temporar și un vehicul prioritar după eliberarea spațiului. | t24, t28–t29 | Breban Vasile Sergiu |
| [s6](scenes/scenariul%206) | Vizibilitate redusă, senzori degradați, acoperire parțială și viteză necunoscută; revenire la condiții valide. | t25–t29 | Breban Vasile Sergiu |

În toate scenariile, cadrul t30 reprezintă automobilul deja aflat în sens,
deci întrebarea privind intrarea nu mai este aplicabilă. Cadrele sunt disponibile
în [`percepts/`](percepts/), iar deciziile și motivele așteptate în
[`scenes/asteptat.csv`](scenes/asteptat.csv). Permisiunea este o decizie a modelului,
nu o comandă de executare a manevrei.

## Rezultatele obținute

Măsurare: **@DATE@**, **@K@ repetări/cadru** după o rulare de încălzire.

| Scenariu | Situație | PERMIS | INTERZIS | Medie (ms) | Dev. std. (ms) | P95 (ms) | Maxim (ms) |
|---|---|---:|---:|---:|---:|---:|---:|
@ROWS@

- **180/180 decizii și motive corecte** față de `scenes/asteptat.csv`.
- **@TESTS@/@TESTS@ teste trecute**, incluzând 41 de cazuri suplimentare, șapte strategii,
  șase scenarii batch CLIPS și verificări pentru structură, ceas, argumente și statistici.
- **1.260 de decizii** verificate cu cele șapte strategii CLIPS, fără afișări duplicate.
- **@MEASUREMENTS@ măsurători**, **@ZEROS@ valori zero**.

Configurație: @PLATFORM@; Python @PYTHON@; @CPU@;
@CORES@ procesoare logice; rezoluția declarată a ceasului: **@RESOLUTION@ ns**.

Ceasul monoton `time.perf_counter_ns` măsoară copierea percepțiilor, inferența,
mesajele capturate și curățarea, inclusiv costul callback-urilor. Exclude citirea
fișierelor, încărcarea regulilor, pornirea Python, consola și senzorii.
Tabelul agregă cele 900 de observații/scenariu; P95 folosește rangul `ceil(0.95 * n)`.
Statisticile fiecărui cadru sunt în `timpi_sN.csv`, iar valorile individuale în
`timpi_brut_sN.csv`. CSV-urile folosesc `;` și punctul zecimal. Timpii variază cu
calculatorul și încărcarea acestuia; nu sunt garanții de timp real.

## Documentație și organizare

[Deschide documentația PDF](documentatie/Documentatie_Sens_Giratoriu.pdf).
Documentul are cinci pagini și include scenariile, regulile în limbaj natural,
senzorii propuși, măsurătorile fiecărui cadru și bibliografia.

| Folder | Conținut |
|---|---|
| `src/` | Toate regulile CLIPS, batch-ul `go`, lansatorul Python și dependențele aplicației |
| `percepts/` | Fișierele t1.clp-t30.clp pentru fiecare dintre cele șase scenarii |
| `scenes/` | Descrierile, rezultatele așteptate și repartizarea în echipă |
| `tests/` | Suita reproductibilă de teste |
| `rezultate/` | Loguri, decizii, timpi, statistici și rapoarte JSON |
| `documentatie/` | Documentația PDF și sursa LaTeX |
| `unelte/` | Comenzi de verificare/măsurare, generatorul documentelor și manifestul |
| `runtime/` | Python x64, clipspy și licențele componentelor |

`unelte/genereaza_documentatia.py` este un utilitar de întreținere: reconstruiește
PDF-ul, sursa LaTeX și README-ul din rapoartele existente. Nu se rulează pentru a
porni aplicația. Pașii de regenerare sunt în [ghidul uneltelor](unelte/README.md).

Pentru rulare directă în consola CLIPS, cu directorul curent în rădăcina proiectului:

```clips
(batch* "src/go")
```

Scenariul implicit este scene1; se poate schimba `?*perceptsDir*` din
`src/headers.clp`. Batch-ul se oprește la t30, fără a încerca t31. În consola CLIPS
se folosește ceasul nativ `time`; pentru măsurători precise folosește lansatorul Python.
Cu un Python propriu: instalează `python -m pip install -r src/requirements.txt`,
apoi rulează `python src/ruleaza.py`.

## Ipoteze și proveniență

Pragurile **15 km/h**, **40 m** și **5 s** sunt alegeri de modelare, nu limite legale
universale. Sunt folosite percepții sintetice; nu există senzori reali sau control
asupra unui automobil. Modelul nu acoperă semafoare, polițist, vehicule în regim
prioritar, schimbarea benzii ori ieșirea din sens.

Structura provine din Tictac 6.12 și din
[exemplul Bianca Mitroi / Vlad Ursache](https://github.com/BiancaMitroi/SE-OvertakingExpertSystem/tree/main/Overtaking-Expert-System).
Regulile și scenariile sunt adaptate pentru sensul giratoriu. Sursele rutiere și
tehnice sunt în bibliografia PDF-ului; licențele runtime-ului sunt în `runtime/`.
'''
    values = {'DATE': DATE, 'K': str(K), 'ROWS': rows, 'TESTS': str(TESTS['teste']),
              'MEASUREMENTS': str(sum(i['masuratori'] for i in ITEMS)), 'ZEROS': str(sum(i['valori_zero'] for i in ITEMS)),
              'PLATFORM': REPORT['platforma'], 'PYTHON': REPORT['python'], 'CPU': REPORT['procesor'],
              'CORES': str(REPORT['procesoare_logice']), 'RESOLUTION': f"{REPORT['ceas']['rezolutie_s']*1e9:g}"}
    for key, value in values.items(): readme = readme.replace('@'+key+'@', value)
    (ROOT/'README.md').write_text(readme.replace('\\\\', '\\'), encoding='utf-8')


def main():
    if TESTS['status'] != 'PASS' or len(ITEMS) != 6 or any(i['cadre'] != 30 or i['verificare'] != 'PASS' for i in ITEMS):
        raise RuntimeError('Refaceti masuratorile complete si testele inainte de generarea documentelor')
    path = build_documents()
    build_readme()
    print(f'Documente actualizate: {path}')


if __name__ == '__main__': main()
