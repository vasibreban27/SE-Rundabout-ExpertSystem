"""Regresie reproductibila: cazuri limita, 7 strategii, CLIPS autonom, rezultate.

Rulare: runtime\\python.exe -B tests/teste.py
Nu necesita pytest. Cazurile sintetice sunt scrise numai intr-un folder temporar.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
import re
import statistics
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
import ruleaza as app

STRATEGIES = ('depth', 'breadth', 'lex', 'mea', 'complexity', 'simplicity', 'random')
BASE = {(o, p): v for o, p, v in app.read_frame(app.ROOT/'percepts/scene1/t8.clp')}
CASES = []


def add_case(name, changes=None, extra=None, reasons=()):
    facts = BASE.copy()
    for key, value in (changes or {}).items():
        if value is None:
            facts.pop(key, None)
        else:
            facts[key] = str(value)
    facts.update(extra or {})
    CASES.append((name, facts, set(reasons)))


def vehicle(name='car1', ttc='2', path='conflict'):
    return {(name, 'isa'): 'vehicle', (name, 'location'): 'circulating',
            (name, 'relative_path'): path, (name, 'ttc_s'): ttc}


def pedestrian(location='on_crosswalk', path='conflict'):
    return {('person1', 'isa'): 'pedestrian', ('person1', 'location'): location,
            ('person1', 'relative_path'): path, ('person1', 'crossing'): 'crossing1'}


add_case('baza_libera')
for value in ('no', None):
    add_case(f'roundabout1_recognized_{value}', {('roundabout1', 'recognized'): value}, reasons=['sens_neconfirmat'])
for obj, prop, value in [('sensors1', 'health', None), ('sensors1', 'coverage', None),
                         ('ego', 'speed_kmh', None), ('ego', 'speed_kmh', 'unknown'),
                         ('road1', 'visibility_m', None), ('road1', 'visibility_m', 'unknown'),
                         ('entry1', 'state', None)]:
    add_case(f'{obj}_{prop}_{value}', {(obj, prop): value}, reasons=['date_insuficiente'])
add_case('ego_speed_kmh_15.01', {('ego', 'speed_kmh'): '15.01'}, reasons=['viteza_prea_mare'])
add_case('road1_visibility_m_39.99', {('road1', 'visibility_m'): '39.99'}, reasons=['vizibilitate_redusa'])
add_case('entry1_state_blocked', {('entry1', 'state'): 'blocked'}, reasons=['intersectie_blocata'])
for value in ('0', '14.99', '15'):
    add_case(f'viteza_{value}', {('ego', 'speed_kmh'): value})
for value in ('40', '40.01'):
    add_case(f'vizibilitate_{value}', {('road1', 'visibility_m'): value})
for value in ('0', '4.99', '5', '5.01', '100'):
    add_case(f'ttc_{value}', extra=vehicle(ttc=value), reasons=['vehicul_prioritar'] if float(value) <= 5 else [])
for index, prop in enumerate(('location', 'relative_path', 'ttc_s'), 1):
    data = vehicle(ttc='6'); data.pop(('car1', prop))
    add_case(f'vehicul_incomplet_{index}', extra=data, reasons=['obiect_incomplet'])
for index, prop in enumerate(('location', 'relative_path', 'crossing'), 1):
    data = pedestrian(path='clear'); data.pop(('person1', prop))
    add_case(f'pieton_incomplet_{index}', extra=data, reasons=['obiect_incomplet'])
add_case('pieton_trotuar', extra=pedestrian('sidewalk'))
add_case('pieton_traverseaza', extra=pedestrian(), reasons=['pieton_prioritar'])
add_case('pieton_alta_traiectorie', extra=pedestrian(path='clear'))
add_case('obstacol_incomplet', extra={('obstacle1', 'isa'): 'obstacle'}, reasons=['obiect_incomplet'])
for name, path in [('obstacol_conflict', 'conflict'), ('obstacol_lateral', 'clear')]:
    add_case(name, extra={('obstacle1', 'isa'): 'obstacle', ('obstacle1', 'relative_path'): path},
             reasons=['obstacol_pe_traiectorie'] if path == 'conflict' else [])
add_case('doi_unul_conflict', extra={**vehicle(path='clear'), **vehicle('car2')}, reasons=['vehicul_prioritar'])


def write_frame(path, facts):
    path.write_text(''.join(f'(ag_percept (percept_pobj {o}) (percept_pname {p}) (percept_pval {v}))\n'
                            for (o, p), v in facts.items()), encoding='ascii')


class Regression(unittest.TestCase):
    def run_case(self, facts, reasons):
        with TemporaryDirectory(prefix='se-roundabout-') as folder:
            path = Path(folder)/'t1.clp'
            write_frame(path, facts)
            app.read_frame(path)
            d, r, times, log, _ = app.run_scenario('s1', directory=folder, count=1)
        self.assertEqual(d, {1: 'prohibited' if reasons else 'allowed'})
        self.assertEqual(r.get(1, set()), reasons)
        self.assertGreater(times[1], 0)
        self.assertEqual(sum(l.startswith('Cadrul ') for l in log.splitlines()), 1)

    def test_extra_curatare_conflict_intre_cadre(self):
        with TemporaryDirectory(prefix='se-roundabout-') as folder:
            write_frame(Path(folder)/'t1.clp', {**BASE, **vehicle()})
            write_frame(Path(folder)/'t2.clp', BASE)
            d, r, _, _, _ = app.run_scenario('s1', directory=folder, count=2)
        self.assertEqual(d, {1: 'prohibited', 2: 'allowed'})
        self.assertEqual(r.get(1), {'vehicul_prioritar'})
        self.assertFalse(r.get(2))

    def invalid_frame(self, suffix='', changes=None):
        facts = BASE.copy(); facts.update(changes or {})
        with TemporaryDirectory(prefix='se-roundabout-') as folder:
            path = Path(folder)/'t1.clp'; write_frame(path, facts)
            with path.open('a') as f: f.write(suffix)
            with self.assertRaises(ValueError): app.read_frame(path)

    def test_extra_duplicat(self):
        self.invalid_frame('(ag_percept (percept_pobj ego) (percept_pname speed_kmh) (percept_pval 5))')

    def test_extra_injectie(self):
        self.invalid_frame('(exit)')

    def test_extra_valoare_negativa(self):
        self.invalid_frame(changes={('ego', 'speed_kmh'): '-1'})

    def test_extra_fara_isa(self):
        self.invalid_frame(changes={('car9', 'ttc_s'): '4'})

    def test_structura_si_repartizare(self):
        self.assertEqual(app.N, 30)
        self.assertEqual(len(app.read_oracle()), 180)
        for i in range(1, 7): self.assertEqual(len(app.check_inputs(f's{i}')), 30)
        team = json.loads((app.ROOT/'scenes/echipa.json').read_text())
        self.assertEqual(sorted(len(s['scenarii']) for s in team['studenti']), [3, 3])
        self.assertEqual({s for p in team['studenti'] for s in p['scenarii']}, {f's{i}' for i in range(1, 7)})
        rules = (app.ROOT/'src/DRIVER-AGENT.clp').read_text()
        self.assertEqual(rules.count('(defrule '), 12)
        for body in rules.split('(defrule ')[1:]:
            rhs = re.sub(r';[^\n]*', '', body.split('=>', 1)[1])
            self.assertNotRegex(rhs, r'\(if\b')

    def test_ceas_nanosecunde_intregi(self):
        env, router = app.load_environment(); env.reset(); app.configure_clock(env)
        self.assertEqual(str(env.eval('?*ag-clock-function*')), 'perf-counter-ns')
        self.assertEqual(env.eval('?*ag-clock-units-per-second*'), 1e9)
        ticks = iter([8_000_000_000_000_000_000, 8_000_000_000_000_000_137])
        env.define_function(lambda: next(ticks), name='test-clock')
        self.assertEqual(env.eval('(- (test-clock) (test-clock))'), -137)
        self.assertFalse(router.errors)

    def test_rezultate_masurate(self):
        report = json.loads((app.ROOT/'rezultate/raport_masuratori.json').read_text())
        self.assertEqual(report['ceas']['functie'], 'time.perf_counter_ns')
        self.assertGreaterEqual(report['k'], 30)
        self.assertGreaterEqual(report['incalzire'], 1)
        self.assertEqual(len(report['scenarii']), 6)
        for item in report['scenarii']:
            scenario = item['scenariu']
            with (app.ROOT/f'rezultate/timpi_brut_{scenario}.csv').open() as f:
                raw = list(csv.DictReader(f, delimiter=';'))
            with (app.ROOT/f'rezultate/timpi_{scenario}.csv').open() as f:
                stats = list(csv.DictReader(f, delimiter=';'))
            self.assertEqual(len(raw), 30*report['k'])
            self.assertEqual(len(stats), 30)
            self.assertEqual({(int(r['cadru']), int(r['repetare'])) for r in raw},
                             {(t, k) for t in range(1, 31) for k in range(1, report['k']+1)})
            self.assertTrue(all(float(r['timp_s']) > 0 for r in raw))
            values = [float(r['timp_s']) for r in raw]
            self.assertEqual(item['cadre'], 30)
            self.assertEqual(item['masuratori'], len(raw))
            self.assertTrue(math.isclose(item['medie_s'], statistics.mean(values), rel_tol=1e-8))
            for row in stats:
                values = [float(r['timp_s']) for r in raw if r['cadru'] == row['cadru']]
                for field, value in [('medie_s', statistics.mean(values)),
                                     ('dispersie_esantion_s2', statistics.variance(values)),
                                     ('deviatie_standard_s', statistics.stdev(values))]:
                    self.assertTrue(math.isclose(float(row[field]), value, rel_tol=1e-8, abs_tol=1e-18))

    def test_cli_argumente_invalide(self):
        for args in (['--k', '1'], ['--incalzire', '-1'], ['--scenariu', 's7']):
            result = subprocess.run([sys.executable, '-B', str(app.ROOT/'src/ruleaza.py'), *args],
                                    capture_output=True, text=True, cwd=app.ROOT)
            self.assertEqual(result.returncode, 2)


def case_test(facts, reasons):
    def test(self): self.run_case(facts, reasons)
    return test


for name, facts, reasons in CASES:
    setattr(Regression, 'test_extra_'+name, case_test(facts, reasons))


def strategy_test(strategy):
    def test(self):
        oracle = app.read_oracle()
        for i in range(1, 7):
            s = f's{i}'
            with self.subTest(scenario=s):
                decisions, reasons, _, log, _ = app.run_scenario(s, strategy=strategy)
                self.assertEqual(len([l for l in log.splitlines() if l.startswith('Cadrul ')]), 30)
                for t in range(1, 31):
                    self.assertEqual((decisions[t], reasons.get(t, set())), oracle[(s, t)])
    return test


for strategy in STRATEGIES:
    setattr(Regression, 'test_strategie_'+strategy, strategy_test(strategy))


def native_test(index):
    def test(self):
        scenario = f's{index}'
        folder = (app.ROOT/f'percepts/scene{index}').as_posix()+'/'
        setup = (f'(reset)\n(set-current-module PERCEPT-MANAGER)\n'
                 f'(bind ?*perceptsDir* "{folder}")\n'
                 '(set-current-module AGENT)\n(bind ?*ag-technical-output* TRUE)\n'
                 '(set-current-module MAIN)')
        batch = (app.ROOT/'src/go').read_text().replace('(reset)', setup)
        with TemporaryDirectory(prefix='se-roundabout-') as temp:
            path = Path(temp)/'go'; path.write_text(batch)
            env, router = app.load_environment()
            env.batch_star(str(path))
        self.assertFalse(router.errors)
        self.assertIn('SFARSIT scenariu: 30 cadre.', router.text)
        lines = router.text.splitlines()
        self.assertEqual(sorted(int(l.split(':')[0].split()[1]) for l in lines if l.startswith('Cadrul ')), list(range(1, 31)))
        decisions = {}; reasons = {}
        for line in lines:
            if line.startswith('DECISION;'):
                _, t, _, value = line.split(';'); self.assertNotIn(int(t), decisions); decisions[int(t)] = value
            elif line.startswith('REASON;'):
                _, t, reason, _ = line.split(';'); reasons.setdefault(int(t), set()).add(reason)
        oracle = app.read_oracle()
        self.assertEqual(len(decisions), 30)
        for t in range(1, 31): self.assertEqual((decisions[t], reasons.get(t, set())), oracle[(scenario, t)])
    return test


for i in range(1, 7): setattr(Regression, f'test_nativ_s{i}', native_test(i))


def main():
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(Regression)
    extra_count = sum(name.startswith('test_extra_') for name in dir(Regression))
    if extra_count != 41: raise RuntimeError(f'Se asteapta 41 de cazuri suplimentare, exista {extra_count}')
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    report = {'status': 'PASS' if result.wasSuccessful() else 'FAIL',
              'teste': result.testsRun, 'cazuri_suplimentare': extra_count,
              'strategii': list(STRATEGIES), 'decizii_verificate_strategii': 7*180,
              'scenarii_native': 6, 'cadre_per_scenariu': 30,
              'erori': [{'test': str(t), 'detalii': msg} for t, msg in result.errors+result.failures]}
    (app.ROOT/'rezultate').mkdir(exist_ok=True)
    (app.ROOT/'rezultate/raport_regresie.json').write_text(json.dumps(report, indent=2)+'\n', encoding='ascii')
    return 0 if result.wasSuccessful() else 1


if __name__ == '__main__': sys.exit(main())
