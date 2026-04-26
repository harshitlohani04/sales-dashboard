from __future__ import annotations


def require_xgboost():
    try:
        import xgboost as xgb
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError(
            "xgboost is not installed. Install it with `pip install xgboost` before "
            "running training, scoring, or recommendation commands."
        ) from exc
    return xgb

