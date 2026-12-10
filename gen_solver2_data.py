"""Rebuild solver2_data.bin, the precomputed 2x2 search tables.

Run this after changing the move tables or coordinates in solver2.py:

    python gen_solver2_data.py

Takes under a minute. The generated file is committed to the repository and
bundled into the Windows EXE by build.bat.
"""
import os
import time

import solver2


def main():
    started = time.time()
    print('Building 2x2 search tables...')
    tables = solver2.build_tables()
    solver2.save_tables('solver2_data.bin', tables)
    size = os.path.getsize('solver2_data.bin') / 1e6
    print('Wrote solver2_data.bin (%.2f MB) in %.1f s' % (size, time.time() - started))


if __name__ == '__main__':
    main()