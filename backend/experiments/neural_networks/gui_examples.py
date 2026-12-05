"""Curate demonstration inputs from the old Phase 2 test set, never tune a model.

Predictions are recomputed by the GUI. Offline verification is recorded separately.
"""
import hashlib
import json
from pathlib import Path

import torch

from app.ml.data import load_examples
from app.ml.predict import Predictor
from app.ml.verification import verify_initial_grid
from app.models.automaton import AutomatonDefinition


def main():
    torch.set_num_threads(2)
    root = Path(__file__).resolve().parent
    output = root / 'results/phase4'
    output.mkdir(parents=True, exist_ok=True)
    snapshot = {str(p): hashlib.sha256(p.read_bytes()).hexdigest()
                for directory in (root / 'results', root / 'runs', root / 'output')
                for p in directory.rglob('*') if p.is_file() and output not in p.parents}
    (output / 'preserved_artifacts.json').write_text(json.dumps(snapshot, indent=2)+'\n', encoding='utf-8')
    data, definitions, _ = load_examples(root / 'output/final', root / 'results/final/manifest.json', ('test',))
    data = data['test']
    predictor = Predictor(root / 'runs/phase3/selected/model.pt')
    examples, observations, seen = [], [], set()
    for i, grid in enumerate(data.grids):
        name = ('life', 'brain')[data.identities[i]]
        result = predictor.predict(grid, name, definitions[name])
        truth = int(data.labels[i])
        category = ('correct positive' if truth else 'correct negative') if result['label'] == truth else 'incorrect prediction'
        if (name, category) in seen:
            continue
        seen.add((name, category))
        exact = verify_initial_grid(grid, AutomatonDefinition.model_validate(definitions[name]))
        assert exact['label'] == truth
        example = dict(id=f'{name}-{len(examples)+1}', name=f'{name}: {category}', automaton=name,
                       grid=grid.tolist(), source_key=data.keys[i], category=category)
        examples.append(example)
        observations.append(dict(id=example['id'], prediction=result, verification=exact,
                                 correct=result['label'] == exact['label']))
        if len(seen) == 6:
            break
    assert len(examples) == 6, 'Requested demonstration categories unavailable'
    (root / 'gui_examples.json').write_text(json.dumps(dict(
        note='Curated demonstrations selected for outcome coverage, not an unbiased evaluation cohort.',
        examples=examples), indent=2)+'\n', encoding='utf-8')
    (output / 'demonstrations.json').write_text(json.dumps(observations, indent=2)+'\n', encoding='utf-8')
    for result in observations:
        print(result['id'], result['prediction'], 'truth', result['verification']['label'],
              'first fixed generation', result['verification']['first_fixed_generation'])


if __name__ == '__main__':
    main()
