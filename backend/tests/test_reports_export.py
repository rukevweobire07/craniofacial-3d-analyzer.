"""
The JSON export must say how the measurement scale was set, so a saved file
can be traced back to how its millimetres were produced. Runs the real
Reports page in Node with a fake document and a real /analyze response from
the backend. Skipped when Node is not installed.
"""

import csv
import io
import json
import shutil
import subprocess
from pathlib import Path

import pytest

pytest.importorskip("httpx")

from backend.tests.test_api import StubExtractor, make_client, png_bytes, post

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend" / "js"
FAKE_DOM = (Path(__file__).parent / "js" / "fake_dom.mjs").as_uri()

SCRIPT = """
const [domUrl, jsRoot] = process.argv.slice(1);
const input = JSON.parse((await import('node:fs')).readFileSync(0, 'utf8'));
const dom = await import(domUrl);
dom.installFakeDom();
globalThis.setTimeout = () => 0;  // the page revokes the download link after a second
globalThis.fetch = async (url) => ({
  ok: true,
  json: async () => (url.includes('methodology') ? input.methodology : input.definitions),
});

const saved = [];
URL.createObjectURL = (blob) => { saved.push(blob); return 'blob:test'; };
URL.revokeObjectURL = () => {};

const store = await import(`${jsRoot}/store.js`);
const reports = (await import(`${jsRoot}/pages/reports.js`)).default;

async function exportFrom(analysis, buttonText) {
  store.set({ analysis, definitions: null, methodology: null });
  const root = document.createElement('div');
  await reports(root);
  const button = dom.findAll(root, (e) => e.tag === 'button' && dom.visibleText(e) === buttonText)[0];
  saved.length = 0;
  button.click();
  return saved[0].text();
}

const withoutCalibration = { ...input.analysis };
delete withoutCalibration.calibration;
delete withoutCalibration.psl;

console.log(JSON.stringify({
  json: await exportFrom(input.analysis, 'Download JSON'),
  oldAnalysisJson: await exportFrom(withoutCalibration, 'Download JSON'),
  csv: await exportFrom(input.analysis, 'Download CSV'),
}));
"""


@pytest.fixture(scope="module")
def run():
    if shutil.which("node") is None:
        pytest.skip("Node is not installed")
    client = make_client(StubExtractor())
    analysis = post(client, png_bytes()).json()
    payload = {
        "analysis": analysis,
        "definitions": client.get("/api/definitions").json(),
        "methodology": client.get("/api/methodology").json(),
    }
    done = subprocess.run(
        ["node", "--input-type=module", "-e", SCRIPT, FAKE_DOM, FRONTEND.as_uri()],
        input=json.dumps(payload), capture_output=True, text=True, timeout=60,
    )
    assert done.returncode == 0, done.stderr
    out = json.loads(done.stdout)
    return {"analysis": analysis, "definitions": payload["definitions"],
            "json": json.loads(out["json"]), "old": json.loads(out["oldAnalysisJson"]), "csv": out["csv"]}


def test_the_json_export_carries_the_calibration_record(run):
    exported = run["json"]["calibration"]
    assert exported == run["analysis"]["calibration"]
    assert exported["method"] == "assumed_interpupillary_distance"
    assert exported["assumed_reference_distance_mm"] == 63.0
    assert exported["physically_calibrated"] is False
    assert exported["does_not_guarantee"]


def test_the_older_calibration_status_field_is_still_there(run):
    assert run["json"]["calibration_status"] == "inherited_from_input"


def test_the_other_export_fields_are_unchanged(run):
    expected = {
        "export_format", "analysis_id", "analyzed_at", "disclaimer", "software", "model",
        "calibration_status", "calibration", "image_size_px", "head_pose_deg",
        "quality_checks", "experimental_psl_index", "measurements", "landmarks_used",
    }
    assert set(run["json"]) == expected
    assert run["json"]["export_format"] == "craniofacial-analysis/1"
    assert len(run["json"]["measurements"]) == len(run["definitions"]["measurements"])


def test_the_json_export_carries_the_experimental_index_with_its_profile_and_disclaimer(run):
    exported = run["json"]["experimental_psl_index"]
    assert exported == run["analysis"]["psl"]
    assert exported["profile"]["id"] == "psl-experimental" and exported["profile"]["version"]
    assert exported["mode"] == "entertainment" and "not a percentile" in exported["disclaimer"]
    assert exported["status"] in ("scored", "insufficient_data", "unavailable")


def test_the_export_keeps_every_measurement_the_index_did_not_use(run):
    # Adding the index must not drop or alter the measurement rows.
    assert len(run["json"]["measurements"]) == len(run["definitions"]["measurements"])
    flagged = {r["id"] for r in run["json"]["experimental_psl_index"]["measurements"] if r["role"] == "flagged"}
    exported_ids = {r["id"] for r in run["json"]["measurements"]}
    assert flagged <= exported_ids


def test_an_analysis_without_an_index_exports_null_instead_of_failing(run):
    assert run["old"]["experimental_psl_index"] is None


def test_an_analysis_without_calibration_exports_null_instead_of_failing(run):
    assert run["old"]["calibration"] is None
    assert run["old"]["calibration_status"] == "inherited_from_input"


def test_the_csv_columns_are_unchanged(run):
    rows = list(csv.reader(io.StringIO(run["csv"])))
    assert rows[0] == ["analysis_id", "analyzed_at", "measurement_id", "name", "category",
                       "value", "unit", "status", "calibration"]
    assert len(rows) == 1 + len(run["definitions"]["measurements"])
