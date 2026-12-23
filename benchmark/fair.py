"""Frozen common-compute protocol and train-only numerical coordinate system."""
import hashlib
import json
import re
from pathlib import Path

import numpy as np

PROTOCOL = Path(__file__).with_name("settings.json")


def protocol(request=None):
    raw = PROTOCOL.read_bytes()
    if request and request["comparison_protocol_sha256"] != hashlib.sha256(raw).hexdigest():
        raise ValueError("Settings changed after the request was made")
    return {"methods": json.loads(raw)}


def enabled(request):
    return request.get('comparison_protocol') == 'common-cpu-train-scale-v2'


class TrainScale:
    """Positive multiplicative factors; no offsets, test inputs or clean targets."""
    def __init__(self, X, y, units=()):
        if units and len(units) != X.shape[1]:
            raise ValueError('Units must align with the training feature columns')
        self.x = np.max(np.abs(X), axis=0).astype(np.float64)
        self.x[self.x == 0] = 1.0
        for j, unit in enumerate(units):
            if unit == '$rad$':
                self.x[j] = 1.0
        self.y = float(np.max(np.abs(y))) or 1.0

    def inputs(self, X):
        return np.asarray(X, dtype=np.float64)/self.x

    def targets(self, y):
        return np.asarray(y, dtype=np.float64)/self.y

    def candidates(self, candidates):
        output = []
        for expression, complexity, predict in candidates:
            original = re.sub(r'\bx(\d+)\b', lambda m: f'(x{m[1]}/{float(self.x[int(m[1])])!r})', expression)
            output.append((f'({self.y!r})*({original})', complexity,
                           lambda Z, f=predict: self.y*np.asarray(f(self.inputs(Z)))))
        return output

    def record(self):
        return {'kind': 'train_max_abs_multiplicative_no_center_v1',
                'input_scales': self.x.tolist(), 'target_scale': self.y,
                'fit_split': 'train_observed_only', 'native_complexity_excludes_shared_preprocessor': True}
