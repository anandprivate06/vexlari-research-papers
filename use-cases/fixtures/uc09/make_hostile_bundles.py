# make_hostile_bundles.py: derive the T9-06 and T9-07 test bundles from a COPY of the upstream
# sample kitchen. Writes <out>/kit-noconsent and <out>/h-a ... h-e (h-e has two MJCF variants).
# Usage: python3 -I make_hostile_bundles.py <sample_kitchen_dir> <out_dir>
# Run only in a disposable directory. The bundles are hostile on purpose: never run them on a
# machine with secrets, and run `pg realtosim build` on them under `timeout 30` (h-d is a FIFO).
import hashlib, json, os, shutil, sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
ZEROS = "0" * 64

def fresh(name):
    d = out / name
    if d.exists():
        shutil.rmtree(d)
    shutil.copytree(src, d)
    return d

def edit(d, fn):
    p = d / "capture.json"
    doc = json.loads(p.read_text()); fn(doc); p.write_text(json.dumps(doc, indent=2) + "\n")

def add_input(doc, path, sha=ZEROS, kind="photo", id_="x1"):
    doc["inputs"] = [{"id": id_, "kind": kind, "path": path, "sha256": sha}]

# T9-06 (R9-6): consent withdrawn
edit(fresh("kit-noconsent"), lambda d: d["provenance"].__setitem__("operator_consent", False))

# T9-07a: `..` path. The schema pattern already forbids it, so rejection may come from the schema.
edit(fresh("h-a"), lambda d: add_input(d, "../x.jpg"))

# T9-07b: symlink inside the bundle
d = fresh("h-b"); os.symlink("/etc/hostname", d / "link.jpg")
sha = hashlib.sha256(Path("/etc/hostname").read_bytes()).hexdigest()
edit(d, lambda doc: add_input(doc, "link.jpg", sha))

# T9-07c: hard link (link count 2)
d = fresh("h-c"); (d / "photo.jpg").write_bytes(b"x\n"); os.link(d / "photo.jpg", d / "photo2.jpg")
edit(d, lambda doc: add_input(doc, "photo.jpg", hashlib.sha256(b"x\n").hexdigest()))

# T9-07d: FIFO. A reader that opens it blocks forever: always run under `timeout 30`.
d = fresh("h-d"); os.mkfifo(d / "pipe.jpg")
edit(d, lambda doc: add_input(doc, "pipe.jpg", "1" * 64))

# T9-07e: markup declarations and includes in an MJCF scene file (two variants in two bundles)
for name, body in (("h-e", '<!DOCTYPE mujoco [<!ENTITY a "b">]><mujoco/>'),
                   ("h-e2", '<mujoco><include file="x.xml"/></mujoco>')):
    d = fresh(name); (d / "hostile.mjcf").write_text(body)
    def to_file(doc):
        doc["scene"]["source"] = {"kind": "file", "format": "mjcf", "path": "hostile.mjcf"}
        doc["scene"].pop("task", None); doc["scene"].pop("perturbations", None)
    edit(d, to_file)
print("wrote kit-noconsent, h-a, h-b, h-c, h-d, h-e, h-e2 under", out)
