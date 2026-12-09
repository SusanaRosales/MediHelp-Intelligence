"""ModelRegistry: file-based model versioning (joblib artifacts + registry.json + model_versions table).

If MLflow is installed, every registration is also logged as an MLflow run (local ``models/mlruns`` store);
otherwise the file registry provides the same capabilities (versions, stages, metrics, promotion, rollback).
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

import joblib
import pandas as pd

from ..schema import columns, rel_path
from ..storage import append_dataframe, atomic_write_text, file_lock
from .common import HAS_MLFLOW, clean_float


class ModelRegistry:
    def __init__(self, models_dir: str | Path, data_dir: str | Path | None = None, use_mlflow: bool = True):
        self.dir = Path(models_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path = self.dir / "registry.json"
        self.data_dir = Path(data_dir) if data_dir else None
        self.use_mlflow = use_mlflow and HAS_MLFLOW and os.environ.get("MEDIHELP_DISABLE_MLFLOW") != "1"
        self.reg = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {"models": {}}
        self._cache: dict = {}

    def save(self) -> None:
        with file_lock(self.path):
            self._save_locked()

    def _save_locked(self) -> None:
        atomic_write_text(self.path, json.dumps(clean_float(self.reg), ensure_ascii=False, indent=2))

    def _reload(self) -> None:
        self.reg = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {"models": {}}

    def register(self, task: str, obj, metrics: dict, algorithm: str, train_rows: int, stage: str = "production",
                 primary_metric: str = "", notes: str = "", params: dict | None = None) -> str:
        with file_lock(self.path):
            self._reload()
            entry = self.reg["models"].setdefault(task, {"versions": [], "production": None})
            n = len(entry["versions"]) + 1
            version = f"{task}-v{n:03d}"
            art = self.dir / task / f"{version}.joblib"
            art.parent.mkdir(parents=True, exist_ok=True)
            joblib.dump(obj, art, compress=3)
            created = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if stage == "production" and entry["production"]:
                for v in entry["versions"]:
                    if v["version"] == entry["production"]:
                        v["stage"] = "archived"
            rec = {"version": version, "algorithm": algorithm, "created_at": created, "stage": stage,
                   "metrics": clean_float(metrics), "primary_metric": primary_metric, "train_rows": int(train_rows),
                   "artifact": str(art.relative_to(self.dir)), "notes": notes}
            if self.use_mlflow:
                rec["mlflow_run_id"] = self._mlflow_log(task, version, algorithm, metrics, params or {}, art)
            entry["versions"].append(rec)
            if stage == "production":
                entry["production"] = version
            self._save_locked()
        self._append_model_versions(task, rec)
        self._cache.pop(task, None)
        return version

    def _mlflow_log(self, task, version, algorithm, metrics, params, art) -> str | None:
        try:
            import mlflow
            mlflow.set_tracking_uri((self.dir / "mlruns").resolve().as_uri())
            mlflow.set_experiment(f"medihelp-{task}")
            with mlflow.start_run(run_name=version) as run:
                mlflow.log_params({"algorithm": algorithm, **{k: str(v)[:250] for k, v in params.items()}})
                for k, v in clean_float(metrics).items():
                    if isinstance(v, (int, float)) and v is not None:
                        mlflow.log_metric(k, float(v))
                mlflow.log_artifact(str(art))
                return run.info.run_id
        except Exception:  # tracking is best-effort; the file registry is the source of truth
            return None

    def _append_model_versions(self, task: str, rec: dict) -> None:
        if not self.data_dir:
            return
        p = self.data_dir / rel_path("model_versions")
        row = {"model_version": rec["version"], "model_name": task, "algorithm": rec["algorithm"],
               "created_at": rec["created_at"], "stage": rec["stage"], "train_rows": rec["train_rows"],
               "metric_name": rec["primary_metric"], "metric_value": rec["metrics"].get(rec["primary_metric"], ""),
               "artifact_path": f"models/{rec['artifact']}", "notes": rec["notes"]}
        df = pd.DataFrame([row], columns=columns("model_versions"))
        append_dataframe(p, df)

    # ------------------------------------------------------------------ access
    def production_version(self, task: str) -> str | None:
        return self.reg["models"].get(task, {}).get("production")

    def info(self, task: str, version: str | None = None) -> dict | None:
        version = version or self.production_version(task)
        for v in self.reg["models"].get(task, {}).get("versions", []):
            if v["version"] == version:
                return v
        return None

    def load(self, task: str, version: str | None = None):
        version = version or self.production_version(task)
        if version is None:
            return None
        key = (task, version)
        if key not in self._cache:
            rec = self.info(task, version)
            if rec is None:
                raise KeyError(f"No existe la versión {version!r} del modelo {task!r} en registry.json")
            artifact = self._resolve_artifact(task, version, rec)
            self._cache[key] = joblib.load(artifact)
        return self._cache[key]

    def _resolve_artifact(self, task: str, version: str, rec: dict) -> Path:
        """Find the registered artifact, repairing a unique misplaced copy if possible."""
        expected = self.dir / rec["artifact"]
        if expected.is_file():
            return expected

        filename = Path(rec["artifact"]).name
        matches = [p for p in self.dir.rglob(filename) if p.is_file()]
        if len(matches) == 1:
            expected.parent.mkdir(parents=True, exist_ok=True)
            with file_lock(expected):
                if not expected.is_file():
                    fd, temp_name = tempfile.mkstemp(prefix=f".{expected.name}.", suffix=".tmp", dir=expected.parent)
                    os.close(fd)
                    try:
                        shutil.copyfile(matches[0], temp_name)
                        os.replace(temp_name, expected)
                    except BaseException:
                        try:
                            os.unlink(temp_name)
                        except FileNotFoundError:
                            pass
                        raise
            return expected

        reason = "no se encontró" if not matches else f"se encontraron {len(matches)} copias ambiguas"
        raise FileNotFoundError(
            f"No se puede cargar {task} ({version}): {reason} el artefacto '{filename}'. "
            f"Ruta registrada: '{expected}'. Reentrene ese objetivo para regenerarlo."
        )

    def promote(self, task: str, version: str) -> None:
        with file_lock(self.path):
            self._reload()
            entry = self.reg["models"].get(task)
            if entry is None:
                raise KeyError(f"Modelo desconocido: {task}")
            if not any(v["version"] == version for v in entry["versions"]):
                raise ValueError(f"Version desconocida para {task}: {version}")
            for v in entry["versions"]:
                if v["version"] == version:
                    v["stage"] = "production"
                elif v["version"] == entry["production"] or v["stage"] == "production":
                    v["stage"] = "archived"
            entry["production"] = version
            self._save_locked()
        self._cache.pop(task, None)

    def tasks(self) -> list[str]:
        return list(self.reg["models"])

    def artifact_issues(self) -> list[str]:
        """Return broken production artifact references and repair unique misplaced copies."""
        issues = []
        for task in self.tasks():
            version = self.production_version(task)
            if version is None:
                issues.append(f"{task}: no tiene versión de producción")
                continue
            rec = self.info(task, version)
            if rec is None:
                issues.append(f"{task}: registry.json apunta a una versión inexistente ({version})")
                continue
            try:
                self._resolve_artifact(task, version, rec)
            except (FileNotFoundError, KeyError) as exc:
                issues.append(str(exc))
        return issues

    def table(self) -> pd.DataFrame:
        rows = []
        for task, e in self.reg["models"].items():
            for v in e["versions"]:
                pm = v.get("primary_metric", "")
                rows.append({"task": task, "version": v["version"], "algorithm": v["algorithm"], "stage": v["stage"],
                             "created_at": v["created_at"], "train_rows": v["train_rows"], "primary_metric": pm,
                             "value": v["metrics"].get(pm), "notes": v.get("notes", "")})
        return pd.DataFrame(rows)
