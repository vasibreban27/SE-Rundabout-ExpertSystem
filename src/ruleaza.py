"""Lansator si masuratori. Deciziile sunt luate numai de motorul CLIPS."""
from __future__ import annotations
import argparse
import csv
import json
import math
import os
from pathlib import Path
import platform
import re
import statistics
import sys
import time
from datetime import datetime

import clips

ROOT = Path(__file__).resolve().parents[1]
FILES = ['headers.clp', 'MAIN-rules.clp', 'PERCEPT-MANAGER.clp',
         'AddMomentBelifsGetStartTime.clp', 'DRIVER-AGENT.clp',
         'TellDeleteMomentBelifsGetEndTime.clp', 'initials.clp', 'maneuverValidityASK.clp']
N = 30
FACT = re.compile(r'\(ag_percept\s+\(percept_pobj\s+([A-Za-z][A-Za-z0-9_-]*)\)\s+'
                  r'\(percept_pname\s+([A-Za-z][A-Za-z0-9_-]*)\)\s+'
                  r'\(percept_pval\s+([A-Za-z0-9_.-]+)\)\s*\)')
VALUES = {
    'isa': {'ego_vehicle','vehicle','roundabout','entry_segment','road','sensor_system','marked_crosswalk','pedestrian','obstacle'},
    'zone': {'approach','entry_line','inside_circle'}, 'recognized': {'yes','no'},
    'state': {'free','blocked'}, 'health': {'ok','degraded'}, 'coverage': {'complete','partial'},
    'location': {'circulating','exited','on_crosswalk','sidewalk','cleared'},
    'relative_path': {'conflict','clear'}
}
DECISION_LABELS = {'allowed':'PERMIS','prohibited':'INTERZIS'}

class Capture(clips.Router):
    def __init__(self, echo=False):
        super().__init__('project-output', 30)
        self.parts, self.errors, self.echo = [], [], echo
        self.pending = ''
    def query(self, name):
        return name in {'stdout','stderr','stdwrn','werror','wtrace'}
    def write(self, name, message):
        self.parts.append(message)
        if name in {'stderr','werror'}: self.errors.append(message)
        if self.echo:
            self.pending += message
            while '\n' in self.pending:
                line,self.pending = self.pending.split('\n',1)
                if line.startswith('Cadrul '): print(line,flush=True)
    @property
    def text(self): return ''.join(self.parts)

def read_frame(path):
    text = re.sub(r';[^\n]*', '', path.read_text(encoding='ascii'))
    facts = FACT.findall(text)
    if not facts or FACT.sub('', text).strip():
        raise ValueError(f'Fapte invalide in {path}')
    seen = set()
    for obj, prop, value in facts:
        if (obj, prop) in seen: raise ValueError(f'Proprietate duplicata: {path.name}: {obj}.{prop}')
        seen.add((obj,prop))
        if prop in VALUES:
            if value not in VALUES[prop]: raise ValueError(f'Valoare necunoscuta {prop}={value}')
        elif prop in {'speed_kmh','visibility_m','ttc_s'}:
            if value == 'unknown' and prop != 'ttc_s': continue
            try: number = float(value)
            except ValueError: raise ValueError(f'Valoare numerica necesara: {prop}={value}')
            if not 0 <= number < float('inf'): raise ValueError(f'Valoare in afara domeniului: {prop}')
        elif prop == 'crossing':
            if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*', value): raise ValueError('Referinta crossing invalida')
        else: raise ValueError(f'Proprietate necunoscuta: {prop}')
    # Validare de schema; lipsa unei masurari este admisa si tratata in CLIPS.
    classes = {o:v for o,p,v in facts if p == 'isa'}
    expected_types = {'ego':'ego_vehicle','roundabout1':'roundabout','entry1':'entry_segment',
                      'road1':'road','sensors1':'sensor_system','crossing1':'marked_crosswalk'}
    for obj, kind in expected_types.items():
        if classes.get(obj) != kind: raise ValueError(f'Identitate obligatorie lipsa: {obj}.isa={kind}')
    for obj, prop, value in facts:
        if obj not in classes: raise ValueError(f'Obiect fara isa: {obj}')
    return facts

def check_inputs(scenario):
    directory = ROOT/'percepts'/('scene'+scenario[1:])
    actual = {p.name for p in directory.glob('*.clp')}
    if actual != {f't{i}.clp' for i in range(1,N+1)}:
        raise ValueError(f'{scenario}: trebuie sa existe exact t1.clp ... t{N}.clp')
    return {i: len(read_frame(directory/f't{i}.clp')) for i in range(1,N+1)}

def load_environment(echo=False):
    env = clips.Environment()
    router = Capture(echo)
    env.add_router(router)
    for name in FILES: env.load(str(ROOT/'src'/name))
    return env, router

def configure_clock(env):
    """Inlocuieste numai ceasul; toate deciziile raman in regulile CLIPS."""
    env.eval('(set-current-module AGENT)')
    env.define_function(time.perf_counter_ns, name='perf-counter-ns')
    env.eval('(bind ?*ag-clock-function* perf-counter-ns)')
    env.eval('(bind ?*ag-clock-units-per-second* 1000000000.0)')


def run_scenario(scenario, echo=False, directory=None, count=N, strategy=None):
    os.chdir(ROOT)
    env, router = load_environment(echo)
    env.reset()
    configure_clock(env)
    env.eval('(set-current-module PERCEPT-MANAGER)')
    folder = str(directory or ROOT/'percepts'/('scene'+scenario[1:])).replace('\\','/') + '/'
    env.eval(f'(bind ?*perceptsDir* "{folder}")')
    env.eval(f'(bind ?*nr-cadre* {count})')
    env.eval('(set-current-module AGENT)')
    env.eval('(bind ?*ag-technical-output* TRUE)')
    env.eval('(bind ?*ag-measure-time* TRUE)')
    env.eval('(bind ?*ag-readable-output* TRUE)')
    env.eval('(set-current-module MAIN)')
    if strategy: env.eval(f'(set-strategy {strategy})')
    activations = env.run(100000)
    text = router.text
    if router.errors: raise RuntimeError(''.join(router.errors))
    if f'SFARSIT scenariu: {count} cadre.' not in text: raise RuntimeError('Rularea nu a ajuns la sfarsitul scenariului')
    decisions, reasons, timings = {}, {}, {}
    readable_frames = []
    for line in text.splitlines():
        if line.startswith('DECISION;'):
            _,t,m,v = line.split(';')
            t = int(t)
            if t in decisions: raise RuntimeError(f'Doua decizii pentru cadrul {t}')
            if m != 'roundabout-entry-maneuver' or v not in {'allowed','prohibited'}: raise RuntimeError(line)
            decisions[t] = v
        elif line.startswith('REASON;'):
            _,t,c,o = line.split(';')
            reasons.setdefault(int(t), set()).add(c)
        elif line.startswith('TIME;'):
            _,t,v = line.split(';')
            if int(t) in timings: raise RuntimeError('Timp duplicat')
            timings[int(t)] = float(v)
        elif line.startswith('Cadrul '):
            readable_frames.append(int(line.split(':', 1)[0].split()[1]))
    if set(decisions) != set(range(1,count+1)): raise RuntimeError('Lipsesc decizii')
    if set(timings) != set(decisions): raise RuntimeError('Lipsesc timpi: activati ?*ag-measure-time* in headers.clp')
    if any(v <= 0 for v in timings.values()): raise RuntimeError('Durata nemasurabila; verificati ceasul de inalta rezolutie')
    if sorted(readable_frames) != list(range(1,count+1)):
        raise RuntimeError('Afisare lipsa sau duplicata pentru un cadru')
    env.eval('(set-current-module AGENT)')
    leftovers = [str(f) for f in env.facts() if f.template.name in {'ag_bel','restriction','tstart','measurement','decision-phase'}]
    if leftovers: raise RuntimeError(f'Fapte temporare ramase: {leftovers}')
    # Nu se pastreaza referinte Python la fapte CLIPS intre medii.
    del env
    return decisions, reasons, timings, text, activations

def read_oracle():
    with (ROOT/'scenes/asteptat.csv').open(encoding='ascii',newline='') as fp:
        rows = list(csv.DictReader(fp,delimiter=';'))
    result = {(r['scenariu'],int(r['cadru'])): (r['decizie_asteptata'],set(filter(None,r['motive_asteptate'].split('+')))) for r in rows}
    expected = {(f's{i}',t) for i in range(1,7) for t in range(1,N+1)}
    if len(rows) != len(expected) or set(result) != expected:
        raise ValueError('Oracolul trebuie sa contina exact 180 de cadre distincte')
    return result

def save_csv(path, header, rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='ascii',newline='') as fp:
        out=csv.writer(fp,delimiter=';'); out.writerow(header); out.writerows(rows)

def main():
    parser=argparse.ArgumentParser(description='Tictac 6.12 - patrundere in sens giratoriu')
    parser.add_argument('--scenariu', choices=['toate',*[f's{i}' for i in range(1,7)]],
                        help='Implicit toate cele sase scenarii')
    parser.add_argument('--verifica',action='store_true',help='Compara deciziile si motivele cu oracolul de 180 de cadre')
    parser.add_argument('--masuratori',action='store_true',help='Repeta fiecare scenariu si calculeaza media, dispersia si deviatia standard')
    parser.add_argument('--k',type=int,default=30,help='Repetari masurate; implicit 30')
    parser.add_argument('--incalzire',type=int,default=1,help='Rulari nemasurate/scenariu; implicit 1')
    args=parser.parse_args()
    if args.k<2: parser.error('k trebuie sa fie cel putin 2')
    if args.incalzire<0: parser.error('incalzire trebuie sa fie nenegativa')
    selection=args.scenariu or 'toate'
    scenarios=[f's{i}' for i in range(1,7)] if selection=='toate' else [selection]
    oracle=read_oracle()
    output=ROOT/'rezultate'
    output.mkdir(exist_ok=True)
    report={'motor':'CLIPS 6.4 (extensie nativa clipspy 1.0.6)', 'framework':'Tictac 6.12',
            'python':platform.python_version(), 'platforma':platform.platform(), 'procesor':platform.processor(),
            'procesoare_logice':os.cpu_count(), 'data_executiei_iso':datetime.now().astimezone().isoformat(),
            'k':args.k if args.masuratori else 1,
            'incalzire':args.incalzire if args.masuratori else 0,
            'ceas':{'functie':'time.perf_counter_ns',
                    'implementare':time.get_clock_info('perf_counter').implementation,
                    'rezolutie_s':time.get_clock_info('perf_counter').resolution,
                    'monoton':time.get_clock_info('perf_counter').monotonic},
            'interval_masurat':'copiere perceptii, inferenta CLIPS, output capturat, curatare; fara I/O fisiere si consola',
            'scenarii':[]}
    for scenario in scenarios:
        print(f'\nScenariul {scenario[1:]}')
        counts=check_inputs(scenario)
        all_times={t:[] for t in range(1,N+1)}
        raw=[]
        if args.masuratori:
            for _ in range(args.incalzire):
                warm_d,warm_r,_,_,_=run_scenario(scenario)
                if any((warm_d[t],warm_r.get(t,set())) != oracle[(scenario,t)] for t in range(1,N+1)):
                    raise RuntimeError(f'{scenario}: rezultat incorect la incalzire')
        for repetition in range(1,(args.k if args.masuratori else 1)+1):
            decisions,reasons,timings,log,activations=run_scenario(scenario,echo=False)
            # Afisarea pe consola se face dupa masurare, o data pentru fiecare cadru.
            if repetition==1:
                for line in log.splitlines():
                    if line.startswith('Cadrul '): print(line)
            for t in range(1,N+1):
                expected, expected_reasons=oracle[(scenario,t)]
                if decisions[t]!=expected or reasons.get(t,set())!=expected_reasons:
                    raise RuntimeError(f'{scenario}/t{t}: obtinut {decisions[t]} {sorted(reasons.get(t,set()))}; asteptat {expected} {sorted(expected_reasons)}')
                all_times[t].append(timings[t])
                raw.append([scenario,t,repetition,format(timings[t],'.12g'),DECISION_LABELS[decisions[t]],counts[t]])
            if repetition==1:
                (output/f'log_{scenario}.txt').write_text(log,encoding='ascii')
                save_csv(output/f'decizii_{scenario}.csv',['scenariu','cadru','decizie','asteptat','motive','verificat'],
                    [[scenario,t,DECISION_LABELS[decisions[t]],DECISION_LABELS[oracle[(scenario,t)][0]],'+'.join(sorted(reasons.get(t,set()))),'OK'] for t in range(1,N+1)])
        allowed=sum(v=='allowed' for v in decisions.values())
        item={'scenariu':scenario,'cadre':N,'permise':allowed,'refuzate':N-allowed,'activari':activations,'verificare':'PASS'}
        if args.masuratori:
            save_csv(output/f'timpi_brut_{scenario}.csv',['scenariu','cadru','repetare','timp_s','decizie','nr_perceptii'],raw)
            save_csv(output/f'timpi_{scenario}.csv',['scenariu','cadru','k','nr_perceptii','medie_s','dispersie_esantion_s2','deviatie_standard_s','medie_ms','min_s','max_s'],
                [[scenario,t,args.k,counts[t],format(statistics.mean(v),'.12g'),format(statistics.variance(v),'.12g'),format(statistics.stdev(v),'.12g'),format(statistics.mean(v)*1000,'.12g'),min(v),max(v)] for t,v in all_times.items()])
            values=[v for ts in all_times.values() for v in ts]
            item.update(medie_s=statistics.mean(values),mediana_s=statistics.median(values),
                        p95_s=sorted(values)[max(0, math.ceil(.95*len(values))-1)],
                        deviatie_standard_s=statistics.stdev(values),
                        min_s=min(values),max_s=max(values),valori_zero=sum(v==0 for v in values),masuratori=len(values))
        report['scenarii'].append(item)
        print(f'Scenariul {scenario[1:]}: {N} cadre verificate, {allowed} PERMIS / {N-allowed} INTERZIS.')
    filename='raport_masuratori.json' if args.masuratori else 'raport_verificare.json'
    (output/filename).write_text(json.dumps(report,indent=2,ensure_ascii=True)+'\n',encoding='ascii')
    if args.verifica or args.masuratori: print('Rapoartele sunt salvate in folderul rezultate.')

if __name__=='__main__':
    try: main()
    except Exception as exc:
        print(f'EROARE: {exc}',file=sys.stderr)
        sys.exit(1)
