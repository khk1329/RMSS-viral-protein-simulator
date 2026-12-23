# Changelog

## 4.0 - 2026-12-23

### Added

* Pairwise simulation: every ordered pair of the loaded sequences runs as its own case
* Simulation mode selector (single pair / pairwise both directions), with the file input area changing to match
* Neighbor-Joining tree built automatically from the per-cycle distance matrix, midpoint rooted
* Tree viewer in the window, with a cycle slider and a button to open the result folder
* Live tree updates every 10 cycles while all cases run together, and an animation of the drawn cycles
* `NJ_tree_data.xlsx` with the pair distances of every cycle, the matrix of each drawn cycle and the trees in Newick format
* Tree building for a cancelled run, from the last cycle that every case finished
* Case board in the log pane: every case with its cycle, best similarity and state, rewritten in place
* Setting for how many cases run at the same time, and a per-case `case_log.txt`, a case timeline and overall progress lines
* parasail (SIMD) alignment backend, with automatic fallback to the Biopython aligner
* Example complete-CDS FASTA files for seven coronaviruses

### Changed

* Replicate generation draws how many replicates mutate and where, instead of testing every base; the distributions are unchanged and were verified against the previous code
* Protein translation uses a codon-table lookup instead of `Bio.Seq.translate`
* ORF detection collects every ATG and stop codon in two passes instead of walking codon by codon
* Reading frames that cannot beat the current best are no longer aligned
* One process pool is shared by the whole run, and the worker score cache is keyed on the target as well as the protein
* The scoring batch size follows the number of mutated replicates, so the workers share the work
* The screen shows a summary while each case keeps its full per-cycle detail in its own log file; a single-pair run still shows everything on screen
* Run and Cancel share one button position, so Cancel no longer sits on the log pane
* The Windows executable is built without a console window

### Fixed

* Scores computed for one target could be reused for another case once the process pool was shared
* A cancelled run no longer draws a tree from a half-finished cycle
* Crash when several cases ran at once, caused by a shadowed log variable
* The "cases running at the same time" setting was silently reset when no files were loaded

## 3.6 - 2026-07-16

### Added

* Complete CDS validation for input and target sequences
* Three-frame complete ORF detection
* ORF frame and coordinate information in CSV output
* Distinct completion, cancellation, and no-result statuses

### Changed

* Restricted ORF detection and target scoring to mutated replicates
* Reused parent scoring results for unchanged replicates
* Replaced per-replicate scoring tasks with batch processing
* Replaced full sorting with heap-based Top-N selection
* Improved GUI reset behavior after simulation completion

### Fixed

* Incorrect successful-completion message after manual cancellation
* GUI state not being restored after completion
* Previous log and cancellation state persisting into subsequent runs
