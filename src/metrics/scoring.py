"""Score normalization and T1--T6 aggregation."""
from __future__ import annotations

import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

CONFIG = json.loads(Path(__file__).with_name("scoring.json").read_text())


def mean(values):
    values = [float(v) for v in values if v is not None and math.isfinite(float(v))]
    return statistics.mean(values) if values else None


def complete_mean(values):
    values = list(values)
    return mean(values) if values and all(v is not None for v in values) else None


def geometric_mean(values, weights=None):
    """Weighted geometric mean of the present values, as mean() is; 0 if any is 0."""
    values = list(values)
    weights = [1.]*len(values) if weights is None else list(weights)
    pairs = [(float(v), w) for v, w in zip(values, weights) if v is not None and math.isfinite(float(v))]
    if not pairs:
        return None
    if min(v for v, _ in pairs) <= 0:
        return 0.
    return math.exp(sum(w*math.log(v) for v, w in pairs)/sum(w for _, w in pairs))


def complete_geometric_mean(values, weights=None):
    values = list(values)
    return geometric_mean(values, weights) if values and all(v is not None for v in values) else None


def normalize(value, rule):
    if value is None or not math.isfinite(float(value)):
        return None
    value = float(value)
    if rule['mode'] == 'unit':
        return 100*max(0., min(1., value))
    level = max(0., min(1., (value-rule['lo'])/(rule['hi']-rule['lo'])))
    return 100*(level if rule['direction'] == 1 else 1-level)


def error_score(value, bound):
    return normalize(value, {'mode':'linear', 'lo':0., 'hi':bound, 'direction':-1})


def aggregate_tree(tree, values, combine=complete_mean):
    if isinstance(tree, str):
        return values.get(tree)
    return combine(aggregate_tree(t, values, combine) for t in
                   (tree.values() if isinstance(tree, dict) else tree))


def report_leaves(report):
    leaves = {}
    for key, field in CONFIG['fields'].items():
        value = report['metrics'].get(field['metric'], {})
        for part in field['path'].split('.'):
            value = value.get(part) if isinstance(value, dict) else None
        leaves[key] = normalize(value, CONFIG['maps'][key])
    return leaves


def tier3(leaves, geometric=False):
    tree = CONFIG['trees']['T3']
    weights = [('return',.3),('qe',.4),('identity',.3)]
    if geometric:
        parts = {name: aggregate_tree(node, leaves, complete_geometric_mean) for name, node in tree.items()}
        return complete_geometric_mean([parts[n] for n,_ in weights], [w for _,w in weights]), parts
    parts = {name: aggregate_tree(node, leaves) for name, node in tree.items()}
    total = (sum(parts[name]*w for name,w in weights)
             if all(v is not None for v in parts.values()) else None)
    return total, parts


def retention(windows):
    windows = list(windows)
    if len(windows) < 2 or windows[0] is None:
        return None
    rest = [v for v in windows[1:] if v is not None]
    if not rest:
        return None
    return dict(level=mean(windows), retention=100-mean(max(0., windows[0]-v) for v in rest))


def temporal_parts(curves, control_keys):
    """Average level and retention separately, after measuring each indicator."""
    indicators = {name:retention(values) for name,values in curves.items()}

    def combine(names):
        valid = [indicators[n] for n in names if indicators[n] is not None]
        return {k:mean(v[k] for v in valid) for k in ('level','retention')} if valid else None

    indicators['depth'] = combine(['depth_short','depth_medium'])
    indicators['feature'] = combine(['reproj_short','reproj_medium'])
    return {'quality':combine(['hps','imaging','aesthetic']),
            'control':combine(control_keys),'geometry':combine(['depth','feature','scale'])}


def temporal_score(dimensions):
    parts = {k:retention(v) for k,v in dimensions.items()}
    return temporal_legacy({'parts':parts}), parts


def temporal_legacy(temporal):
    parts = (temporal or {}).get('parts') or {}
    if not all(parts.get(k) for k in ('quality','control','geometry')):
        return None
    return complete_mean(.3*parts[k]['level']+.7*parts[k]['retention']
                         for k in ('quality','control','geometry'))


def temporal_geometric(temporal):
    """Multiply level by retention per dimension, then combine geometrically."""
    parts = (temporal or {}).get('parts') or {}
    if not all(parts.get(k) for k in ('quality','control','geometry')):
        return None
    return complete_geometric_mean(parts[k]['level']*parts[k]['retention']/100
                                   for k in ('quality','control','geometry'))


def revisit_reached(report):
    """True when both C1 and C2 reach the target pose; None if control is unavailable."""
    control = report['metrics'].get('control')
    if not control or control.get('status', 'ok') != 'ok':
        return None
    nodes = control.get('raw', {}).get('important_nodes', {})
    for key in ('C1', 'C2'):
        node = nodes.get(key)
        if not node:
            return False
        rot, trans = node.get('rotation_error_deg'), node.get('translation_error_normalized')
        if rot is None or trans is None or not (0 <= rot <= 10 and 0 <= trans <= .2):
            return False
    return True


def render_mode(report):
    reconstruction = report['metrics'].get('da3_reconstruction')
    if reconstruction and reconstruction.get('status', 'ok') == 'ok':
        return reconstruction.get('provenance', {}).get('render_intrinsics') or 'unknown'


def tail_quality(items, alpha=0.10):
    """Lowest-alpha 5 s window visual quality (CVaR), equal weight per case."""
    case_windows = []
    for report in items:
        temporal = report.get('supporting', {}).get('temporal')
        curves = temporal.get('curves', {}) if temporal else {}
        triples = zip(curves.get('imaging', ()), curves.get('hps', ()), curves.get('aesthetic', ()))
        scores = [v for triple in triples if (v := complete_geometric_mean(triple)) is not None]
        if scores:
            case_windows.append(scores)
    if not case_windows:
        return None
    pairs = sorted((v, 1.0 / (len(case_windows) * len(ws))) for ws in case_windows for v in ws)
    acc_w, acc_v = 0.0, 0.0
    for value, weight in pairs:
        if acc_w >= alpha:
            break
        take = min(weight, alpha - acc_w)
        acc_v += value * take
        acc_w += take
    return acc_v / alpha


def aggregate_reports(reports, output):
    """Normalize each case leaf before model means; missing leaves stay missing.

    Primary scores use v1.1. Legacy columns use arithmetic aggregation on
    the same measurements; re-aggregation does not change rendering intrinsics.
    """
    by_model = defaultdict(list)
    for report in reports:
        by_model[report['model']].append(report)
    modes = set()
    rows, components = [], []
    for model, items in sorted(by_model.items()):
        groups = {r.get('group', 'world') for r in items}
        profiles = {r.get('control_profile', 'pose_and_action') for r in items}
        if len(groups) != 1 or len(profiles) != 1:
            raise ValueError('model group/control profile differs between cases: '+model)
        model_modes = {render_mode(r) for r in items} - {None}
        modes.update(model_modes)
        if len(modes) > 1:
            raise ValueError('cannot rank mixed T5 rendering intrinsics: '+str(sorted(modes)))
        values = [report_leaves(r) for r in items]
        leaves = {k:mean(v.get(k) for v in values) for k in CONFIG['maps']}
        t3, t3_parts = tier3(leaves)
        tree = CONFIG['trees']['T4']
        direct, g_direct = [], []
        for r, v in zip(items, values):
            raw = r['metrics'].get('completion_revisit', {}).get('raw', {}).get('direct', {})
            branch_values, g_scores, g_counts = [], [], []
            for branch in ('same_pose','different_pose'):
                n = raw.get(branch, {}).get('expected_pair_count', 0)
                score = aggregate_tree(tree[branch], v)
                if n and score is not None:
                    branch_values.extend([score]*n)
                g_score = aggregate_tree(tree[branch], v, complete_geometric_mean)
                if n and g_score is not None:
                    g_scores.append(g_score)
                    g_counts.append(n)
            direct.append(mean(branch_values))
            g_direct.append(geometric_mean(g_scores, g_counts))
        geom = aggregate_tree(tree['geometry'], leaves)
        extra = [r.get('supporting', {}) for r in items]
        t1_parts = {k:mean(r.get('control', {}).get(k) for r in extra)
                    for k in ('translation','rotation','move','turn')}
        selected = ('move','turn') if next(iter(profiles)) == 'action_only' else tuple(t1_parts)
        t1 = mean(t1_parts[k] for k in selected)
        t2_parts = {k:mean(r.get('quality', {}).get(k) for r in extra)
                    for k in ('aesthetic','imaging','flicker','smoothness','hps')}
        t2 = complete_mean(t2_parts.values())
        t6_horizons = {h:mean(temporal_legacy(r.get('temporal')) for r in extra
                            if r.get('horizon') == h) for h in ('short','long')}
        t6 = (.3*t6_horizons['short']+.7*t6_horizons['long']
              if all(v is not None for v in t6_horizons.values()) else None)
        tiers = {'T1':t1,'T2':t2,'T3':t3,'T4':complete_mean([mean(direct),geom]),
                 'T5':aggregate_tree(CONFIG['trees']['T5'],leaves),'T6':t6}
        overall = sum(tiers[k]*w for k,w in CONFIG['overall_weights'].items()) if all(
            v is not None for v in tiers.values()) else None
        g_t3, g_t3_parts = tier3(leaves, geometric=True)
        g_geom = aggregate_tree(tree['geometry'], leaves, complete_geometric_mean)
        g_t6_horizons = {h:mean(temporal_geometric(r.get('temporal')) for r in extra
                              if r.get('horizon') == h) for h in ('short','long')}
        t6_case_parts = [(r.get('horizon'), (r.get('temporal') or {}).get('parts') or {}) for r in extra]
        t6_parts = {}
        for dim in ('quality','control','geometry'):
            t6_parts[dim] = {}
            for stat in ('level','retention'):
                hs = {h:mean(p[dim].get(stat) for hor,p in t6_case_parts if hor == h and p.get(dim))
                      for h in ('short','long')}
                t6_parts[dim][stat] = (.3*hs['short']+.7*hs['long']
                                       if all(v is not None for v in hs.values()) else None)
        g_tiers = {'T1':geometric_mean(t1_parts[k] for k in selected),
                   'T2':complete_geometric_mean(t2_parts.values()), 'T3':g_t3,
                   'T4':complete_geometric_mean([mean(g_direct),g_geom]),
                   'T5':aggregate_tree(CONFIG['trees']['T5'],leaves,complete_geometric_mean),
                   'T6':(.3*g_t6_horizons['short']+.7*g_t6_horizons['long']
                         if all(v is not None for v in g_t6_horizons.values()) else None)}
        weights = CONFIG['overall_weights']
        g_tiers['Overall'] = complete_geometric_mean([g_tiers[k] for k in weights], list(weights.values()))
        tiers['Overall'] = overall
        reach = [hit for r in items if (hit := revisit_reached(r)) is not None]
        rows.append(dict(model=model,group=next(iter(groups)),cases=len(items),**g_tiers,
                         RevisitReach=100*sum(reach)/len(reach) if reach else None,
                         reach_cases=len(reach),TailQuality=tail_quality(items),
                         render_intrinsics=next(iter(model_modes), None),
                         **{k+'_legacy':v for k,v in tiers.items()}))
        primary = dict(input_preservation=g_t3_parts, temporal={**g_t6_horizons, 'parts':t6_parts},
                       generated_persistence={'direct':mean(g_direct),'geometry':g_geom})
        components.append(dict(model=model,control=t1_parts,quality=t2_parts,**primary,
                               normalized_leaves=leaves,geometric=primary,
                               legacy=dict(input_preservation=t3_parts,
                                           generated_persistence={'direct':mean(direct),'geometry':geom},
                                           temporal=t6_horizons),
                               valid_leaf_counts={k:sum(v.get(k) is not None for v in values) for k in leaves}))
    for r in rows:
        for key in (*CONFIG['overall_weights'],'Overall'):
            for column in (key, key+'_legacy'):
                peers = [p[column] for p in rows if p['group'] == r['group'] and p[column] is not None]
                r[column+'_rank'] = 1+sum(v > r[column] for v in peers) if r[column] is not None else None
            r[key+'_geo'], r[key+'_geo_rank'] = r[key], r[key+'_rank']
    rows.sort(key=lambda r:(r['group'], -(r['Overall'] if r['Overall'] is not None else -1), r['model']))
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    (output/'scores.json').write_text(json.dumps({'rows':rows,'components':components,
        'protocol':CONFIG['version']},indent=2,allow_nan=False)+'\n')
    if rows:
        with (output/'scores.csv').open('w',newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    return rows
