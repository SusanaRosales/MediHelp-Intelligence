from concurrent.futures import ThreadPoolExecutor
import json

import pandas as pd

from medihelp.storage import append_dataframe, atomic_write_text


def test_concurrent_csv_appends_write_one_header_and_all_rows(tmp_path):
    path = tmp_path / "events.csv"

    def append(i):
        append_dataframe(path, pd.DataFrame([{"id": i, "value": f"row-{i}"}]))

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(append, range(80)))

    result = pd.read_csv(path)
    assert len(result) == 80
    assert set(result["id"]) == set(range(80))
    assert path.read_text(encoding="utf-8").splitlines().count("id,value") == 1


def test_atomic_text_replacement_leaves_complete_document(tmp_path):
    path = tmp_path / "state.json"
    atomic_write_text(path, json.dumps({"revision": 1}))
    atomic_write_text(path, json.dumps({"revision": 2, "ready": True}))
    assert json.loads(path.read_text(encoding="utf-8")) == {"revision": 2, "ready": True}

