"""Diagnostic replay ONLY in the offline generation container. The scorer gets unmodified code."""
import ast
import contextlib
import copy
import json
import re
import sys
import types
from pathlib import Path


def stable(obj):
    try:
        return re.sub(r'0x[0-9a-fA-F]{6,}', '0xADDR', repr(obj))[:800]
    except Exception:
        return '<unprintable>'


class Sites(ast.NodeTransformer):
    # Keep original line numbers. The second, non-blocking pass is for localization only.
    def visit_Assert(self, node):
        call = ast.Call(func=ast.Name(id='_trial_site', ctx=ast.Load()),
                        args=[ast.Constant('%s:%s' % (node.lineno, node.col_offset)), node.test],
                        keywords=[])
        return ast.copy_location(ast.Expr(value=call), node)


@contextlib.contextmanager
def fresh(m, index):
    it = iter(m.build_cases())
    try:
        for _ in range(index + 1):
            case = next(it, None)
        if not isinstance(case, dict) or set(case) != {'args', 'kwargs'}:
            raise ValueError('missing or invalid case at %s' % index)
        yield case
    finally:
        if hasattr(it, 'close'):
            it.close()


def call_codes(target):
    obj = target
    if isinstance(obj, type):
        obj = obj.__init__
    elif not hasattr(obj, '__code__') and hasattr(obj, '__call__'):
        obj = obj.__call__
    return {getattr(obj, '__code__', None)} - {None}


def trial(m, index, given=None, soft=False):
    data = dict(index=index, hit=[], fail=[], invoked=False, observed=0,
                obs=None, verdict='error')
    original = m._observe
    target = m.target
    codes = call_codes(target)

    def watch(frame, event, arg):
        if (event == 'call' and frame.f_code in codes) or (event == 'c_call' and arg is target):
            data['invoked'] = True

    def observe(case):
        data['observed'] += 1
        if given is not None:
            val = copy.deepcopy(given)
        else:
            saved = sys.getprofile()
            sys.setprofile(watch)
            try:
                val = original(case)
            finally:
                sys.setprofile(saved)
        if not isinstance(val, dict) or len(json.dumps(val, allow_nan=False)) > 3000:
            raise TypeError('_observe must return a compact JSON object')
        data['obs'] = json.loads(json.dumps(val, allow_nan=False))
        return val

    def site(key, value):
        data['hit'].append(key)
        if not value:
            data['fail'].append(key)
            if not soft:
                raise AssertionError(key)

    m._observe, m._trial_site = observe, site
    try:
        with fresh(m, index) as case:
            data['input'] = stable(case)
            try:
                m.check_case(case)
                data['verdict'] = 'accept'
            except AssertionError:
                if not data['fail']:
                    raise
                data['verdict'] = 'reject'
            if data['observed'] != 1 or (data['fail'] and not soft and data['verdict']=='accept'):
                raise ValueError('missing/repeated observation or caught assertion')
    except BaseException as exc:
        data.update(verdict='error', error=type(exc).__name__ + ' ' + stable(exc)[:260])
    finally:
        m._observe = original
    return data


def controls(p):
    """Split compound edits. A synthetic cross is a question, never a label."""
    a,b=p['good'],p['bad']
    panel={'good':a,'bad':b}
    if 'alt' in p and p['alt'] not in panel.values():
        panel['alt']=p['alt']
    changed=[k for k in sorted(a) if k in b and a[k]!=b[k]]
    if 1<len(changed)<=4 and set(a)==set(b):
        for key in changed:
            obs=copy.deepcopy(a)
            obs[key]=b[key]
            if obs not in panel.values():
                panel['cross'+str(len(panel))]=obs
    return panel


def run(code, probes):
    tree = ast.parse(code, '<certificate>')
    locations = {'%s:%s' % (n.lineno, n.col_offset): code.splitlines()[n.lineno-1].strip()[:220]
                 for n in ast.walk(tree) if isinstance(n, ast.Assert)}
    m = types.ModuleType('_triad_cert')
    sys.modules[m.__name__] = m
    exec(compile(ast.fix_missing_locations(Sites().visit(tree)), '<certificate>', 'exec'), m.__dict__)
    result = {'rows': {}, 'errors': [], 'sites': locations,
              'target': str(getattr(m.target, '__module__', '')) + '.' +
                        str(getattr(m.target, '__qualname__', stable(m.target)))}
    # Separate copy of the actual submitted source, without the AST hooks.
    original = types.ModuleType('_triad_original')
    sys.modules[original.__name__] = original
    exec(compile(code, '<original>', 'exec'), original.__dict__)
    result['factory']=[]
    it=iter(original.build_cases())
    try:
        for i,case in enumerate(it):
            if i>=40:
                result['errors'].append('factory exceeds diagnostic bound')
                break
            rec=dict(input=stable(case),verdict='accept')
            try:
                original.check_case(case)
            except AssertionError:
                rec['verdict']='reject'
            except BaseException as exc:
                rec['verdict']='error'
                result['errors'].append('factory %d '%i+stable(exc)[:240])
            result['factory'].append(rec)
    finally:
        if hasattr(it,'close'):
            it.close()
    if not isinstance(probes, list) or not probes or len(probes)>12:
        raise ValueError('need 1 to 12 probes')
    for pos, p in enumerate(probes):
        try:
            index = p['index']
            if not isinstance(index, int) or not 0 <= index < 40:
                raise ValueError('index outside 0..39')
            if not all(isinstance(p[k],dict) for k in ('good','bad')) or p['good']==p['bad']:
                raise ValueError('need two distinct observations')
            for key,given in {'real':None,**controls(p)}.items():
                if key!='real' and not isinstance(given,dict):
                    raise ValueError('invalid substitute')
                row = trial(m, index, given)
                if row['verdict']=='reject' and row['obs'] is not None:
                    follow = trial(m, index, row['obs'], soft=True)
                    row['soft_censored'] = follow['verdict']=='error'
                    if follow['fail'][:1] == row['fail'] and follow.get('input')==row.get('input'):
                        row['fail'] = list(dict.fromkeys(follow['fail']))
                row.update(rule=str(p['rule']), facts=str(p['facts'])[:480])
                result['rows']['p%d.%s'%(pos,key)] = row
                if row['verdict']=='error':
                    result['errors'].append('p%d.%s '%(pos,key)+row['error'])
                elif key=='real' and (index>=len(result['factory']) or
                        result['factory'][index]!={'input':row['input'],'verdict':row['verdict']}):
                    result['errors'].append('p%d unstable input or execution mismatch'%pos)
        except Exception as e:
            result['errors'].append('p%d '%pos+stable(e))
    return result


if __name__=='__main__':
    sys.path.insert(0, '/testbed')
    try:
        obj = json.loads(Path(sys.argv[1]).read_text())
        report = run(obj['code'],obj['probes'])
    except BaseException as e:
        report = {'rows':{},'errors':[type(e).__name__+' '+stable(e)], 'sites':{}}
    Path(sys.argv[2]).write_text(json.dumps(report, allow_nan=False))
