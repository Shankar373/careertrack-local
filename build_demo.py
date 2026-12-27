from pathlib import Path
import os, shutil, subprocess
root=Path(__file__).parent
subprocess.run(["npm","ci","--no-audit","--no-fund"],cwd=root/"frontend",check=True)
subprocess.run(["npm","run","build"],cwd=root/"frontend",env={**os.environ,"VITE_HOSTED_DEMO":"true"},check=True)
shutil.copytree(root/"frontend"/"dist",root/"public",dirs_exist_ok=True)
