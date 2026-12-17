"""Re-run tests and reproduce committed benchmark files without editing the checkout."""
import csv
from math import isclose
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
PROJECT = "power_quality.py"
ARTIFACT = "sample-metrics.csv"
MODE = "capture"


def equal_number_or_text(a,b):
    if a==b:
        return True
    try:
        return isclose(float(a),float(b),rel_tol=1e-8,abs_tol=1e-9)
    except ValueError:
        return False


def equal_csv(expected,actual):
    with expected.open(newline="",encoding="utf-8-sig") as f:
        left=list(csv.reader(f))
    with actual.open(newline="",encoding="utf-8-sig") as f:
        right=list(csv.reader(f))
    if len(left)!=len(right):
        return False
    return all(len(a)==len(b) and all(equal_number_or_text(x,y) for x,y in zip(a,b))
               for a,b in zip(left,right))


def validate_svg(ref, fresh):
    for f in (ref, fresh):
        node=ET.parse(f).getroot()
        if node.tag!="{http://www.w3.org/2000/svg}svg":
            raise ValueError("Benchmark visualization is not SVG")
    if ref.read_text(encoding="utf-8-sig") != fresh.read_text(encoding="utf-8-sig"):
        raise ValueError("Benchmark SVG does not reproduce")


def main():
    with TemporaryDirectory(prefix="ee-verify-") as temp:
        work=Path(temp)
        for source in ROOT.glob("*.py"):
            shutil.copy2(source,work/source.name)
        def run(*args):
            subprocess.run([sys.executable,*args],cwd=work,check=True)
        run("-m","unittest","discover","-v")
        if MODE=="capture":
            run(PROJECT,"--output",ARTIFACT)
        else:
            run(PROJECT,"--directory",str(work))
        run("plot_results.py")
        if not equal_csv(ROOT/ARTIFACT,work/ARTIFACT):
            raise ValueError(f"{ARTIFACT} does not reproduce")
        validate_svg(ROOT/"benchmark.svg",work/"benchmark.svg")
    print("Verified test suite, committed CSV and benchmark SVG.")


if __name__=="__main__":
    main()
