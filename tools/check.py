"""Trusted synthetic fixtures only. --runtime runs the same independent cases against src/dpr."""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from datetime import date
from pathlib import Path

import yaml
from jsonschema import Draft201909Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[1]
TODAY = date(2026, 12, 17)
sys.path.insert(0, str(ROOT / 'src'))


def load(path):
    return yaml.safe_load(path.read_text(encoding='utf-8'))


def require(condition, detail):
    if not condition:
        raise AssertionError(detail)


def standards_check(folder):
    for f, standard in [('product.odps.yaml', 'odps'),
                        ('contracts/source.odcs.yaml', 'odcs'),
                        ('contracts/result.odcs.yaml', 'odcs')]:
        schema = json.loads((ROOT/'schemas'/f'{standard}.json').read_text(encoding='utf-8'))
        Draft201909Validator(schema, format_checker=FormatChecker()).validate(load(folder/f))


def reference(folder):
    """Narrow fixture oracle. It is not a loader for user-supplied code or files."""
    b = load(folder/'runtime.yaml')
    source = load(folder/'contracts/source.odcs.yaml')
    result = load(folder/'contracts/result.odcs.yaml')
    product = load(folder/'product.odps.yaml')
    for side, doc in [('input', source), ('output', result)]:
        port, = product[side+'Ports']
        require(port['contractId']==doc['id'] and port['name']==b[side]['port']
                and doc['version']==b[side]['version'], side)
    require(product['outputPorts'][0]['inputContracts'] ==
            [dict(id=source['id'], version=source['version'])], 'lineage')
    require(product['id']==b['product']['id'] and product['version']==b['product']['version'], 'product')
    query = (folder/'query.sql').read_text(encoding='utf-8')
    auth = b['authorization']
    pre = b['preflight']
    rules = {r['id']:r for t in source['schema'] for r in t.get('quality', [])}
    require(set(rules)==set(pre['checks']), 'rules')
    schema = b['requestSchema']
    validator = Draft201909Validator(schema,format_checker=FormatChecker())
    day, = [k for k,v in schema['properties'].items() if v.get('format')=='date']
    obj, = result['schema']
    col, = obj['properties']
    def evaluate(db, params, principal, today):
        if principal is None:
            return {'status': 'UNAUTHENTICATED'}
        if not validator.is_valid(params) or date.fromisoformat(params[day]) >= today:
            return {'status': 'INVALID_ARGUMENT'}
        scopes = principal.get(auth['allowedFrom'].split('.')[1], [])
        if auth['role'] not in principal['roles'] or params[auth['scope']] not in scopes:
            return {'status': 'FORBIDDEN'}
        db.execute('BEGIN')
        batch = db.execute(pre['manifest'],params).fetchall()
        if len(batch)>1:
            return {'status':'CHECK_FAILED', 'rule':'manifest'}
        if not batch or batch[0][0]!=pre['readyState']:
            return {'status':'NOT_READY'}
        if type(batch[0][1]) is not int or batch[0][1]<0:
            return {'status':'CHECK_FAILED', 'rule':'manifest'}
        for key in pre['checks']:
            rule = rules[key]
            if db.execute(rule['query'],params).fetchone()[0]!=rule['mustBe']:
                return {'status':'CHECK_FAILED','rule':key}
        cur = db.execute(query,params)
        rows = cur.fetchall()
        if len(rows)!=1 or [x[0] for x in cur.description]!=[col['name']]:
            return {'status':'OUTPUT_INVALID'}
        value = rows[0][0]
        if type(value) is not int or value<col['logicalTypeOptions']['minimum']:
            return {'status':'OUTPUT_INVALID'}
        return {'status':'OK','data':{col['name']:value}}
    return evaluate


class BadOutput(sqlite3.Connection):
    """Inject the original negative-result test at the test database boundary."""
    def execute(self, sql, *args, **kwargs):
        if ' AS OVERDUE_COUNT' in sql.upper():
            return super().execute('SELECT -1 AS overdue_count')
        return super().execute(sql,*args,**kwargs)


def exercise(build):
    count = 0
    for foldername, date_key, scope, role, grants, col in [
        ('project-overdue','day','dept','project_reader',
         {'effectiveDepartments':[f'D0{i}' for i in range(1,9)]}, 'overdue_count'),
        ('station-volume','pass_date','station_id','station_reader',
         {'effectiveStations':[f'S00{i}' for i in range(1,8)]}, 'vehicle_count')]:
        folder = ROOT/'examples'/foldername
        standards_check(folder)
        run = build(folder)
        fixture = (folder/'tests/fixture.sql').read_text(encoding='utf-8')
        for t in load(folder/'tests/cases.yaml'):
            label = foldername + ' / ' + t['name']
            params = {date_key:t.get(date_key,'2026-12-16'),scope:t[scope],**t.get('extra',{})}
            who = {'id':'demo','roles':[t.get('role',role)],**grants} if t.get('authenticated',True) else None
            cls = BadOutput if t.get('injectNegativeResult') else sqlite3.Connection
            db = sqlite3.connect(':memory:',factory=cls)
            try:
                db.executescript(fixture)
                db.execute('PRAGMA query_only=ON')
                trace = []
                db.set_trace_callback(trace.append)
                actual = run(db, params, who, TODAY)
                require(actual['status']==t['status'], (label,t,actual))
                if t['status']=='OK':
                    require(actual.get('data')=={col:t['count']} and type(actual['data'][col]) is int,(label,actual))
                else:
                    require('data' not in actual,(label,actual))
                if 'rule' in t:
                    require(actual.get('rule')==t['rule'],(label,actual))
                if t['status'] in ('UNAUTHENTICATED','FORBIDDEN','INVALID_ARGUMENT'):
                    require(not any('SELECT' in s.upper() for s in trace),(label,trace))
                count += 1
                print('PASS',label,actual['status'],actual.get('data',''))
            finally:
                db.close()
    require(count==24, count)
    print(f'PASS {count}/24 · 6 official-schema checks')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--runtime',action='store_true',help='Use the M1 runtime adapter')
    args = parser.parse_args()
    if args.runtime:
        try:
            from dpr.acceptance import build
        except ModuleNotFoundError as exc:
            if exc.name != 'dpr.acceptance':
                raise
            raise SystemExit('M1 pending. Implement src/dpr/acceptance.py per docs/02-M1.md.')
        print('TARGET src/dpr')
        exercise(build)
    else:
        print('TARGET trusted reference only')
        exercise(reference)
