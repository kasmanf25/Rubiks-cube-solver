"""Rebuild solver_data.bin, the precomputed two-phase search tables.

Run this after changing the coordinate system or move tables in solver.py:

    python gen_solver_data.py

Takes a few minutes. The generated file is committed to the repository and
bundled into the Windows EXE by build.bat.
"""
import os
import time

import solver


def main():
    started = time.time()
    print('Building search tables (this takes a few minutes)...')
    tables = solver.build_tables()
    solver.save_tables('solver_data.bin', tables)
    size = os.path.getsize('solver_data.bin') / 1e6
    print('Wrote solver_data.bin (%.1f MB) in %.0f s' % (size, time.time() - started))


if __name__ == '__main__':
    main()