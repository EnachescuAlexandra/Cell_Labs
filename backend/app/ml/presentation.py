"""Read saved artifacts for the GUI without recomputing experiment metrics."""
import csv
import json
from pathlib import Path

from app.ml.results import load_experiment_results

BACKEND = Path(__file__).resolve().parents[2]
REPORT = BACKEND / 'experiments/neural_networks/results/phase3'


def read_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def model_description(report: Path = REPORT) -> dict:
    dashboard = load_experiment_results(report)
    capabilities = dashboard['capabilities']
    selected = dashboard['selection']['selected_architecture']
    manifest = read_json(report / 'development.json')
    definitions = {source['automaton']: source['definition'] for source in manifest['sources']}
    return {**capabilities, 'parameter_count': dashboard['selection']['architectures'][selected]['parameter_count'],
            'calibrated': False, 'definitions': definitions}


def experimental_results(report: Path = REPORT) -> dict:
    dashboard = load_experiment_results(report)
    evaluation = read_json(report / 'evaluation.json')
    with (report / 'counts.csv').open(newline='', encoding='utf-8') as file:
        counts = [{**row, **{key: int(row[key]) for key in ('count', 'positive', 'negative')}}
                  for row in csv.DictReader(file)]
    phase2 = report.parent / 'nn_seed42'
    training = read_json(phase2 / 'training.json')
    return dict(phase3=dashboard, counts=counts,
        timing=evaluation['timings'],
        uncertainty=evaluation['cohorts']['confirmatory']['paired_bootstrap_vs_validation_selected_baseline'],
        phase2_reference=evaluation['cohorts']['confirmatory']['preserved_phase2_reference'],
        phase2=dict(dataset_count=read_json(report.parent / 'final/manifest.json')['count'],
                    test_count=read_json(phase2 / 'evaluation.json')['metrics']['cnn']['overall']['count'],
                    metrics=read_json(phase2 / 'evaluation.json')['metrics'],
                    architecture=training['metadata']['architecture'],
                    parameter_count=training['config']['parameter_count']))
