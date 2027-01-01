"""Post-run descriptive checks. No model, generation path, or benchmark access."""
from collections import Counter
import json
import sys
from statistics import median

from evidence import checks, compact, digest, valid
from launch import ROOT, OUT, SHARED, FINAL, JOURNALS, read, sha, stamps, snapshot_arms
from report import table, write_csv, csvrows, history


def one(key, r):
    journal = JOURNALS / key / 'trace.jsonl'
    assert r['trace_hash'] == sha(journal.read_bytes())
    assert r['batch'] == sha(SHARED.read_bytes())
    events = [json.loads(line) for line in journal.open()]
    counts = Counter()
    owners, roles = set(), set()
    quotes, costs = [], Counter()
    first_route = first_rp = ''
    all_reviews = {}
    original = r['stages']['T0']
    rounds = r['rounds']
    final = r['stages']['final']
    calls, actions = Counter(), Counter()
    hypoth = []
    touched = set()
    revision_events = []
    kept_versions = set()
    attention = []
    initial = None
    actual_requirement = None
    for i, row in enumerate(events):
        k = row['kind']
        if k == 'role_start':
            role, phase = row['role'], row['phase']
            payload = row['payload']
            requirement = payload['requirement']
            assert digest(requirement) == r['req']
            if role == 'spec':
                base = {'task', 'phase', 'requirement'}
                assert set(payload) == (base if phase == 'initial' else base | {'contract','facts','checks','signature'})
                if phase == 'initial':
                    actual_requirement = requirement
                else:
                    for item in payload['facts']:
                        assert set(item) == {'label', 'premise', 'observations','tested'}
                        for observation in item['observations']:
                            assert set(observation) <= {'given','after','return','raised','view','before_state','after_state'}
            if role == 'challenge' and phase == 'repair':
                assert not {'certificate', 'focus'} & set(payload)
                body = payload.get('owner',{}).get('body','')
            if phase == 'review':
                sent_ids = {ob['id'] for ob in payload['contract']['obligations']}
                sent_labels = {fact['label'] for fact in payload['facts']}
            refinements = payload.get('contract', {}).get('refinements', [])
            if refinements:
                assert refinements == hypoth
                counts['H_read_'+role] += 1
                touched.add(hypoth[-1]['order'])
        elif k == 'role_result':
            roles.add(row['role'])
            if row['phase'] == 'repair':
                response = row['result']
                counts['repair_responses'] += 1
                prefix='first_repair' if counts['repair_responses']==1 else 'later_repair'
                counts[prefix+'_requested'] += 1
                counts[prefix+'_body'] += int(bool(body))
                counts[prefix+'_offered'] += int(bool(response['old'].strip()))
                if not response['old'].strip():
                    counts['repair_empty'] += 1
                elif response['old'] not in body or response['old'] == response['new']:
                    counts['repair_invalid'] += 1
                else:
                    counts['repair_matched'] += 1
            if row['phase'] == 'review':
                counts['reviewed_facts'] += len(sent_labels)
                for item in row['result']['facts']:
                    counts['claims'] += 1
                    if item['classification'] == 'unknown':
                        counts['unknown_claims'] += 1
                    elif item['label'] not in sent_labels:
                        counts['bad_label'] += 1
                    elif item['obligation'] not in sent_ids:
                        counts['bad_id'] += 1
                    elif not item['quote'].strip() or item['quote'].strip() not in actual_requirement:
                        counts['bad_quote'] += 1
                    else:
                        counts['syntactic_claims'] += 1
        elif k == 'H0':
            assert initial is None and actual_requirement
            initial = row['contract']
            assert row['requirement_sha'] == r['req']
            for ob in initial['obligations']:
                a,b = ob['span']
                quotes.append(actual_requirement[a:b] == ob['quote'] and a<b)
            assert quotes and all(quotes)
            counts['anchored'] = len(quotes)
        elif k == 'user_message' and initial and not counts['seen_by_test']:
            counts['seen_by_test'] = int(compact(initial) in row['text'])
        elif k == 'refined':
            assert row['version'] == 1 + counts['versions']
            assert row['contract']['obligations'] == initial['obligations']
            assert row['contract']['refinements'][:len(hypoth)] == hypoth
            hypoth = row['contract']['refinements']
            counts['versions'] += 1
            attention.append(i)
        elif k == 'oh_event':
            if row['event'] == 'ObservationEvent':
                actions[row['tool']] += 1
            if row['event'] == 'AgentErrorEvent':
                counts['agent_errors'] += 1
        elif k == 'function_call':
            calls[row['tool']] += 1
        elif k == 'function_observation':
            counts['tool_feedback_error'] += int('[An error occurred during execution.]' in row['text'])
            counts['idle_poll'] += int(row['tool']=='oh_terminal' and 'No previous running command to retrieve logs from.' in row['text'])
            if row['tool']=='oh_challenge_test' and attention:
                counts['review_returned'] += int('hypothesis_version' in row['text'])
        elif k == 'native_handshake':
            assert (row['model'],row['effort']) == ('gpt-6-luna','medium')
            counts['test_handshake'] += 1
        elif k == 'usage':
            if row['role'] == 'test':
                assert counts['test_handshake']
            else:
                assert (row['model'],row['effort']) == ('gpt-6-luna','medium')
            costs[row['role']] += row['input'] + row['output'] - row['cached']
            counts['model_bills'] += 1
        elif k == 'retrieval':
            counts['graph_passes'] += 1
            counts['graph_candidates'] += len(row['blind'])
            assert all(not set(x)&{'n','phrase','via'} for x in row['blind'])
        elif k == 'located':
            loc = row['result']
            owners.update(x['symbol'] for x in loc['ownership']['entries'])
            counts['scenes'] = len(loc['scenes'])
            counts['probe_ok'] += int(loc['probe_result'].startswith('rc=0'))
            if not counts['snap_valid']:
                counts['located_before'] += 1
        elif k == 'snapshot':
            h, run = row['sha'],row['run']
            assert r['codes'][h] == row['source'] and sha(row['source']) == h
            counts['snap_valid'] += int(valid(run))
            if attention and valid(run):
                counts['post_H_new_test'] += 1
            if h == final:
                rejected=[x for x in run.get('rows',[]) if x.get('v')=='R']
                counts['visible_reject']=int(bool(rejected))
                counts['visible_reject_throw']=int(any(x.get('throws') for x in rejected))
                counts['visible_reject_bind']=int(any(x.get('bind') for x in rejected))
                counts['visible_reject_no_call']=int(any(not x.get('calls') for x in rejected))
                counts['visible_reject_n']=len(rejected)
                causes=sorted({x['raised_from'] for x in rejected if x.get('raised_from') and x['raised_from']!='AssertionError'})
                counts['wrapped_exception']=int(bool(causes))
                counts['wrapped_type_error']=int('TypeError' in causes)
                counts['exception_names']=', '.join(causes)
            if h == original:
                counts['same_symbol'] = int(run.get('entry') in owners)
                counts['traceable'] = int(bool(run.get('traceable')))
                counts['actual_calls'] = int(any(x.get('calls') for x in run.get('rows',[])))
                counts['same_case'] = int(any(x.get('calls') and checks(x) for x in run.get('rows',[])))
                counts['paths'] = len({x['path_id'] for x in run.get('rows',[]) if x.get('path_id')})
                counts['cases'] = len(run.get('rows',[]))
        elif k in ('shadow', 'shadow_retry', 'shadow_fallback'):
            trial = row['result']
            if not trial.get('stable'):
                counts['unstable'] += 1
                continue
            counts['transparent_ok'] += 1
            if trial.get('actual'):
                counts['probed'] += 1
            if trial.get('extra') and any(i >= trial['count'] for i in trial['actual']):
                counts['extra_reached'] += 1
            if 'repair' in trial['arms']:
                counts['source_replay'] += 1
                counts['repair_observed'] += int(any(arm=='repair' for _,arm in trial['changes']))
            for n,branch in trial['changes']:
                base,alt = (trial['arms'][which]['rows'][n] for which in ('live',branch))
                assert base['lines'] and alt['lines'] and base['calls'] and alt['calls']
                pair = base['v'] + alt['v']
                assert pair in ('PP','PR','RP','RR')
                counts['changed'] += 1
                counts['observed_'+pair] += 1
                if row['sha'] == original:
                    counts['T0_'+pair] += 1
                counts['extra_changed'] += int(n>=trial['count'])
        elif k == 'review':
            d = row['decision']
            if row['mode']=='repair':
                counts['review_'+row['repair']]+=1
            if row['sha'] == original:
                first_route = row['mode']
                first_rp = row['repair'] if first_route == 'repair' else ''
                counts['T0_exceptions'] = len(d['gaps']) + len(d['issues'])
            all_reviews[row['sha']] = d
            for z in d['issues'] + d['assessed']:
                assert z['quote'].strip() in actual_requirement
            counts['issues'] += len(d['issues'])
            counts['gaps'] += len(d['gaps'])
            counts['grounded'] += len(d['assessed'])
            counts['gaps_with_signal'] += sum(bool(z['signal']) for z in d['gaps'])
            counts['protected'] += len(d['locks'])
            for z in d['issues']:
                counts['issue_'+z['kind']] += 1
        elif k=='frozen' and row['name']=='T0':
            kept_versions.add(row['sha'])
        elif k in ('replay','replay_new_inputs'):
            counts['replays'] += 1
            counts['replays_ok'] += int(bool(row['result'].get('stable')))
            group='self' if row['candidate']==row['history'] else ('committed' if row['history'] in kept_versions else 'rejected')
            counts[k+'_'+group] += 1
            counts[k+'_'+group+'_stable'] += int(bool(row['result'].get('stable')))
        elif k == 'decision':
            v, n = row['decision'], row['round']
            assert row['previous'] == r['stages']['T'+str(n-1)]
            assert row['candidate'] == r['stages']['U'+str(n)]
            assert row['kept'] == r['stages']['T'+str(n)]
            assert row['kept'] == row['candidate' if v['adopt'] else 'previous']
            kept_versions.add(row['kept'])
            previous = all_reviews.get(row['previous'],{})
            counts['upon_issues'] += int(bool(previous.get('issues') or previous.get('gaps')))
            counts['adopted'] += int(v['adopt'])
            counts['regressed_evidence'] += int(bool(v['risks']))
            counts['no_benefit'] += int(not v['benefits'])
            for f,val in v['delta'].items():
                counts['proposed_'+f] += int(bool(val))
                counts['accepted_'+f] += int(bool(val) and v['adopt'])
            revision_events.append(row)
        elif k == 'stop':
            counts['stuck'] += int('STUCK' in row['status'])
            counts['reminders'] += int(bool(row['feedback']))
        elif k.endswith('_error'):
            counts[k] += 1
    assert len(revision_events) == len(rounds)
    assert counts['versions'] == r['H']
    assert sum(costs.values()) == r['usage']['net']
    assert r['stages']['T3'] == final
    counts.update(revisions=len(rounds), all_roles=int({'spec','locator','planner','challenge'} <= roles and bool(actions)),
        used_versions=len(touched), checked=len(all_reviews), retained_change=int(original!=final),
        valid_final=int(r['executable']), after_spec=int(bool(quotes)), reminders_seen=int(bool(counts['reminders'])))
    assert counts['claims'] == sum(counts[x] for x in ('unknown_claims','bad_id','bad_quote','bad_label','syntactic_claims'))
    return dict(key=key, host=r['host'], route=first_route or 'unchecked', repair=first_rp,
                snapshots=len(r['history']), steps=r['steps'], error=r['error'], **dict(counts),
                **{'cost_'+k:v for k,v in costs.items()},**{'tool_'+k:v for k,v in actions.items()},
                **{'calls_'+k:v for k,v in calls.items()})

def collect():
    shared = read(SHARED)
    assert shared['code'] == stamps()
    sealed = []
    for p in sorted(OUT.glob('*.json')):
        r = read(p)
        assert r['host'] == shared['assignment'][p.stem]
        sealed.append(one(p.stem,r))
    return sealed


def brief(rows):
    print('Sealed',len(rows), 'sum',Counter(x['route'] for x in rows))
    print({f:sum(bool(x.get(f)) for x in rows) for f in (
        'valid_final','anchored','seen_by_test','all_roles','located_before','probe_ok','same_symbol','same_case','changed',
        'source_replay','grounded','versions','H_read_challenge','post_H_new_test','replays_ok','revisions','adopted','error','stuck')})
    print('Costs', sorted({k for x in rows for k in x if k.startswith('cost_')}))



def all_groups(records):
    for label, prefix in (('正确','G'),('错误','M'),('总体','')):
        yield label, [r for r in records if r['key'].startswith(prefix)]


def groups_of_evidence(rows, specs, raw=False):
    values = []
    for name, field in specs:
        fn = field if callable(field) else lambda r: r.get(field, 0)
        values.append([name, *[sum((fn(x) if raw else bool(fn(x))) for x in block)
                              for _,block in all_groups(rows)]])
    return table(['证据','正确','错误','总体'],values)


def driver_record(path,arm,state):
    """Read completed driver records for descriptive comparisons after score lock."""
    lock=read(path)
    info=lock['metrics'][arm]
    if state=='gold' and info['gold_kind']!='passed':return None
    if state=='mutant' and not info['faith']:return None
    label=lock['locations'][arm][1]
    docs=[read(p) for p in path.parent.glob('official/*/outputs/unique/proof_results/'+label+'_gpt-6-luna/*.json')]
    g,=[x for x in docs if x['target_state']==state]
    assert g['kind']==info[state+'_kind']
    marker='__FACTORY_ORACLE_DRIVER_RESULT__'
    for line in reversed((g.get('proof_output') or '').splitlines()):
        if line.startswith(marker):
            try:data=json.loads(line[len(marker):])
            except ValueError:return None
            if not isinstance(data,dict) or data.get('cases_truncated_by_budget'):return None
            return data
    return None


def official_case_counts(path,arm):
    """Compare counts only where neither suite stops early on the gold run."""
    n=(driver_record(path,arm,'gold') or {}).get('cases_seen')
    return n if type(n) is int and n>=0 else None


def imported_target(text):
    """Conservative static name. Do not guess dynamic dispatch or resolve re-exports."""
    import ast
    try: module=ast.parse(text)
    except SyntaxError:return ''
    names={}
    def resolve(v):
        if isinstance(v,ast.Name):
            return names.get(v.id,'')
        if isinstance(v,ast.Attribute):
            src=resolve(v.value)
            if src:return src+'.'+v.attr
        return ''
    for n in module.body:
        if isinstance(n,ast.ImportFrom) and n.module and not n.level:
            for a in n.names:
                if a.name!='*':names[a.asname or a.name]=n.module+'.'+a.name
        elif isinstance(n,ast.Import):
            for a in n.names:
                left=a.name.split('.')[0]
                names[a.asname or left]=a.name if a.asname else left
        elif isinstance(n,(ast.Assign,ast.AnnAssign)):
            ref=resolve(n.value)
            for lhs in n.targets if isinstance(n,ast.Assign) else [n.target]:
                if isinstance(lhs,ast.Name):names[lhs.id]=ref
        elif isinstance(n,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)):
            names[n.name]=''
    return names.get('target','')


def exposure(rows):
    item = ['## 实际执行了多少个用例','',
        '只比较双方 Gold 都通过、有驱动计数且未被预算截断的槽位。这样可以减少首个失败就停止对用例计数的影响。下表按各阶段重新配对，比较 SDK 与本次实际用例数的中位数。最后三列按槽位计数。','']
    details=[]
    for side,block in all_groups(rows):
        for stage in ('T0','final'):
            keys=('SDK_gold_cases',stage+'_gold_cases')
            pairs=[(x[keys[0]],x[keys[1]]) for x in block if all(x[k] is not None for k in keys)]
            if pairs:
                details.append([side,stage,len(pairs),*[median(vals) for vals in zip(*pairs)],
                            sum(a>b for a,b in pairs),sum(a==b for a,b in pairs),sum(a<b for a,b in pairs)])
    item+=table(['源码','本次阶段','同题可比','SDK 用例','本次用例','本次较少','相等','本次较多'],details)
    item+=['该子集按双方结果筛选，只用于描述执行行为。用例多不等于能区分目标缺陷，不能由此推断增加固定数量的用例就能得分。','']
    item+=['## 在静态入口相同的情况下，差距还有多大','',
           '逐份解析顶层导入与 target 赋值，只把模块和属性路径完全相同的两稿归为同名。不同路径可能重导出同一对象，动态入口也可能无法解析。这里只描述选择是否一致，不能替代入口正确率或实际覆盖率。','']
    targets=[]
    for side,block in all_groups(rows):
        for stage in ('T0','final'):
            def both(x):return bool(x['SDK_target_import'] and x[stage+'_target_import'])
            same=[x for x in block if both(x) and x['SDK_target_import']==x[stage+'_target_import']]
            lost=[x for x in same if x['SDK_faith'] and not x[stage+'_faith']]
            targets.append([side,stage,sum(both(x) for x in block),len(same),sum(x['SDK_faith'] for x in same),
                            sum(x[stage+'_faith'] for x in same),len(lost),sum(x['first_cause' if stage=='T0' else 'final_cause']=='miss' for x in lost)])
    item+=table(['源码','本次阶段','均能解析','同名','同名中 SDK 得分','同名中本次得分','同名中 SDK 独得','独得中本次纯漏检'],targets)
    ds=[]
    for side,block in all_groups(rows):
        group=[x for x in block if x['SDK_faith'] and x['final_cause']=='miss']
        comparable=[x for x in group if x['SDK_trigger_ordinal'] and x['final_gold_cases'] is not None and x['SDK_gold_cases'] is not None]
        later=[x for x in comparable if x['SDK_trigger_ordinal']>x['final_gold_cases']]
        ds.append([side,len(group),len(comparable),len(later),
                 sum(bool(x['SDK_target_import']) and x['SDK_target_import']==x['final_target_import'] for x in later)])
    item+=['在 SDK 得分而本次终稿纯漏检的槽位中，对比 SDK 首次拒绝目标错误实现的用例序号和本次在 Gold 上实际运行的用例总数。序号从 1 开始。只纳入两边 Gold 都有完整计数且能读出 SDK 首次失败位置的槽位。','']
    item+=table(['源码','SDK 得分且本次纯漏检','计数可比','SDK 检出序号大于本次总数','其中静态入口同名'],ds)
    item+=['两套测试没有共享输入顺序。序号比较仅反映执行范围，不能说明多加一个用例就能补检。','']
    return item



def generation_features(row,submitted):
    """Descriptive matched comparison, never read baseline code during generation."""
    import ast
    from report import NATIVE
    tp = NATIVE.parent/row['A_path']
    sdk = read(tp.parent.parent/'lock.json')
    assert sdk['sha256'] == sha(sdk['code']) == row['A_sha']
    usage = read(tp.parent/'usage.json')
    assert int(row['A_net'])==usage['inputTokens']+usage['outputTokens']-usage['cachedInputTokens']
    nr = 0
    for line in tp.open():
        x = json.loads(line)
        nr += int(x['method']=='item/completed' and x['data'].get('item',{}).get('type')=='commandExecution')
    res = {'sdk_terminal':nr,'sdk_net':int(row['A_net']),'sdk_total':usage['totalTokens'],
           'own_net':submitted['usage']['net'],'own_total':submitted['usage']['total']}
    res['SDK_gold_cases'] = official_case_counts(NATIVE.parent/row['A_grade'],'sdk')
    trig=(driver_record(NATIVE.parent/row['A_grade'],'sdk','mutant') or {}).get('first_failure_index')
    res['SDK_trigger_ordinal']=trig+1 if type(trig) is int and trig>=0 else None
    for key in ('T0','final'):
        res[key+'_gold_cases'] = official_case_counts(ROOT/'scores'/row['case']/'lock.json',key)
    for stage in ('SDK','T0','final'):
        text = sdk['code'] if stage=='SDK' else submitted['codes'][submitted['stages'][stage]]
        res[stage+'_target_import']=imported_target(text)
        res[stage+'_chars'] = len(text)
        try:
            tree=ast.parse(text)
        except SyntaxError:
            res[stage+'_test_parseable']=0
            continue
        res[stage+'_test_parseable']=int(bool(text))
        res[stage+'_yield_sites']=sum(isinstance(n,(ast.Yield,ast.YieldFrom)) for n in ast.walk(tree))
        res[stage+'_assert_sites']=sum(
            isinstance(n,(ast.Assert,ast.Raise)) or (isinstance(n,ast.Call)
            and getattr(n.func,'attr',getattr(n.func,'id','')).lower().startswith(('assert','raises','warns','fail','expect')))
            for n in ast.walk(tree))
    return res


def resources(rows):
    body = ['## 总用量与仓库操作','',
        'SDK 的启动记录和 Token 取自历史同题轨迹，测试哈希及净用量逐份复核。OpenHands 的辅助角色也计入总量。这里的总 Token 包含缓存命中，净 Token 扣除缓存，不代表结算金额。','']
    usage = []
    for title,block in all_groups(rows):
        avg=lambda f:sum(x.get(f,0) for x in block)/len(block)
        usage.append([title, f"{avg('sdk_total'):,.0f}", f"{avg('own_total'):,.0f}", f"{avg('sdk_net'):,.0f}",
                      f"{avg('own_net'):,.0f}",f"{avg('own_net')/avg('sdk_net'):.2f}×",
                      f"{avg('sdk_terminal'):.1f}",f"{avg('tool_terminal'):.1f}",f"{avg('idle_poll'):.1f}",
                      f"{avg('tool_file_editor'):.1f}"])
    body+=table(['源码','SDK 总量','本次总量','SDK 净量','本次净量','净量倍数','SDK 命令','本次终端','其中无任务查询','本次编辑器'],usage)
    body+=['上表各项均为每份均值。SDK 统计 commandExecution，OpenHands 还可以单独用编辑器、图检索和执行探针，操作次数不直接等价。','']
    shape = []
    for title,block in all_groups(rows):
        for stage in ('SDK','T0','final'):
            valid_items=[x for x in block if x[stage+'_test_parseable']]
            stats=[median(x[stage+f] for x in valid_items) for f in ('_chars','_yield_sites','_assert_sites')]
            shape.append([title,stage,len(valid_items),*stats])
    body+=exposure(rows)
    body+=['## 生成物的静态形态','',
        '下表给出非空、可解析测试的中位数。静态检查位置包括 assert、raise 和常见断言调用。循环和辅助函数会改变实际执行次数，代码长度和位置数不能当作质量指标。','']
    body+=table(['源码','阶段','可解析','字符数','产出用例的语句数','静态检查位置数'],shape)
    return body


def publish(rows):
    assert len(rows) == 200 and read(ROOT/'integrity.json')['slots'] == 200
    archive = read(FINAL)
    scored = {r['key']:r for r in csvrows(ROOT/'cases.csv')}
    stages = list(csvrows(ROOT/'stage_scores.csv'))
    assert len(stages) == sum(len(z) for z in archive.values())
    assert set(scored)==set(archive)=={r['key'] for r in rows}
    changes = []
    prior = history()
    for rec in rows:
        key = rec['key']
        sealed = read(OUT/(key+'.json'))
        rec.update(generation_features(prior[key],sealed))
        assert {a:sha(c) for a,c in snapshot_arms(sealed).items()} == archive[key]
        metrics = read(ROOT/'scores'/key/'lock.json')['metrics']
        for name in ('SDK', 'T0','final'):
            a = name+'_faith'
            rec[a] = int(scored[key][a])
            if name!='SDK':
                assert rec[a] == metrics[name]['faith']
        rec['gain'] = rec['final_faith'] - rec['T0_faith']
        rec['vs_SDK'] = rec['final_faith'] - rec['SDK_faith']
        rec['reachable_upper'] = max(m['faith'] for m in metrics.values())
        rec['proposal_upper'] = max(m['faith'] for a,m in metrics.items() if a.startswith(('T','U')))
        rec['official_good_stages'] = ','.join(a for a,m in metrics.items() if m['faith'])
        rec['final_cause'] = outcome(metrics['final'])
        rec['first_cause'] = outcome(metrics['T0'])
        rec['journal'] = 'journals/'+key+'/trace.jsonl'
        rec['official'] = 'scores/'+key+'/lock.json'
        assert rec['gain'] == 0 or rec['retained_change']
        assert rec['final_faith'] <= rec['proposal_upper'] <= rec['reachable_upper']
        for step in sealed['rounds']:
            rd = step['round']
            a,b,c = 'T'+str(rd-1),'U'+str(rd),'T'+str(rd)
            old,new,keep = [int(metrics[name]['faith']) for name in (a,b,c)]
            choice = step['decision']
            assert keep == (new if choice['adopt'] else old)
            if not choice['adopt']:
                channel = '退回 · 有风险' if choice['risks'] else '退回 · 未见增量'
            elif any(z.startswith('corrected ') for z in choice['benefits']):
                channel = '采纳 · 原见证回放改正'
            elif any(z in ('grounded visible violation','reachable responsible entry','new exercised contrast') for z in choice['benefits']):
                channel = '采纳 · 新路径、对照或可见违规'
            else:
                channel = '采纳 · 仅评审问题消失'
            changes.append(dict(key=key,round=rd,H_at_decision=step['H'],old=old,candidate=new,kept=keep,
                reason_group=channel,
                accepted=int(choice['adopt']),net=keep-old,missed=int(new>keep),protected=int(new<keep),
                risk=' | '.join(choice['risks']),benefit=' | '.join(choice['benefits']),
                unknown=' | '.join(choice['unknown']),**{f:bool(v) for f,v in choice['delta'].items()},
                previous_sha=step['previous'],candidate_sha=step['candidate'],kept_sha=step['kept']))
    colset = dict.fromkeys(k for row in rows for k in row)
    write_csv('mechanisms.csv', [{k:r.get(k,0) for k in colset} for r in rows])
    write_csv('decisions.csv', changes)
    doc = ['# 单轨迹实验的机制核查','',
        '**主结果以 [官方评分](RESULTS.md) 的终稿为准。** 本页只用封存后的轨迹和原有评分做诊断，全程没有再生成或改选测试。每条需求各有 G、M 两次独立生成。下文正确和错误均指所见源码。','',
        '[逐份机制明细](mechanisms.csv) · [逐次修订与退回原因](decisions.csv) · [阶段评分](stage_scores.csv) · [执行凭证核验](integrity.json)','',
        '## 一条轨迹里真正做了哪些工作','',
        '以下按槽位去重。光有角色回复，不能证明该角色改变了测试。','']
    doc += groups_of_evidence(rows, [
        ('五个角色均有输出或动作','all_roles'),
        ('Spec 的初始条款均有准确原文位置','anchored'),
        ('Test 主会话收到完整初始契约','seen_by_test'),
        ('OpenHands 发起持久终端调用','tool_terminal'),
        ('OpenHands 使用局部编辑器','tool_file_editor'),
        ('OpenHands 使用任务清单','tool_task_tracker'),
        ('OpenHands 调用定位工具','tool_locate_and_probe'),
        ('在首份可执行稿前完成责任分析','located_before'),
        ('Planner 的探针至少一次正常退出','probe_ok'),
        ('首稿目标的限定名与已提议入口之一完全相同','same_symbol'),
        ('首稿至少一例同时记录目标调用与检查','same_case'),
        ('OpenHands 调用挑战工具','tool_challenge_test'),
        ('挑战回放有稳定对照且实际触发目标与检查','probed'),
        ('回放记录了返回、状态或判断差异','changed'),
        ('差异出现于额外构造的输入','extra_changed'),
        ('至少一份临时源码修复在稳定对照下运行','source_replay'),
        ('源码修复的回放记录到差异','repair_observed'),
        ('Spec 至少判定一条有原文依据的有效观察','grounded'),
        ('Spec 判定的缺口能绑定到观察签名','gaps_with_signal'),
        ('产生需求理解更新','versions'),
        ('更新进入后续 Challenge 请求','H_read_challenge'),
        ('更新后实际出现新的可执行完整稿','post_H_new_test'),
        ('在此前保留稿的旧见证上完成稳定回放','replay_committed_stable'),
        ('有正式修订候选','revisions'),
        ('至少一次采纳','adopted'),
        ('终稿与首稿哈希不同','retained_change'),
        ('主会话曾触发 OpenHands 停滞检测','stuck'),
        ('主会话曾查询不存在的后台命令','idle_poll')])
    doc += ['限定名相同仅表示提议与选择一致。探针正常退出不能证明构造了所需前提。差异可能来自模拟行为，Spec 的判断也可能出错。后续请求收到更新只能证明信息传递。前置 Spec、定位和规划已经进入首稿，单轨迹无法估计移除任一组件的因果效应。','',
        '## 首稿进入哪条验证路径','',
        '按首稿首次成功完成评审时的分支分组。救回和退步均相对同一份首稿。该表不使用隐藏分数分流。','']
    branch = []
    for side, block in all_groups(rows):
        for label, pred in (
            ('全通过后查漏检',lambda x:x['route']=='challenge'),
            ('拒绝后修复转通过',lambda x:x['repair']=='R/P'),
            ('拒绝后修复仍拒绝',lambda x:x['repair']=='R/R'),
            ('拒绝后未取得可判定的修复',lambda x:x['route']=='repair' and x['repair'] not in ('R/P','R/R')),
            ('未完成首稿评审',lambda x:x['route']=='unchecked')):
            sub=[x for x in block if pred(x)]
            branch.append([side,label,len(sub),sum(x['T0_faith'] for x in sub),sum(bool(x['revisions']) for x in sub),
                   sum(x['proposal_upper'] for x in sub),sum(x['final_faith'] for x in sub),
                   sum(x['gain']>0 for x in sub),sum(x['gain']<0 for x in sub)])
    doc += table(['源码','分支','份数','首稿得分','有候选','正式候选并集','终稿得分','救回','退步'],branch)
    doc += ['正式候选并集包括 T0 和实际进入 U 的版本。主表中的全部历史上界还包括没有进入正式修订的完整文件。它们都只能事后计算。','',
            '## 哪一步消耗了验证机会','',
            '本表按事件或条目累加，同一条轨迹可多次出现。修复请求若缺少行为依据，Challenge 可以不提补丁。','']
    doc += groups_of_evidence(rows, [
        ('旧输入回放 · 此前保留稿','replay_committed'),
        ('旧输入回放 · 候选自身','replay_self'),
        ('旧输入回放 · 退回稿','replay_rejected'),
        ('新输入复核 · 此前保留稿','replay_new_inputs_committed'),
        ('新输入复核 · 候选自身','replay_new_inputs_self'),
        ('新输入复核 · 退回稿','replay_new_inputs_rejected'),
        ('Challenge 给出修复分支回复','repair_responses'),
        ('轨迹内第一次修复请求','first_repair_requested'),
        ('首次修复请求包含目标实现体','first_repair_body'),
        ('首次回复提出非空替换原文','first_repair_offered'),
        ('同轨迹内后续修复请求','later_repair_requested'),
        ('后续修复请求包含目标实现体','later_repair_body'),
        ('后续回复提出非空替换原文','later_repair_offered'),
        ('未给出源码替换','repair_empty'),
        ('替换无法匹配原文或没有变化','repair_invalid'),
        ('替换与可见源码匹配且有变化','repair_matched'),
        ('修复后原始用例转为通过 R/P','review_R/P'),
        ('修复后原始用例仍有拒绝 R/R','review_R/R'),
        ('未得到可判定的修复结果','review_unverified'),
        ('Spec 收到的匿名观察','reviewed_facts'),
        ('Spec 返回的判断条目','claims'),
        ('主动标记为未知','unknown_claims'),
        ('有明确分类但标签不在本批观察中','bad_label'),
        ('标签匹配但义务编号不精确','bad_id'),
        ('标签和编号匹配但引文无效','bad_quote'),
        ('通过标签、编号及原文核验','syntactic_claims'),
        ('经执行条件筛选和标签去重的判定','grounded'),
        ('有观察签名的分歧','gaps_with_signal')],True)
    doc += ['第一次修复请求可能来自 T0，也可能来自较晚才出现拒绝的候选。第一次与后续请求所处的场景不同，不能据此断言无条件多请求一次就能带来收益。R/P 和 R/R 只是两个版本上的执行记录，不证明修复或拒绝一定正确。','',
            '一个观察可能对应多个判断。Spec 有时把多个义务或对义务的解释写进单值字段。表中不匹配项按首次失败的条件计数。不能把被过滤的条目直接算作本可救回的测试。','',
            '## 修订与选择','']
    decisions=[]
    for side,block in all_groups(changes):
        for n in (1,2,3):
            sub=[x for x in block if x['round']==n]
            decisions.append([side,n,len(sub),sum(x['accepted'] for x in sub),
                           sum(x['candidate']>x['old'] for x in sub),sum(x['net']>0 for x in sub),
                           sum(x['missed'] for x in sub),sum(x['protected'] for x in sub),sum(x['net']<0 for x in sub)])
    doc += table(['源码','轮次','提议','采纳','可挽回','实际救回','错过好稿','挡住退步','实际退步'],decisions)
    doc += ['每次修订均与当时的保留稿比较。同一槽位可跨轮重复出现。','',
            '## 哪类采纳依据带来了得分变化','',
            '每个候选只计一次。若有多项依据，先取相同见证的回放改正，再取新对照、路径或可见违规，最后取仅有评审问题消失。后两列比较候选本身与当时保留稿，包含被退回的候选。','']
    reasons=[]
    for side,block in all_groups(changes):
        for channel in sorted({x['reason_group'] for x in changes}):
            sub=[x for x in block if x['reason_group']==channel]
            reasons.append([side,channel,len(sub),sum(x['candidate']>x['old'] for x in sub),sum(x['candidate']<x['old'] for x in sub)])
    doc += table(['源码','决定依据','提议次数','候选提升','候选退步'],reasons)
    doc += ['## 从初稿到终稿的得失','',
            '下表按槽位去重。','']
    misses = []
    for side,block in all_groups(rows):
        for label,fn in (
            ('初稿已经得分且终稿保留', lambda r:r['final_faith'] and r['T0_faith']),
            ('初稿未得分，终稿救回', lambda r:r['gain']>0),
            ('初稿得分，终稿退步', lambda r:r['gain']<0),
            ('起终均失分，正式候选曾得分',lambda r:not r['T0_faith'] and not r['final_faith'] and r['proposal_upper']),
            ('只有中途存档曾得分',lambda r:r['reachable_upper'] and not r['proposal_upper']),
            ('所有存档均未得分',lambda r:not r['reachable_upper'])):
            keys = [x['key'] for x in block if fn(x)]
            misses.append([side,label,len(keys),'、'.join(keys) if side!='总体' and len(keys)<=14 else '见逐份明细'])
    doc += table(['源码','相对初稿的结果','份数','槽位'],misses)
    doc += ['## 与原生 SDK 的同题差异','']
    diff=[]
    for side,block in all_groups(rows):
        for name,sel in (('SDK 失分而本次得分',lambda r:r['vs_SDK']>0),
                         ('SDK 得分而本次失分',lambda r:r['vs_SDK']<0),
                         ('两者均得分',lambda r:r['SDK_faith'] and r['final_faith']),
                         ('两者均失分',lambda r:not r['SDK_faith'] and not r['final_faith'])):
            sub = [r for r in block if sel(r)]
            diff.append([side,name,len(sub),'、'.join(x['key'] for x in sub) if side!='总体' and ('而' in name) and sub else '—'])
    doc += table(['源码','结果','份数','不一致槽位'],diff)
    uncovered=[]
    for side,block in all_groups(rows):
        losses=[r for r in block if r['vs_SDK']<0]
        uncovered.append([side,len(losses),sum(not r['reachable_upper'] for r in losses),
                          sum(r['reachable_upper'] for r in losses),sum(r['T0_faith'] for r in losses),
                          sum(r['reachable_upper'] for r in block),sum(r['SDK_faith'] for r in block)])
    doc += ['若 SDK 得分且本次终稿失分，可进一步区分候选从未命中和已有候选未被保留。初稿退步是有稿未保留的子集。','']
    doc += table(['源码','SDK 独得','无得分稿','有稿未保留','其中初稿得分','全部存档上界','SDK 得分'],uncovered)
    doc += ['## 官方失分的互斥拆分','',
            '按缺交、损坏、同时漏检和误拒、纯漏检、检出但误拒的顺序划分。表中失分不代表单一根因。','']
    groups=[]
    for side,block in all_groups(rows):
        for start in ('SDK','T0','final'):
            ct = Counter(outcome({field:int(scored[x['key']][start+'_'+field]) for field in
                                  ('faith','detect','gold','cross','broken','missing')}) for x in block)
            groups.append([side,start,ct['faith'],ct['miss'],ct['reject'],ct['both'],ct['broken'],ct['missing'],ct['other']])
    doc += table(['源码','阶段','得分','纯漏检','检出但误拒','漏检且误拒','损坏','缺交','其他'],groups)
    doc += ['## 可见拒绝发生时，探针还记录到了什么','',
            '只看终稿本地快照中至少有一个拒绝用例的槽位。按事后官方结果分组，比较在同一条拒绝用例上出现的信号。每列按槽位计数，后面各列可以重叠。','']
    friction=[]
    for title,block in all_groups(rows):
        for status,match in (('误拒 Gold',lambda x:int(scored[x['key']]['final_gold'])),
                             ('Faith 得分',lambda x:x['final_faith']),
                             ('其他',lambda x:not x['final_faith'] and not int(scored[x['key']]['final_gold']))):
            sub=[x for x in block if x.get('visible_reject') and match(x)]
            friction.append([title,status,len(sub),*[sum(x.get(k,0) for x in sub) for k in
                           ('visible_reject_throw','wrapped_exception','wrapped_type_error','visible_reject_bind','visible_reject_no_call')]])
    doc+=table(['源码','官方结果','可见拒绝','目标内异常事件','断言有前序异常','其中 TypeError','参数绑定告警','未跟踪到目标调用'],friction)
    doc+=['前序异常取自生成时拒绝用例的 AssertionError 异常链，排除前序同为 AssertionError 的情况。该记录与官方评分分开，尤其在 M 侧不能假定两边拒绝原因完全相同。目标内异常也可能被内部捕获，或是需求本身规定的正确行为。运行时包装、动态派发和非 Python 函数会影响调用追踪。信号只能用来安排调查顺序，无法据此确定对错。对应轨迹见 [可复核案例](CASES.md)。','']
    doc += ['## 五个角色的成本','',
            '每份平均净 Token 包含没有进入该角色的槽位。输入减缓存再加输出。主会话与专用角色调用分开记账。','']
    roles = ('test','spec','locator','planner','challenge')
    costs=[]
    for side,block in all_groups(rows):
        count = len(block)
        bins = [sum(x.get('cost_'+role,0) for x in block) for role in roles]
        assert sum(bins) == sum(int(scored[x['key']]['net']) for x in block)
        costs.append([side,*[f'{x/count:,.0f}' for x in bins],f'{sum(bins)/count:,.0f}',
                        f"{median(int(scored[x['key']]['net']) for x in block):,.0f}"])
    doc += table(['源码','Test','Spec','Locator','Planner','Challenge','本次合计均值','本次合计中位数'],costs)
    doc += resources(rows)
    doc += ['[返回全量结果](RESULTS.md) · [单次实验边界](PLAN.md)','']
    (ROOT/'ANALYSIS.md').write_text('\n'.join(doc),encoding='utf-8')


def outcome(record):
    if record['faith']:return 'faith'
    if record['missing']:return 'missing'
    if record['broken']:return 'broken'
    if not record['detect']:
        return 'both' if record['gold'] or record['cross'] else 'miss'
    if record['gold'] or record['cross']:return 'reject'
    return 'other'


if __name__ == '__main__':
    items = collect()
    brief(items)
    if '--progress' not in sys.argv:
        publish(items)
