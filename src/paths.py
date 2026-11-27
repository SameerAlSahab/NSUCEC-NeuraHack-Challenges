"""Configurable paths for ScamShield BD scripts.
Defaults to ./data, ./models, and ./submission.csv (relative to repo root),
overridable via SCAMSHIELD_DATA_DIR / SCAMSHIELD_MODELS_DIR / SCAMSHIELD_OUT or CLI flags."""
import os

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SRC_DIR)
DATA_DIR = os.environ.get('SCAMSHIELD_DATA_DIR', os.path.join(ROOT_DIR, 'data'))
MODELS_DIR = os.environ.get('SCAMSHIELD_MODELS_DIR', os.path.join(ROOT_DIR, 'models'))
SUBMISSION_PATH = os.environ.get('SCAMSHIELD_OUT', os.path.join(ROOT_DIR, 'submission.csv'))


def data_file(filename, cli_path=None, data_dir=None):
    if cli_path:
        return cli_path
    return os.path.join(data_dir or DATA_DIR, filename)


def model_file(filename, models_dir=None):
    return os.path.join(models_dir or MODELS_DIR, filename)
