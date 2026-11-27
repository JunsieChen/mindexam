from pathlib import Path
from shutil import copytree

root = Path(__file__).resolve().parent
copytree(root/'app/web', root/'public', dirs_exist_ok=True)
copytree(root/'设计稿/MindExam考试平台_slices', root/'public/assets', dirs_exist_ok=True)
