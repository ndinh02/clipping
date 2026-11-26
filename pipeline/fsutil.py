"""Small filesystem helpers shared by the pipeline scripts."""
import os
import shutil


def rmrf(*paths):
    """rm -rf without a subprocess: directories, files, or paths that are already gone."""
    for p in paths:
        if os.path.isdir(p) and not os.path.islink(p):
            shutil.rmtree(p, ignore_errors=True)
        else:
            try:
                os.remove(p)
            except FileNotFoundError:
                pass
