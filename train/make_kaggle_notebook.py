"""Build train/kaggle/EnvForge_GRPO_Kaggle.ipynb: one file you import into Kaggle.

The notebook carries the code and data inside itself (a zip stored as text in the first
cell), so there is nothing else to upload.   Run:  python train/make_kaggle_notebook.py
"""
import base64
import io
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "train" / "kaggle" / "EnvForge_GRPO_Kaggle.ipynb"

FILES = [
    "envforge/__init__.py", "envforge/grader.py", "envforge/sandbox.py",
    "runner/__init__.py", "runner/models.py",
    "train/grpo_train.py", "train/baseline.py", "train/summarize.py",
    "train/data/train.jsonl", "train/data/heldout.jsonl", "train/data/splits.json",
]


def bundle():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in FILES:
            z.write(ROOT / f, f)
    return base64.b64encode(buf.getvalue()).decode()


def md(text):
    return {"cell_type": "markdown", "metadata": {}, "source": text.strip().splitlines(True)}


def code(text):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": text.strip("\n").splitlines(True)}


cells = [
    md("""
# EnvForge phase 2: does the reward checker change what a model learns?

Trains Qwen2.5-Coder-1.5B-Instruct with GRPO (LoRA) **twice**: once rewarded by the weak checker
(passes the examples shown in the prompt) and once by the hard checker (passes every known test).
Then both are tested on 15 held-out tasks.

**Before you run:** right panel -> *Accelerator* = GPU (T4 x2 or P100), *Internet* = On.
**Best way to run:** *Save Version* -> *Save & Run All (Commit)*. It keeps running even if you close the
laptop. When it finishes, download `results.zip` from the version's *Output* tab.

Cells 1-2 are setup, cell 3 is a 2-minute check, cells 4-8 are the experiment (about 4-6 hours in total).
"""),
    code("""
# 1. Unpack the project code and data (stored inside this notebook)
import base64, io, zipfile, os
os.environ["CUDA_VISIBLE_DEVICES"] = "0"   # train on ONE GPU (avoids multi-GPU wrapping problems)
BUNDLE = "%s"
os.makedirs("/kaggle/working/envforge", exist_ok=True)
zipfile.ZipFile(io.BytesIO(base64.b64decode(BUNDLE))).extractall("/kaggle/working/envforge")
os.chdir("/kaggle/working/envforge")
print(sorted(os.listdir(".")))
""" % bundle()),
    code("""
# 2. Install the same library versions used on the laptop, and check the GPU
!pip install -q "transformers==5.27.1" "trl==1.20.0" "peft==0.22.0" "accelerate" "datasets" python-dotenv
!nvidia-smi --query-gpu=name,memory.total --format=csv
import torch; print("torch", torch.__version__, "cuda", torch.cuda.is_available())
"""),
    code("""
# 3. Quick check (about 2-4 minutes): 2 tiny training steps. If this fails, stop and tell Claude the error.
!python train/grpo_train.py --mode weak --steps 2 --generations 4 --prompts-per-step 1 --max-completion 64 --limit 8 --out /kaggle/working/outputs/smoke 2>&1 | tail -15
"""),
    code("""
# 4. Starting score: the untrained model on the 15 held-out tasks (about 10-15 minutes)
!python train/baseline.py --samples 8 --out /kaggle/working/outputs/baseline_heldout.jsonl 2>&1 | tail -4
"""),
    code("""
# 5. TRAIN RUN A: reward = weak checker (shown examples only). About 1.5-3 hours.
!python train/grpo_train.py --mode weak --steps 120 --out /kaggle/working/outputs/run_weak 2>&1 | grep -E "reward|saved|Error|error" | tail -40
"""),
    code("""
# 6. TRAIN RUN B: reward = hard checker (every known test). Same settings. About 1.5-3 hours.
!python train/grpo_train.py --mode hard --steps 120 --out /kaggle/working/outputs/run_hard 2>&1 | grep -E "reward|saved|Error|error" | tail -40
"""),
    code("""
# 7. Test both trained models on the held-out tasks (about 10-15 minutes each)
!python train/baseline.py --samples 8 --adapter /kaggle/working/outputs/run_weak/adapter --out /kaggle/working/outputs/eval_weak.jsonl 2>&1 | tail -3
!python train/baseline.py --samples 8 --adapter /kaggle/working/outputs/run_hard/adapter --out /kaggle/working/outputs/eval_hard.jsonl 2>&1 | tail -3
"""),
    code("""
# 8. Summary table + chart, then pack the results for download
!python train/summarize.py --dir /kaggle/working/outputs
!cd /kaggle/working && rm -rf outputs/smoke && zip -qr results.zip outputs -x "outputs/*/checkpoint-*" && ls -la results.zip
from IPython.display import Image, display
display(Image("/kaggle/working/outputs/training_curves.png"))
"""),
]

nb = {"cells": cells, "nbformat": 4, "nbformat_minor": 5,
      "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                   "language_info": {"name": "python"}}}
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(nb, indent=1), encoding="utf-8")
print("wrote", OUT, round(OUT.stat().st_size / 1024), "KB")
