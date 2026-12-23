# Random mutation and similarity-based selection(RMSS)
A graphical Python tool for simulating the stepwise evolution of a coding sequence by introducing random mutations and applying similarity-based selection, with support for customization of parameters such as mutation rates, simulation cycles, and selection settings.

## Latest Update (ver4.0)

The latest version adds pairwise simulation of every ordered sequence pair, automatic Neighbor-Joining tree building with a cycle-by-cycle viewer and a tree-data workbook, parallel execution of cases on a shared process pool, and a large speed-up of the mutation and scoring steps (about 50x on the reference run) that leaves the model unchanged.

See the `CHANGELOG.md` for details.

## Project Overview
This tool simulates the evolutionary process of a coding sequence (CDS) by introducing random mutations and applying similarity-based selection over multiple cycles.

Users provide an input and a target sequence in FASTA format, and configure mutation parameters such as substitution rate, substitution/indel ratio, and transition/transversion ratio. For each cycle, the user also configures how many replicates to generate, and how many top-N sequences to select as input for the next cycle.

Through successive cycles of mutation and selection, this tool helps explore potential intermediate sequences between the input and the target.

Several sequences can also be loaded at once. Every ordered pair is then simulated as its own case, because evolving A toward B is not the same problem as evolving B toward A. The best similarity of each case is turned into a distance (1 - similarity / 100), the two directions of a pair are averaged, and a Neighbor-Joining tree is built from the resulting matrix for each cycle, so the tree can be followed as the simulation proceeds.

## Windows Executable
- `RMSS_viral_protein_simulator_ver4.0.exe`: General user version

The executable is published on the Releases page, not in this repository: it is about 180 MB, over GitHub's file size limit.

Python does not need to be installed. Windows may show a SmartScreen warning for an unsigned executable; choose "More info" and "Run anyway".

## Usage Example
1. Choose the simulation mode: `Input -> Target (single pair)` or `Pairwise - both directions (A->B, B->A)`
2. Load the `.fasta` file(s). Single pair takes one input and one target file; pairwise takes several files at once
3. Customize 'user setting'
4. Choose output folder
5. Run simulation

Each sequence must be a complete CDS: it starts with ATG, ends with a stop codon, its length is divisible by 3, it has no internal in-frame stop codon, and it contains A, T, G and C only. Files that fail these checks are skipped with a message in the log. A Neighbor-Joining tree needs at least 3 sequences.

While a run is going, the right side of the window lists every case with its own live progress, and shows the tree for the cycles finished so far.

## Output

Each run writes a timestamped folder.

| File | Description |
|------|-------------|
| `best_summary_cycles.csv` | Best similarity and distance per case per cycle |
| `simulation_log.txt` | Log of the whole run |
| `<case>/cycle_results.csv` | Per-cycle detail for one case |
| `<case>/best_replicates.fasta` | Best replicate every 10 cycles |
| `<case>/similarity_trend.png` | Similarity over cycles |
| `<case>/Final_best_replicate.csv` | Best replicate of the final cycle |
| `<case>/case_log.txt` | Full log for one case |
| `NJ_tree/NJ_rooted_midpoint_cycle_<n>.png` | Midpoint-rooted tree for that cycle |
| `NJ_tree/NJ_rooted_midpoint_cycles.gif` | The same figures as an animation |
| `NJ_tree/NJ_tree_data.xlsx` | Distances, matrices and Newick strings behind the trees |

## File Structure

| File | Description |
|------|-------------|
| `main.py` | Main launcher |
| `simulation_core.py` | Processing logic |
| `simulation_GUI.py` | Processing PySide6-based GUI |
| `nj_tree.py` | Neighbor-Joining tree figures and tree-data workbook |
| `ui/Mutation_simulator_GUI.py` | PySide6-based UI |
| `ui/Mutation_simulator_GUI.ui` | Qt Designer source of the UI |
| `main.spec` | PyInstaller build recipe |
| `CHANGELOG.md` | What changed in each version |
| `LICENSE` | MIT License |
| `*_ver*.exe` | Windows packaged executables |

## Requirements when you used python cord

```
PySide6
biopython
matplotlib
parasail
openpyxl
pandas
numpy
networkx
adjustText
```

```
python -m pip install -r requirements.txt
python main.py
```

Python 3.12 or newer, 64-bit, is recommended. `parasail` and `openpyxl` are optional: without parasail the Biopython aligner is used and only speed changes, and without openpyxl everything except the tree workbook is still written.

---

## Third-party Libraries & Licenses

This project uses the following open-source Python libraries:

### Biopython
- **License:** Biopython License (OSI-approved, MIT-like)
- **URL:** https://biopython.org
- **Citation:**  
  Cock PJ et al. (2009). *Biopython: freely available Python tools for computational molecular biology and bioinformatics*. Bioinformatics, 25(11):1422-1423.  
  [DOI: 10.1093/bioinformatics/btp163](https://doi.org/10.1093/bioinformatics/btp163)

### matplotlib
- **License:** PSF License (BSD-like)
- **URL:** https://matplotlib.org
- **Citation:**  
  Hunter, J. D. (2007). *Matplotlib: A 2D graphics environment*. Computing in Science & Engineering, 9(3), 90-95.

### PySide6 (Qt for Python)
- **License:** LGPL v3
- **URL:** https://www.qt.io/qt-for-python

### parasail-python
- **License:** BSD 3-Clause
- **URL:** https://github.com/jeffdaily/parasail-python
- **Citation:**  
  Daily, J. (2016). *Parasail: SIMD C library for global, semi-global, and local pairwise sequence alignments*. BMC Bioinformatics, 17:81.  
  [DOI: 10.1186/s12859-016-0930-z](https://doi.org/10.1186/s12859-016-0930-z)

### pandas
- **License:** BSD 3-Clause
- **URL:** https://pandas.pydata.org

### NumPy
- **License:** BSD 3-Clause
- **URL:** https://numpy.org
- **Citation:**  
  Harris, C. R. et al. (2020). *Array programming with NumPy*. Nature, 585, 357-362.

### NetworkX
- **License:** BSD 3-Clause
- **URL:** https://networkx.org

### openpyxl
- **License:** MIT
- **URL:** https://openpyxl.readthedocs.io

### adjustText
- **License:** MIT
- **URL:** https://github.com/Phlya/adjustText

### Pillow
- **License:** MIT-CMU
- **URL:** https://python-pillow.org
- Installed with matplotlib; used to write the tree animation.

### Python Standard Library
- `csv`, `random`, `datetime`, `os`, `sys`, `gc`, `math`, `re`, `heapq`, `string`, `itertools`, `functools`, `threading`, `queue`, `multiprocessing`, `concurrent.futures`, `tkinter`
- Included with Python, no separate license needed.
