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
    rows = '\n'.join(f"| {i['scenariu']} | {i['permise']} | {i['refuzate']} | {i['medie_s']*1000:.5f} | {i['deviatie_standard_s']*1000:.5f} | {i['p95_s']*1000:.5f} | {i['max_s']*1000:.5f} |" for i in ITEMS)
    readme = r'''# Roundabout Entry Expert System

A rule-based decision-support system for roundabout entry, built with CLIPS and Python. It evaluates simulated traffic observations against an explicit knowledge base and produces explainable entry decisions, validated through automated regression tests and reproducible performance benchmarks.

**Technology stack:** CLIPS 6.4 · Python 3.12 · clipspy 1.0.6 · Tictac 6.12

## Overview

The system models entry into a signed, unsignalized roundabout. Its decision logic considers circulating vehicles, pedestrian crossings, obstacles, entry availability, vehicle speed, visibility, and the quality of perception data.

- **Symbolic reasoning:** 12 decision rules executed by the native CLIPS inference engine.
- **Explainability:** a single decision per frame, with explicit reasons for refusal when applicable.
- **Conservative validation:** entry is prohibited by default and allowed only after all required conditions are satisfied.
- **Reproducible evaluation:** six scenarios, 180 input frames, automated validation, and statistical performance reports.

## Quick Start

The repository includes a self-contained Windows x64 runtime. No global Python or CLIPS installation is required to use the bundled launcher.

```powershell
git clone https://github.com/vasibreban27/SE-Rundabout-ExpertSystem.git
cd SE-Rundabout-ExpertSystem
.\RULARE.cmd --scenariu s5
```

Execute commands from the repository root. Scenario IDs range from `s1` to `s6`; omit `--scenariu` to run all scenarios. The `.cmd` scripts pause before exiting.

| Command | Purpose |
| --- | --- |
| `.\RULARE.cmd` | Execute and verify all scenarios |
| `.\RULARE.cmd --scenariu s5` | Execute a single scenario |
| `.\unelte\VERIFICARE.cmd` | Validate decisions and restrictions against expected results |
| `.\unelte\TESTE.cmd` | Run the regression suite |
| `.\unelte\MASURATORI.cmd` | Benchmark all scenarios with one warm-up and 30 measured repetitions |

### Example output

The CLI currently emits Romanian messages. The following excerpt from scenario 5 illustrates the decision format and final verification summary:

```text
Cadrul 23: INTERZIS - asteapta, nu patrunde: intersectia este blocata.
Cadrul 24: PERMIS - poate patrunde in sensul giratoriu.
Cadrul 25: INTERZIS - asteapta, nu patrunde: vehicul cu prioritate in sens.
...
Cadrul 28: PERMIS - poate patrunde in sensul giratoriu.
Cadrul 29: PERMIS - poate patrunde in sensul giratoriu.
Cadrul 30: INTERZIS - automobilul este deja in sens; intrarea nu se mai aplica.
Scenariul 5: 30 cadre verificate, 3 PERMIS / 27 INTERZIS.
```

`PERMIS` means entry is allowed by the model. `INTERZIS` means entry is denied due to a restriction, insufficient information, or an inapplicable maneuver. Frame 30 illustrates the latter: the vehicle is already inside the roundabout.

### Direct execution

For automated runs without an interactive pause:

```powershell
.\runtime\python.exe -B src\ruleaza.py --scenariu s5
.\runtime\python.exe -B src\ruleaza.py --verifica
.\runtime\python.exe -B tests\teste.py
.\runtime\python.exe -B src\ruleaza.py --masuratori --k 30 --incalzire 1
```

With a separately installed compatible Python environment:

```bash
python -m pip install -r src/requirements.txt
python src/ruleaza.py --scenariu s5
```

The rules can also be executed from a standalone CLIPS console, with the working directory set to the repository root:

```clips
(batch* "src/go")
```

Native execution defaults to `scene1`; change `?*perceptsDir*` in [`src/headers.clp`](src/headers.clp) to select another scenario. It stops after frame 30. The native batch uses the CLIPS `time` clock; use the Python runner for high-resolution benchmarking.

## Architecture

```mermaid
flowchart LR
    A["Synthetic traffic snapshots"] --> B["PERCEPT-MANAGER"]
    B --> C["Temporary beliefs (ag_bel)"]
    C --> D["CLIPS inference engine"]
    E["Decision rules (R01-R12)"] --> D
    D --> F["Decision and restriction codes"]
    F --> G["Console output and verification"]
    F --> H["CSV / JSON reports"]
```

The Tictac module structure coordinates perception loading and inference. For each frame, `ag_percept` facts are converted into temporary `ag_bel` facts. CLIPS evaluates the knowledge base through forward chaining, emits the decision, and clears temporary state before processing the next frame.

Rule salience controls initialization, restriction evaluation, final validation, output, and cleanup. Python embeds the native engine through clipspy and handles orchestration, validation, timing, and reporting; the traffic decision logic remains entirely in CLIPS.

### Perception model

The current implementation consumes interpreted, synthetic observations rather than raw sensor streams. The following components describe a conceptual physical implementation, not integrated hardware.

| Proposed component | Observations |
| --- | --- |
| Camera and object classifier | Vehicles, pedestrians, obstacles, signs, marked crossings |
| LiDAR and temporal tracking | Distances, motion, trajectory conflicts, estimated time to conflict (`ttc_s`) |
| Wheel-speed sensors / odometry / CAN | Ego-vehicle speed (`speed_kmh`) |
| Sensor fusion and local map | Entry zone, available space, usable visibility |
| Diagnostics and coverage assessment | Perception subsystem health and coverage (`sensors1`) |

`sensors1` represents the aggregate perception subsystem, not an individual physical sensor.

## Knowledge Base

The decision rules are implemented in [`src/DRIVER-AGENT.clp`](src/DRIVER-AGENT.clp). Thresholds and templates are defined in [`src/headers.clp`](src/headers.clp).

| ID | CLIPS rule | Behavior |
| --- | --- | --- |
| R01 | `init-entry` | Initialize each decision as prohibited. |
| R02 | `incomplete-context` | Reject entry when essential data is missing or invalid, sensor health is degraded, or coverage is incomplete. |
| R03 | `unconfirmed-roundabout` | Reject entry when the roundabout has not been confirmed. |
| R04 | `outside-entry-area` | Reject entry validation outside the entry line. |
| R05 | `entry-speed-too-high` | Reject entry above 15 km/h. |
| R06 | `insufficient-visibility` | Reject entry when usable visibility is below 40 m. |
| R07 | `blocked-entry` | Reject entry when the required entry space is blocked. |
| R08 | `circulating-vehicle-conflict` | Reject entry when a circulating vehicle has a conflicting path and an estimated time to conflict of 5 s or less. |
| R09 | `pedestrian-on-crosswalk` | Reject entry when a pedestrian on a marked crossing conflicts with the ego vehicle's path. |
| R10 | `obstacle-on-entry-path` | Reject entry when an obstacle conflicts with the entry path. |
| R11 | `incomplete-object` | Reject entry when an observed vehicle, pedestrian, or obstacle lacks required attributes. |
| R12 | `validate-roundabout-entry` | Allow entry only when all mandatory conditions are satisfied and no restrictions exist. |

R01 establishes default denial, R02–R11 collect restrictions, and R12 grants permission after validation. Multiple restrictions can coexist.

## Evaluation Scenarios

Each scenario contains 30 synthetic snapshots at a nominal interval of 0.2 s. The interval orders the inputs; it is not a physical simulation timestep.

| Scenario | Coverage | Frames allowing entry |
| --- | --- | --- |
| [s1](scenes/scenariul%201) | Clear roundabout and speed reduction from 18 to 15 km/h | t8–t29 |
| [s2](scenes/scenariul%202) | Right-of-way for a circulating vehicle | t19–t29 |
| [s3](scenes/scenariul%203) | Multiple vehicles and the 5 s / 5.2 s conflict-time boundary | t25–t29 |
| [s4](scenes/scenariul%204) | Pedestrian crossing followed by a circulating vehicle | t21, t25–t29 |
| [s5](scenes/scenariul%205) | Blocked entry, temporary obstacle, and subsequent vehicle conflict | t24, t28–t29 |
| [s6](scenes/scenariul%206) | Reduced visibility, degraded sensors, partial coverage, and unknown speed | t25–t29 |

Frame 30 represents the vehicle already inside the roundabout in every scenario. Inputs are in [`percepts/`](percepts/); expected decisions and restrictions are in [`scenes/asteptat.csv`](scenes/asteptat.csv).

## Validation and Performance

Results below are drawn from the committed evaluation reports, not a live CI status.

| Validation metric | Recorded result |
| --- | ---: |
| Expected decisions and restriction codes matched | @FRAMES@/@FRAMES@ |
| Regression tests passed | @TESTS@/@TESTS@ |
| Additional test cases | @EXTRA@ |
| CLIPS conflict-resolution strategies evaluated | @STRATEGIES@ |
| Decisions verified across strategies | @STRATEGY_DECISIONS@ |
| Measured frame-processing durations | @MEASUREMENTS@ |
| Zero-duration measurements | @ZEROS@ |

The regression suite covers boundary conditions, incomplete inputs, multiple restrictions, all seven CLIPS strategies, native batch execution, and output consistency.

### Benchmark results

Recorded on **@DATE@** with @K@ measured repetitions per frame after @WARMUP@ warm-up run(s) per scenario. All durations in the table are in milliseconds.

| Scenario | Allowed | Prohibited | Mean (ms) | Std. dev. (ms) | P95 (ms) | Max (ms) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
@ROWS@

Environment: @PLATFORM@; Python @PYTHON@; @CPU@; @CORES@ logical processors. Reported clock resolution: @RESOLUTION@ ns.

### Measurement methodology

The runner exposes Python's monotonic `time.perf_counter_ns()` clock to CLIPS. Timing includes conversion of perceptions into beliefs, inference, captured output, temporary-state cleanup, and callback overhead. It excludes file loading, rule loading, Python startup, physical console rendering, and sensor acquisition.

Frame-level statistics use the arithmetic mean, sample variance, sample standard deviation, minimum, and maximum. Scenario-level statistics aggregate all measured frames and also include the median and the nearest-rank 95th percentile (`ceil(0.95 * n)`). These are host-dependent experimental measurements, not real-time guarantees.

Reports and raw data are available in [`rezultate/`](rezultate/):

| Artifact | Contents |
| --- | --- |
| [`raport_masuratori.json`](rezultate/raport_masuratori.json) | Benchmark configuration and scenario-level statistics |
| [`raport_regresie.json`](rezultate/raport_regresie.json) | Recorded regression results |
| `timpi_sN.csv` | Per-frame timing statistics |
| `timpi_brut_sN.csv` | Individual timing observations |
| `decizii_sN.csv` / `log_sN.txt` | Decision verification and execution logs |

CSV files use semicolon delimiters and decimal points. Timing values are stored primarily in seconds; the frame-level CSV also provides the mean in milliseconds.

## Repository Structure

```text
.
├── src/            # CLIPS knowledge base, modules, and Python runner
├── percepts/       # Scenario input facts
├── scenes/         # Scenario specifications and expected results
├── tests/          # Automated regression suite
├── rezultate/      # Execution logs, timing data, and reports
├── documentatie/   # Technical report and LaTeX source
├── unelte/         # Verification, benchmarking, and maintenance utilities
├── runtime/        # Bundled Windows x64 Python/clipspy runtime
└── RULARE.cmd      # Windows launcher
```

## Documentation and Maintenance

- [Technical report (Romanian, PDF)](documentatie/Documentatie_Sens_Giratoriu.pdf)
- [LaTeX source](documentatie/Documentatie_Sens_Giratoriu.tex)
- [Maintenance utilities (Romanian)](unelte/README.md)

Execution updates decision logs and the verification report. Benchmarking replaces timing data and the aggregate measurement report; a single-scenario benchmark produces a partial aggregate report. To reproduce a complete evaluation, run verification, benchmarking, and regression testing in that order. Commands return exit code 0 on success and a nonzero code on failure.

To regenerate the report and this README from the stored evaluation results using a standard Python installation:

```powershell
python -m pip install -r unelte/requirements-documentatie.txt
python unelte/genereaza_documentatia.py
.\runtime\python.exe -B unelte\manifest.py --actualizeaza
.\runtime\python.exe -B unelte\manifest.py
```

Close the PDF before regenerating it on Windows. The documentation generator is not required for normal application execution.

## Scope and Limitations

This is an academic expert-system prototype, not a production autonomous-driving or vehicle-control system. It operates on synthetic perception facts and does not implement physical sensing, sensor fusion, trajectory estimation, or vehicle actuation.

The 15 km/h speed threshold, 40 m visibility threshold, and 5 s conflict-time threshold are model parameters, not universal statutory limits. A conflict time above 5 s does not transfer right-of-way to the entering vehicle. Traffic signals, police direction, emergency-vehicle priority, lane changes, and roundabout exits are outside the modeled scope.

## References and Contributors

The traffic rules draw on the Romanian road code (Emergency Ordinance No. 195/2002, Articles 56 and 57(3)–(4)) and its implementing regulation (Government Decision No. 1391/2006, Article 135(d) and (h)), as documented in the technical report. The Tictac 6.12 laboratory framework and the [Overtaking Expert System](https://github.com/BiancaMitroi/SE-OvertakingExpertSystem/tree/main/Overtaking-Expert-System) by Bianca Mitroi and Vlad Ursache provided the structural reference.

Further technical references and component licenses are available in the [technical report](documentatie/Documentatie_Sens_Giratoriu.pdf) and [`runtime/`](runtime/).

Developed by **Pal Roland** (s1–s3) and **Breban Vasile Sergiu** (s4–s6). Scenario ownership is recorded in [`scenes/echipa.json`](scenes/echipa.json). The rule base, integration, tests, and documentation are shared contributions.
'''
    values = {'DATE': DATE, 'K': str(K), 'ROWS': rows, 'TESTS': str(TESTS['teste']),
              'FRAMES': str(sum(i['cadre'] for i in ITEMS)), 'EXTRA': str(TESTS['cazuri_suplimentare']),
              'STRATEGIES': str(len(TESTS['strategii'])), 'STRATEGY_DECISIONS': str(TESTS['decizii_verificate_strategii']),
              'WARMUP': str(REPORT['incalzire']),
              'MEASUREMENTS': str(sum(i['masuratori'] for i in ITEMS)), 'ZEROS': str(sum(i['valori_zero'] for i in ITEMS)),
              'PLATFORM': REPORT['platforma'], 'PYTHON': REPORT['python'], 'CPU': REPORT['procesor'],
              'CORES': str(REPORT['procesoare_logice']), 'RESOLUTION': f"{REPORT['ceas']['rezolutie_s']*1e9:g}"}
    for key, value in values.items(): readme = readme.replace('@'+key+'@', value)
    (ROOT/'README.md').write_text(readme, encoding='utf-8')


def main():
    if TESTS['status'] != 'PASS' or len(ITEMS) != 6 or any(i['cadre'] != 30 or i['verificare'] != 'PASS' for i in ITEMS):
        raise RuntimeError('Refaceti masuratorile complete si testele inainte de generarea documentelor')
    path = build_documents()
    build_readme()
    print(f'Documente actualizate: {path}')


if __name__ == '__main__': main()
