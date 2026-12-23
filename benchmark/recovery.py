import ast
import csv
import hashlib
import json
from functools import lru_cache
from pathlib import Path
import re
import numpy as np

REFERENCES = {x["key"]: {"expression": x["reference"]} for x in
              json.loads((Path(__file__).resolve().parents[1]/"bank"/"catalog.json").read_text())}
VARIABLE = re.compile(r'x[0-9]+\Z')
FUNCTIONS = dict(sin=np.sin, cos=np.cos, exp=np.exp, log=np.log, sqrt=np.sqrt,
                 abs=np.abs, Abs=np.abs, pi=np.pi)


FUNCTIONS.update(tan=np.tan, tanh=np.tanh, cot=lambda x:np.cos(x)/np.sin(x))
def parse(text):
    tree = ast.parse(text.replace('^', '**'), mode='eval')
    variables = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            continue
        if isinstance(node, ast.Name) and VARIABLE.fullmatch(node.id):
            variables.add(node.id)
            continue
        if isinstance(node, ast.Name) and node.id in FUNCTIONS:
            continue
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCTIONS and len(node.args) == 1 and not node.keywords:
            continue
        if isinstance(node, (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Load, ast.Add,
                             ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.UAdd, ast.USub)):
            continue
        raise ValueError(f'Unsupported syntax: {type(node).__name__}')
    return tree, variables


RELATIVE_TOLERANCE = 0.01
NEAR_ZERO_FLOOR = 1e-4
PROBES_PER_DESIGN = 1024
COMPILED_GLOBALS = {'__builtins__': {}, **FUNCTIONS, '_expm1':np.expm1, '_log1p':np.log1p}
def is_one(node):
    return isinstance(node, ast.Constant) and node.value == 1


def call(name, argument):
    return ast.Call(func=ast.Name(id=name,ctx=ast.Load()),args=[argument],keywords=[])


class StableArithmetic(ast.NodeTransformer):
    """Use stable real-valued identities for the same formula on both sides."""

    def visit_BinOp(self,node):
        node = self.generic_visit(node)
        if not isinstance(node.op,ast.Sub):
            return node
        if is_one(node.left) and isinstance(node.right,ast.Call):
            fn, sign = node.right, 1
        elif is_one(node.right) and isinstance(node.left,ast.Call):
            fn, sign = node.left, -1
        else:
            return node
        if fn.func.id == 'cos':
            half = ast.BinOp(left=fn.args[0],op=ast.Div(),right=ast.Constant(2))
            square = ast.BinOp(left=call('sin',half),op=ast.Pow(),right=ast.Constant(2))
            return ast.BinOp(left=ast.Constant(2*sign),op=ast.Mult(),right=square)
        if fn.func.id == 'exp':
            stable = call('_expm1',fn.args[0])
            return stable if sign == -1 else ast.UnaryOp(op=ast.USub(),operand=stable)
        return node

    def visit_Call(self,node):
        node = self.generic_visit(node)
        arg = node.args[0]
        if node.func.id == 'log' and isinstance(arg,ast.BinOp) and isinstance(arg.op,ast.Add):
            if is_one(arg.left):
                return call('_log1p',arg.right)
            if is_one(arg.right):
                return call('_log1p',arg.left)
        return node


def compiled(text):
    text = re.sub(r'\bx_(?=\d+\b)', 'x', text)
    tree, _ = parse(text)
    return compile(ast.fix_missing_locations(StableArithmetic().visit(tree)), '<saved symbolic formula>', 'eval')


def values(formula, coords):
    raw = eval(formula, COMPILED_GLOBALS, coords)
    if np.iscomplexobj(raw):
        raw = np.where(np.imag(raw) == 0, np.real(raw), np.nan)
    return np.broadcast_to(np.asarray(raw, dtype=np.longdouble), next(iter(coords.values())).shape)


@lru_cache(maxsize=24)
def evaluation_data(task, source):
    prefix = Path(source)
    fields, labels, chunks, targets = [], [], [], []
    for split in ('train', 'validation', 'test'):
        with (prefix/f'{split}.csv').open() as stream:
            reader = csv.DictReader(stream)
            fields = [key for key in reader.fieldnames if key.startswith('x_')]
            block = []
            for index, row in enumerate(reader):
                block.append([row[field] for field in fields])
                targets.append(row['target'])
                labels.append(f'{split}:{index}')
            chunks.append(np.asarray(block, dtype=np.longdouble))
    train, frozen = chunks[0], np.concatenate(chunks)
    names = [f'x{key[2:]}' for key in fields]
    source_reference = REFERENCES[task]['expression']
    ref = compiled(source_reference)
    rng = np.random.default_rng(int.from_bytes(hashlib.sha256(task.encode()).digest()[:8], 'big'))
    lo, hi = train.min(axis=0), train.max(axis=0)
    lhs = np.column_stack([(rng.permutation(PROBES_PER_DESIGN)+.5)/PROBES_PER_DESIGN for _ in names])
    stratified = lo + lhs*(hi-lo)
    shuffled = np.column_stack([train[rng.integers(len(train),size=PROBES_PER_DESIGN),i]
                                for i in range(len(names))])
    matrix = np.concatenate((frozen, stratified, shuffled))
    labels.extend(f'box:{i}' for i in range(PROBES_PER_DESIGN))
    labels.extend(f'marginal:{i}' for i in range(PROBES_PER_DESIGN))
    coords = dict(zip(names, matrix.T, strict=True))
    reference = values(ref, coords)
    finite = np.isfinite(reference)
    frozen_finite = int(finite[:len(frozen)].sum())
    if not np.all(np.isfinite(matrix[:len(frozen)])) or frozen_finite != len(frozen):
        raise ValueError(f'{task}: reference or inputs are nonfinite on frozen rows ({frozen_finite}/{len(frozen)})')
    indices = np.flatnonzero(finite)
    reference = reference[indices]
    coords = {name:v[indices] for name,v in coords.items()}
    labels = [labels[int(i)] for i in indices]
    scale = np.quantile(np.abs(reference[:len(train)]), .95)
    if scale == 0:
        scale = np.max(np.abs(reference)) or np.longdouble(1)
    tolerance = np.maximum(RELATIVE_TOLERANCE*np.abs(reference), NEAR_ZERO_FLOOR*scale)
    sample = set(np.linspace(0,len(reference)-1,48,dtype=int))
    for order in (np.argsort(np.abs(reference)), *(np.argsort(v) for v in coords.values())):
        sample.update(order[np.linspace(0,len(order)-1,12,dtype=int)])
    sample = np.asarray(sorted(sample))
    target = np.asarray(targets,dtype=np.longdouble)
    target_delta = np.abs(reference[:len(frozen)]-target)/scale
    facts = dict(reference=source_reference, frozen_rows=len(frozen), valid_probe_rows=len(reference)-len(frozen),
                 undefined_probe_rows=len(matrix)-len(reference), target_scale=float(scale),
                 max_reference_vs_saved_target_scaled=float(np.max(target_delta)),
                 p95_reference_vs_saved_target_scaled=float(np.quantile(target_delta,.95)))
    return dict(coords=coords, labels=labels, ref=reference, tolerance=tolerance, sample=sample,
                sample_coords={name:v[sample] for name,v in coords.items()}, facts=facts)


def point_result(formula, data, sample_only):
    if sample_only:
        indices = data['sample']
        coords = data['sample_coords']
        ref, tol = data['ref'][indices], data['tolerance'][indices]
    else:
        coords, ref, tol = data['coords'], data['ref'], data['tolerance']
    prediction = values(formula,coords)
    error = np.abs(prediction-ref)/tol
    finite = np.isfinite(prediction)
    ratio = np.where(finite, error, np.inf)
    i = int(np.argmax(ratio))
    if ratio[i] <= 1:
        return {'verdict':'equivalent','max_error_over_tolerance':float(ratio[i])}
    point = int(indices[i]) if sample_only else i
    return dict(verdict='counterexample', reason='outside_tolerance' if finite[i] else 'nonfinite_prediction',
                point=data['labels'][point], coordinates={k:float(v[point]) for k,v in data['coords'].items()},
                prediction=float(prediction[i]) if finite[i] and abs(prediction[i]) < np.finfo(float).max else None,
                reference=float(ref[i]), allowed_absolute_error=float(tol[i]),
                max_error_over_tolerance=float(ratio[i]) if ratio[i] < np.finfo(float).max else None)


def numeric_verdict(text, data):
    try:
        formula = compiled(text)
        first = point_result(formula,data,True)
        if first['verdict'] == 'counterexample':
            return first
        return point_result(formula,data,False)
    except (TypeError, ValueError, SyntaxError, KeyError, NameError, ArithmeticError) as error:
        return dict(verdict='unresolved', reason=type(error).__name__, detail=str(error)[:240])
def protected_divide(x, y):
    return np.where(np.abs(y) > 0.001, np.divide(x, y), 1.0)


def protected_log(x):
    magnitude = np.abs(x)
    return np.where(magnitude > 0.001, np.log(magnitude), 0.0)


GP = dict(add=np.add, sub=np.subtract, mul=np.multiply, div=protected_divide,
          sin=np.sin, cos=np.cos, log=protected_log, sqrt=lambda x: np.sqrt(np.abs(x)),
          exp=np.exp)
GP_GLOBALS = {'__builtins__': {}, **GP}
GP_CALL_ARITY = {name: 2 if name in ('add', 'sub', 'mul', 'div') else 1 for name in GP}
GP_SYNTAX = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Load, ast.Add, ast.Sub,
             ast.Mult, ast.Div, ast.Pow, ast.UAdd, ast.USub)
VARIABLE = re.compile(r'x\d+\Z')
def gp_formula(expression):
    tree = ast.parse(expression, mode='eval')
    for node in ast.walk(tree):
        if isinstance(node, GP_SYNTAX):
            continue
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            continue
        if isinstance(node, ast.Name) and (node.id in GP or VARIABLE.fullmatch(node.id)):
            continue
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
            if GP_CALL_ARITY.get(node.func.id) == len(node.args):
                continue
        raise ValueError(f'Unsupported native gplearn syntax: {type(node).__name__}')
    return compile(tree, '<saved gplearn formula>', 'eval')


def judge_gp(expression, data):
    try:
        formula = gp_formula(expression)
        sample = data['sample']
        for coords, ref, tol in ((data['sample_coords'], data['ref'][sample], data['tolerance'][sample]),
                                 (data['coords'], data['ref'], data['tolerance'])):
            prediction = eval(formula, GP_GLOBALS, coords)
            error = np.abs(prediction - ref) / tol
            if not np.all(np.isfinite(error)) or np.any(error > 1):
                return dict(verdict='counterexample')
        return dict(verdict='equivalent', max_error_over_tolerance=float(np.max(error)))
    except (ArithmeticError, KeyError, NameError, RecursionError, SyntaxError, TypeError, ValueError) as error:
        return dict(verdict='unresolved', reason=type(error).__name__, detail=str(error)[:240])
