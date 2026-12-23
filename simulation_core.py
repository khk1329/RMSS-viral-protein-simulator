import csv
import gc
import heapq
import math
import os
import random
import re
import string
import threading
from queue import Empty, Queue as ThreadQueue
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor, as_completed
from datetime import datetime
from functools import lru_cache
from itertools import combinations, permutations
from typing import List, NamedTuple, Tuple, Union
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from Bio import Align, SeqIO
from Bio.Data import CodonTable

try:
    import parasail
except ImportError:
    parasail = None
VALID_DNA_BASES = frozenset('ATGC')
STOP_CODONS = frozenset({'TAA', 'TAG', 'TGA'})
STOP_CODON_SEARCH_ORDER = ('TAA', 'TAG', 'TGA')
CANCEL_CHECK_INTERVAL = 25
GENERATION_BATCH_SIZE = 1000
SCORE_BATCH_SIZE = 500
MIN_SCORE_BATCH_SIZE = 25
WORKER_CACHE_CLEAR_INTERVAL = 100
_worker_last_cache_clear_cycle = 0
_worker_current_case_index = None
MAX_WORKERS_DEFAULT = max(1, (os.cpu_count() or 1) - 1)
MAX_CONCURRENT_CASES_DEFAULT = 2
TRANSITION_MAP = {'A': 'G', 'G': 'A', 'C': 'T', 'T': 'C'}
TRANSVERSION_MAP = {'A': ('C', 'T'), 'G': ('C', 'T'), 'C': ('A', 'G'), 'T': ('A', 'G')}
protein_aligner = Align.PairwiseAligner()
protein_aligner.mode = 'global'

PROTEIN_ALPHABET = string.ascii_uppercase + '*'
PARASAIL_MATRIX = parasail.matrix_create(PROTEIN_ALPHABET, 1, 0) if parasail is not None else None
PARASAIL_GAP_OPEN = 1
PARASAIL_GAP_EXTEND = 1
ALIGNMENT_BACKEND = 'parasail (SIMD)' if PARASAIL_MATRIX is not None else 'Biopython PairwiseAligner'

AUTO_BUILD_NJ_TREE = True
NJ_TREE_CYCLE_INTERVAL = 10
NJ_TREE_MAX_TIME_POINTS = 20

def alignment_score(protein_1, protein_2, fallback_aligner):
    if PARASAIL_MATRIX is not None:
        return float(parasail.nw_scan_32(protein_1, protein_2, PARASAIL_GAP_OPEN, PARASAIL_GAP_EXTEND, PARASAIL_MATRIX).score)
    return fallback_aligner.score(protein_1, protein_2)
_WORKER_ALIGNER = None

_STANDARD_CODON_TABLE = CodonTable.unambiguous_dna_by_id[1]
CODON_TO_AMINO_ACID = dict(_STANDARD_CODON_TABLE.forward_table)
for _stop_codon in _STANDARD_CODON_TABLE.stop_codons:
    CODON_TO_AMINO_ACID[_stop_codon] = '*'

def translate_atgc_codons(sequence):
    table = CODON_TO_AMINO_ACID
    return ''.join([table[sequence[position:position + 3]] for position in range(0, len(sequence) - len(sequence) % 3, 3)])

class ORFResult(NamedTuple):
    frame: int
    start_nt: int
    stop_nt: int
    cds: str
    protein: str

def normalize_dna(sequence):
    if sequence is None:
        return ''
    return ''.join(str(sequence).split()).upper()

@lru_cache(maxsize=10000)
def validate_complete_cds(sequence):
    sequence = normalize_dna(sequence)
    if not sequence:
        return (False, 'Sequence is empty.', None)
    invalid_bases = sorted(set(sequence) - VALID_DNA_BASES)
    if invalid_bases:
        invalid_text = ', '.join(invalid_bases)
        return (False, f'Sequence contains invalid or ambiguous nucleotide(s): {invalid_text}.', None)
    if len(sequence) < 6:
        return (False, 'Sequence is too short to contain a start and stop codon.', None)
    if sequence[:3] != 'ATG':
        return (False, f'Sequence does not start with ATG. Detected first codon: {sequence[:3]}.', None)
    if len(sequence) % 3 != 0:
        return (False, f'Sequence length is not divisible by 3. Length: {len(sequence)} nt.', None)
    terminal_codon = sequence[-3:]
    if terminal_codon not in STOP_CODONS:
        return (False, f'Sequence does not end with a valid stop codon. Detected terminal codon: {terminal_codon}.', None)
    for position in range(3, len(sequence) - 3, 3):
        codon = sequence[position:position + 3]
        if codon in STOP_CODONS:
            codon_number = position // 3 + 1
            return (False, f'Internal in-frame stop codon {codon} was detected at codon {codon_number}.', None)
    message = f'{len(sequence)} nt, {len(sequence) // 3 - 1} aa.'
    return (True, message, sequence)

@lru_cache(maxsize=10000)
def translate_complete_cds(sequence):
    is_valid, _, normalized_sequence = validate_complete_cds(sequence)
    if not is_valid:
        return ''
    return translate_atgc_codons(normalized_sequence[:-3])

STOP_CODON_PATTERN = re.compile('TAA|TAG|TGA')

def _codon_positions_by_frame(sequence):
    starts = ([], [], [])
    stops = ([], [], [])
    position = sequence.find('ATG')
    while position != -1:
        starts[position % 3].append(position)
        position = sequence.find('ATG', position + 3)
    for match in STOP_CODON_PATTERN.finditer(sequence):
        position = match.start()
        stops[position % 3].append(position)
    return (starts, stops)

@lru_cache(maxsize=100000)
def find_longest_complete_orfs(sequence):
    sequence = normalize_dna(sequence)
    if not sequence or set(sequence) - VALID_DNA_BASES:
        return ()
    all_starts, all_stops = _codon_positions_by_frame(sequence)
    selected_orfs = []
    for frame in range(3):
        frame_starts = all_starts[frame]
        frame_stops = all_stops[frame]
        if not frame_starts or not frame_stops:
            continue
        start_count = len(frame_starts)
        stop_count = len(frame_stops)
        longest_start = None
        longest_stop = None
        longest_length = -1
        start_index = 0
        stop_index = 0
        search_position = frame
        while True:
            while start_index < start_count and frame_starts[start_index] < search_position:
                start_index += 1
            if start_index == start_count:
                break
            start_nt = frame_starts[start_index]
            while stop_index < stop_count and frame_stops[stop_index] < start_nt + 3:
                stop_index += 1
            if stop_index == stop_count:
                break
            stop_nt = frame_stops[stop_index]
            protein_length = (stop_nt - start_nt) // 3
            if protein_length > longest_length:
                longest_start = start_nt
                longest_stop = stop_nt
                longest_length = protein_length
            search_position = stop_nt + 3
        if longest_start is not None:
            cds = sequence[longest_start:longest_stop + 3]
            protein = translate_atgc_codons(sequence[longest_start:longest_stop])
            selected_orfs.append(ORFResult(frame, longest_start, longest_stop, cds, protein))
    return tuple(selected_orfs)

@lru_cache(maxsize=100000)
def compare_proteins(protein_1, protein_2):
    if not protein_1 or not protein_2:
        return 0.0
    if protein_1 == protein_2:
        return 100.0
    score = alignment_score(protein_1, protein_2, protein_aligner)
    return score / max(len(protein_1), len(protein_2)) * 100.0

def _similarity_upper_bound(protein_length, target_length):
    if protein_length <= 0 or target_length <= 0:
        return 100.0
    longer = max(protein_length, target_length)
    shorter = min(protein_length, target_length)
    return (2 * shorter - longer) / longer * 100.0

def _select_best_frame(frame_orfs, similarity_fn, target_length):
    candidates = []
    for orf in frame_orfs:
        protein_length = len(orf.protein)
        bound_key = (_similarity_upper_bound(protein_length, target_length), protein_length, -orf.start_nt)
        candidates.append((bound_key, orf))
    candidates.sort(key=lambda item: item[0], reverse=True)

    selected_orf = None
    selected_key = None
    target_score = -1.0
    for bound_key, orf in candidates:
        if selected_key is not None and bound_key <= selected_key:
            continue
        similarity = similarity_fn(orf.protein)
        current_key = (similarity, len(orf.protein), -orf.start_nt)
        if selected_key is None or current_key > selected_key:
            selected_orf = orf
            selected_key = current_key
            target_score = similarity
    return (target_score, selected_orf)

def score_replicate(sequence, target_protein):
    frame_orfs = find_longest_complete_orfs(sequence)
    if not frame_orfs:
        return None
    target_score, selected_orf = _select_best_frame(frame_orfs, lambda protein: compare_proteins(protein, target_protein), len(target_protein))
    return (target_score, selected_orf, frame_orfs)

def _proc_init():
    os.environ.setdefault('OMP_NUM_THREADS', '1')
    os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
    os.environ.setdefault('MKL_NUM_THREADS', '1')
    os.environ.setdefault('VECLIB_MAXIMUM_THREADS', '1')
    os.environ.setdefault('NUMEXPR_NUM_THREADS', '1')
    global _WORKER_ALIGNER
    _WORKER_ALIGNER = Align.PairwiseAligner()
    _WORKER_ALIGNER.mode = 'global'
    _worker_target_similarity.cache_clear()
    find_longest_complete_orfs.cache_clear()

@lru_cache(maxsize=100000)
def _worker_target_similarity(target_protein, protein):
    if not protein or not target_protein:
        return 0.0
    if protein == target_protein:
        return 100.0
    score = alignment_score(protein, target_protein, _WORKER_ALIGNER)
    return score / max(len(protein), len(target_protein)) * 100.0

def _score_mutated_batch_worker(batch, target_protein, case_index, cycle_number, clear_on_case_change=True, stop_event=None):
    results = []
    sequence_cache = {}
    global _worker_last_cache_clear_cycle, _worker_current_case_index
    if clear_on_case_change and case_index != _worker_current_case_index:
        find_longest_complete_orfs.cache_clear()
        _worker_target_similarity.cache_clear()
        _worker_current_case_index = case_index
        _worker_last_cache_clear_cycle = 0
    elif cycle_number - _worker_last_cache_clear_cycle >= WORKER_CACHE_CLEAR_INTERVAL:
        find_longest_complete_orfs.cache_clear()
        _worker_target_similarity.cache_clear()
        _worker_last_cache_clear_cycle = cycle_number
    target_similarity = lambda protein: _worker_target_similarity(target_protein, protein)
    for result_index, (rep_seq, parent_seq) in enumerate(batch):
        if result_index % CANCEL_CHECK_INTERVAL == 0 and stop_event is not None and stop_event.is_set():
            break
        cached = sequence_cache.get(rep_seq)
        if cached is None and rep_seq not in sequence_cache:
            frame_orfs = find_longest_complete_orfs(rep_seq)
            if not frame_orfs:
                sequence_cache[rep_seq] = None
                continue
            target_score, selected_orf = _select_best_frame(frame_orfs, target_similarity, len(target_protein))
            cached = (target_score, selected_orf, frame_orfs)
            sequence_cache[rep_seq] = cached
        if cached is not None:
            target_score, selected_orf, frame_orfs = cached
            results.append((rep_seq, parent_seq, target_score, selected_orf, frame_orfs))
    return results

def _load_one_fasta(file_path):
    try:
        with open(file_path, 'r', encoding='utf-8') as handle:
            for record in SeqIO.parse(handle, 'fasta'):
                return normalize_dna(record.seq)
        print('No FASTA records found:', file_path)
    except FileNotFoundError:
        print('File not found:', file_path)
    return None

def load_sequence_from_fasta(file_path: Union[str, List[str], Tuple[str, ...]], *, directional: bool=False, skip_identical_seq: bool=True):
    if not isinstance(file_path, (list, tuple)):
        return _load_one_fasta(file_path)
    paths = list(dict.fromkeys(file_path))
    valid = [(path, _load_one_fasta(path)) for path in paths]
    valid = [(path, sequence) for path, sequence in valid if sequence]
    if len(valid) < 2:
        return []
    pair_iterator = permutations(valid, 2) if directional else combinations(valid, 2)
    cases = []
    for (path_1, sequence_1), (path_2, sequence_2) in pair_iterator:
        if skip_identical_seq and sequence_1 == sequence_2:
            continue
        cases.append((path_1, sequence_1, path_2, sequence_2))
    return cases

def _draw_mutated_replicate_count(num_replications, mutation_probability):
    if mutation_probability <= 0.0:
        return 0
    if mutation_probability >= 1.0:
        return num_replications
    binomialvariate = getattr(random, 'binomialvariate', None)
    if binomialvariate is not None:
        return binomialvariate(num_replications, mutation_probability)
    return sum((1 for _ in range(num_replications) if random.random() < mutation_probability))

def replicate_sequence_counted(sequence, num_replications, mutation_rate, sub_ratio, indel_ratio, tran_ratio, transv_ratio, stop_event=None):
    bases = b'ATCG'
    sequence_length = len(sequence)
    if num_replications <= 0:
        return ([], 0, 0)
    if mutation_rate <= 0.0 or sequence_length == 0:
        return ([], num_replications, num_replications)

    use_skip_sampling = 0.0 < mutation_rate < 1.0
    log_one_minus_rate = math.log1p(-mutation_rate) if use_skip_sampling else 0.0

    def next_skip():
        return int(math.log(1.0 - random.random()) / log_one_minus_rate)

    if use_skip_sampling:
        unchanged_probability = math.exp(sequence_length * log_one_minus_rate)
        mutated_target = _draw_mutated_replicate_count(num_replications, 1.0 - unchanged_probability)
    else:
        unchanged_probability = 0.0
        mutated_target = num_replications

    def first_mutated_position():
        if not use_skip_sampling:
            return 0
        uniform = random.random()
        position = int(math.log(1.0 - uniform * (1.0 - unchanged_probability)) / log_one_minus_rate)
        return position if position < sequence_length else sequence_length - 1

    built_sequences = []
    attempted = num_replications
    for replication_index in range(mutated_target):
        if replication_index % CANCEL_CHECK_INTERVAL == 0 and stop_event is not None and stop_event.is_set():
            attempted = replication_index + (num_replications - mutated_target)
            break
        position = first_mutated_position()
        replicated_sequence = bytearray(sequence, 'ascii')
        while position < len(replicated_sequence):
            mutation_type = random.choices(['substitution', 'indel'], weights=[sub_ratio, indel_ratio])[0]
            if mutation_type == 'substitution':
                substitution_type = random.choices(['transition', 'transversion'], weights=[tran_ratio, transv_ratio])[0]
                replicated_sequence[position:position + 1] = mutate_base_by_type(replicated_sequence[position:position + 1], substitution_type)
                position += 1
            elif random.random() < 0.5:
                replicated_sequence.insert(position, random.choice(bases))
                position += 1
            else:
                deletion_length = random.randint(1, min(3, len(replicated_sequence) - position))
                del replicated_sequence[position:position + deletion_length]
            if use_skip_sampling:
                position += next_skip()
        built_sequences.append(replicated_sequence.decode('ascii'))
    return (built_sequences, attempted - len(built_sequences), attempted)

def replicate_sequence(sequence, num_replications, mutation_rate, sub_ratio, indel_ratio, tran_ratio, transv_ratio, stop_event=None):
    built, unchanged_count, _attempted = replicate_sequence_counted(
        sequence, num_replications, mutation_rate, sub_ratio, indel_ratio, tran_ratio, transv_ratio,
        stop_event=stop_event,
    )
    return built + [sequence] * unchanged_count

def generate_replicate_batch(parent_seq, num_replications, mutation_args, stop_event=None):
    built, unchanged_count, attempted = replicate_sequence_counted(parent_seq, num_replications, stop_event=stop_event, **mutation_args)
    mutated = [rep_seq for rep_seq in built if rep_seq != parent_seq]
    unchanged_count += len(built) - len(mutated)
    return (mutated, unchanged_count, attempted)

def mutate_base_by_type(base, mutation_kind):
    base_text = base.decode('ascii')
    if mutation_kind == 'transition':
        mutated = TRANSITION_MAP.get(base_text, base_text)
    elif mutation_kind == 'transversion':
        mutated = random.choice(TRANSVERSION_MAP.get(base_text, (base_text,)))
    else:
        mutated = base_text
    return mutated.encode('ascii')

def append_simulation_result_to_csv(file_path, input_seq, final_seq, final_protein):
    input_protein = translate_complete_cds(input_seq)
    file_exists = os.path.isfile(file_path)
    with open(file_path, 'a', newline='', encoding='utf-8') as csv_file:
        writer = csv.writer(csv_file)
        if not file_exists:
            writer.writerow(['Input_DNA', 'Best_DNA', 'Input_Protein', 'Best_Protein'])
        writer.writerow([input_seq, final_seq, input_protein, final_protein])

def plot_similarity_graph(cycle_data, case_folder='.'):
    cycles = [item[0] for item in cycle_data]
    target_max = [item[1] for item in cycle_data]
    target_min = [item[2] for item in cycle_data]
    input_max = [item[3] for item in cycle_data]
    input_min = [item[4] for item in cycle_data]
    target_err_lower = [target_max[index] - target_min[index] for index in range(len(cycles))]
    input_err_lower = [input_max[index] - input_min[index] for index in range(len(cycles))]
    zero_error = [0] * len(cycles)
    fig, ax = plt.subplots()
    ax.errorbar(cycles, target_max, yerr=[target_err_lower, zero_error], fmt='-', capsize=2, label='Target Similarity (Max/Min)', ecolor='gray')
    ax.errorbar(cycles, input_max, yerr=[input_err_lower, zero_error], fmt='-', capsize=2, label='Input Similarity (Max/Min)', ecolor='gray')
    ax.set_xlabel('Cycle')
    ax.set_ylabel('Similarity (%)')
    ax.set_title('Similarity Trend Across Cycles')
    min_y = min(min(target_min), min(input_min))
    max_y = max(max(target_max), max(input_max))
    ax.set_ylim(max(0, min_y - 2), min(100, max_y + 2))
    ax.grid(True)
    ax.legend()
    fig.tight_layout()
    save_path = os.path.join(case_folder, 'similarity_trend.png')
    fig.savefig(save_path, dpi=300)
    plt.close(fig)

def _append_cycle_best_summary(summary_csv_path, case_tag, cycle_index, best_similarity_percent, input_name='', target_name=''):
    os.makedirs(os.path.dirname(summary_csv_path), exist_ok=True)
    file_exists = os.path.isfile(summary_csv_path)
    similarity = float(best_similarity_percent or 0.0)
    distance = round(1.0 - similarity / 100.0, 6)
    with open(summary_csv_path, 'a', newline='', encoding='utf-8') as csv_file:
        writer = csv.writer(csv_file)
        if not file_exists:
            writer.writerow(['CaseTag', 'Cycle', 'InputName', 'TargetName', 'BestSimilarityPercent', 'Distance'])
        writer.writerow([case_tag, cycle_index, (input_name or '').strip(), (target_name or '').strip(), f'{similarity:.6f}', f'{distance:.6f}'])

class CycleGate:

    def __init__(self, parties, on_cycle_done=None):
        self._condition = threading.Condition()
        self._parties = max(0, parties)
        self._arrived = 0
        self._generation = 0
        self._on_cycle_done = on_cycle_done
        self._open = True

    def leave(self):
        with self._condition:
            self._parties = max(0, self._parties - 1)
            if self._open and self._parties and self._arrived >= self._parties:
                self._release(None)

    def arrive(self, cycle):
        with self._condition:
            if not self._open or self._parties <= 1:
                if self._open and self._parties <= 1 and self._on_cycle_done:
                    self._call_back(cycle)
                return
            self._arrived += 1
            if self._arrived >= self._parties:
                self._release(cycle)
                return
            generation = self._generation
            while self._open and generation == self._generation:
                self._condition.wait(1.0)

    def disable(self):
        with self._condition:
            self._open = False
            self._condition.notify_all()

    def _release(self, cycle):
        self._arrived = 0
        self._generation += 1
        if cycle is not None:
            self._call_back(cycle)
        self._condition.notify_all()

    def _call_back(self, cycle):
        if not self._on_cycle_done:
            return
        try:
            self._on_cycle_done(cycle)
        except Exception:
            pass

def simulate_multiple_cycles(cases, num_cycles, num_replications_per_cycle, mutation_rate, sub_ratio, indel_ratio, tran_ratio, transv_ratio, queue=None, output_folder='.', top_k=1, mutation_rate_str=None, build_nj_tree=None, max_workers=None, max_concurrent_cases=None, stop_event=None):
    if build_nj_tree is None:
        build_nj_tree = AUTO_BUILD_NJ_TREE

    if max_workers is None:
        max_workers = MAX_WORKERS_DEFAULT
    max_workers = max(1, min(int(max_workers), (os.cpu_count() or 1)))

    if max_concurrent_cases is None:
        max_concurrent_cases = MAX_CONCURRENT_CASES_DEFAULT
    max_concurrent_cases = max(1, min(int(max_concurrent_cases), len(cases)))
    clear_worker_cache_on_case_change = max_concurrent_cases == 1

    if not (isinstance(cases, (list, tuple)) and cases and isinstance(cases[0], (list, tuple)) and (len(cases[0]) == 4)):
        raise ValueError('cases must be a non-empty list of (path1, seq1, path2, seq2).')

    def sanitize(name):
        return re.sub('[^A-Za-z0-9._-]+', '_', name)[:120]
    timestamp = datetime.now().strftime('%Y-%m-%d_%H%M%S')
    result_folder = os.path.join(output_folder, timestamp)
    os.makedirs(result_folder, exist_ok=True)
    if queue:
        queue.put(('result_folder', result_folder))
    total_cases = len(cases)
    total_cycles_all = total_cases * num_cycles
    overall_done = 0
    cases_running = 0
    cases_finished = 0
    progress_marks_shown = 0
    any_skipped = False
    overall_status = 'completed'

    log_lock = threading.Lock()
    progress_lock = threading.Lock()
    summary_lock = threading.Lock()
    plot_lock = threading.Lock()

    ordered_screen_log = total_cases > 1
    case_log_buffers = {index: [] for index in range(1, total_cases + 1)}
    case_log_done = set()
    next_case_to_emit = 1

    def _emit_locked(full_message):
        if queue:
            queue.put(('log', full_message))
        else:
            print(full_message)
        with open(os.path.join(result_folder, 'simulation_log.txt'), 'a', encoding='utf-8') as log_file:
            log_file.write(full_message + '\n')

    def _flush_ready_locked():
        nonlocal next_case_to_emit
        while next_case_to_emit <= total_cases:
            buffered = case_log_buffers[next_case_to_emit]
            for full_message in buffered:
                _emit_locked(full_message)
            buffered.clear()
            if next_case_to_emit in case_log_done:
                next_case_to_emit += 1
            else:
                break

    def mark_case_log_finished(case_index):
        with log_lock:
            case_log_done.add(case_index)
            _flush_ready_locked()

    def flush_all_case_logs():
        with log_lock:
            case_log_done.update(range(1, total_cases + 1))
            _flush_ready_locked()

    def log(message, case_log_path=None, shared=True, case_index=None):
        now = datetime.now().strftime('[%Y-%m-%d %H:%M:%S]')
        full_message = f'{now} {message}'
        with log_lock:
            if shared:
                if ordered_screen_log and case_index is not None:
                    case_log_buffers[case_index].append(full_message)
                    _flush_ready_locked()
                else:
                    _emit_locked(full_message)
            if case_log_path:
                try:
                    with open(case_log_path, 'a', encoding='utf-8') as case_log_file:
                        case_log_file.write(full_message + '\n')
                except OSError:
                    pass

    shared_log = log

    overall_progress_reports = 10

    def update_progress(increment=1):
        nonlocal overall_done, progress_marks_shown
        announce = None
        with progress_lock:
            overall_done += increment
            done_now = overall_done
            if total_cases > 1 and total_cycles_all:
                mark = done_now * overall_progress_reports // total_cycles_all
                if mark > progress_marks_shown and done_now < total_cycles_all:
                    progress_marks_shown = mark
                    announce = (done_now, cases_finished, cases_running)
        if announce is not None:
            done_now_value, finished, running = announce
            log(f'Overall progress: {done_now_value}/{total_cycles_all} cycle steps '
                f'({done_now_value * 100 // total_cycles_all}%), '
                f'{finished}/{total_cases} case(s) finished, {running} running.')
        if queue:
            queue.put(('overall_progress', (done_now, total_cycles_all)))

    def report_case_progress(case_index, input_name, target_name, cycle, best, status):
        if not queue:
            return
        queue.put(('case_progress', {
            'index': case_index,
            'input': input_name,
            'target': target_name,
            'cycle': cycle,
            'total': num_cycles,
            'best': best,
            'status': status,
        }))

    def note_case_started():
        nonlocal cases_running
        with progress_lock:
            cases_running += 1

    def note_case_finished():
        nonlocal cases_running, cases_finished
        with progress_lock:
            cases_running = max(0, cases_running - 1)
            cases_finished += 1

    def run_one_case(executor, case_input_seq, case_target_seq, case_tag, case_index, case_input_name, case_target_name, case_input_file, case_target_file):
        case_folder = os.path.join(result_folder, case_tag)
        os.makedirs(case_folder, exist_ok=True)
        case_log_path = os.path.join(case_folder, 'case_log.txt')
        cases_overlap = max_concurrent_cases > 1
        case_prefix = f'[c{case_index:03d}] ' if cases_overlap else ''
        progress_log_interval = max(1, num_cycles // 10)

        def log(message):
            shared_log(f'{case_prefix}{message}', case_log_path=case_log_path, case_index=case_index)

        def log_detail(message):
            shared_log(f'{case_prefix}{message}', case_log_path=case_log_path,
                       shared=(total_cases == 1), case_index=case_index)
        settings_info = f"""
Simulation started
------------------------- Setting Information -------------------------
○ Start File: {case_input_file}
○ Target File: {case_target_file}
○ Mutation Rate: {mutation_rate_str}
○ Substitution : INDEL = {sub_ratio} : {indel_ratio}
○ Transition : Transversion = {tran_ratio} : {transv_ratio}
○ Number of Cycles: {num_cycles}
○ Number of Replications per Cycle: {num_replications_per_cycle}
○ Top-N selection: {top_k}
○ Alignment Backend: {ALIGNMENT_BACKEND}
○ Worker Processes: {max_workers} (of {os.cpu_count()} cores)
○ Concurrent Cases: {max_concurrent_cases}
○ NJ Tree After Simulation: {'on' if build_nj_tree else 'off'}
○ Input Sequence Length: {len(normalize_dna(case_input_seq))} nt
○ Target Sequence Length: {len(normalize_dna(case_target_seq))} nt
------------------------------------------------------------------------
"""
        log_detail(settings_info.strip())
        input_valid, input_message, normalized_input = validate_complete_cds(case_input_seq)
        if not input_valid:
            log(f'❌ Invalid input CDS; case skipped: {input_message}')
            update_progress(num_cycles)
            return 'skipped'
        target_valid, target_message, normalized_target = validate_complete_cds(case_target_seq)
        if not target_valid:
            log(f'❌ Invalid target CDS; case skipped: {target_message}')
            update_progress(num_cycles)
            return 'skipped'
        case_input_seq = normalized_input
        case_target_seq = normalized_target
        prot_initial = translate_complete_cds(case_input_seq)
        target_protein = translate_complete_cds(case_target_seq)
        log_detail(f'✅ Input CDS validation passed. {input_message}')
        log_detail(f'✅ Target CDS validation passed. {target_message}')
        baseline_similarity = compare_proteins(prot_initial, target_protein)
        summary_csv = os.path.join(result_folder, 'best_summary_cycles.csv')
        with summary_lock:
            _append_cycle_best_summary(summary_csv, case_tag, 0, baseline_similarity, input_name=case_input_name, target_name=case_target_name)
        log_detail(f'[Cycle 0] Raw pair similarity: {baseline_similarity:.2f}%')
        mutation_args = {'mutation_rate': mutation_rate, 'sub_ratio': sub_ratio, 'indel_ratio': indel_ratio, 'tran_ratio': tran_ratio, 'transv_ratio': transv_ratio}
        current_input_sequences = [(case_input_seq, None)]
        best_similarity = -1.0
        best_replicate = None
        best_replicate_protein = None
        unchanged_selected_count = 0
        cycle_data = []
        cycles_run = 0
        simulation_status = 'completed'
        csv_path = os.path.join(case_folder, 'cycle_results.csv')
        try:
            with open(csv_path, 'w', newline='', encoding='utf-8') as csv_file:
                writer = csv.writer(csv_file)
                writer.writerow(['Cycle', 'InputSequence', 'SelectedSequence', 'InputProteinSimilarity', 'StepwiseProteinSimilarity', 'TargetProteinSimilarity', 'InputProteinSequence', 'SelectedProteinSequence', 'SelectedFrame', 'ORFStartNt', 'ORFStopNt', 'SelectedProteinLengthAA', 'ValidFrameCount'])
                for cycle in range(num_cycles):
                    if stop_event is not None and stop_event.is_set():
                        simulation_status = 'cancelled'
                        break
                    scored = []
                    mutated_replicates = []
                    parent_score_cache = {}
                    unchanged_counts = {}
                    generation_futures = {}
                    planned_replicates = max(1, len(current_input_sequences)) * num_replications_per_cycle
                    generation_batch_size = max(
                        GENERATION_BATCH_SIZE,
                        -(-planned_replicates // max(1, max_workers * 2)),
                    )
                    for parent_index, (sequence, _) in enumerate(current_input_sequences):
                        if stop_event is not None and stop_event.is_set():
                            simulation_status = 'cancelled'
                            break
                        if sequence not in parent_score_cache:
                            parent_score_cache[sequence] = score_replicate(sequence, target_protein)
                        remaining_replications = num_replications_per_cycle
                        generation_batch_index = 0
                        while remaining_replications > 0:
                            if stop_event is not None and stop_event.is_set():
                                simulation_status = 'cancelled'
                                break
                            replication_count = min(generation_batch_size, remaining_replications)
                            future = executor.submit(generate_replicate_batch, sequence, replication_count, mutation_args, stop_event)
                            generation_futures[future] = (sequence, parent_index, generation_batch_index)
                            remaining_replications -= replication_count
                            generation_batch_index += 1
                    if simulation_status == 'cancelled':
                        break
                    for future in as_completed(generation_futures):
                        if stop_event is not None and stop_event.is_set():
                            for pending_future in generation_futures:
                                pending_future.cancel()
                            break
                        parent_sequence, parent_index, batch_index = generation_futures[future]
                        try:
                            batch_mutated, unchanged_count, _ = future.result()
                            mutated_replicates.extend(((rep_seq, parent_sequence) for rep_seq in batch_mutated))
                            unchanged_counts[parent_sequence] = unchanged_counts.get(parent_sequence, 0) + unchanged_count
                        except Exception as error:
                            log(f'⚠️ Error in replicate-generation batch {parent_index}-{batch_index}: {error}')
                    if stop_event is not None and stop_event.is_set():
                        simulation_status = 'cancelled'
                        break
                    for parent_sequence, unchanged_count in unchanged_counts.items():
                        parent_result = parent_score_cache.get(parent_sequence)
                        if parent_result is None:
                            continue
                        target_score, selected_orf, frame_orfs = parent_result
                        for _ in range(min(unchanged_count, top_k)):
                            scored.append((parent_sequence, parent_sequence, target_score, selected_orf, frame_orfs))
                    log_detail(f'[Cycle {cycle + 1}] Mutated replicates: {len(mutated_replicates)}')
                    score_batch_size = min(
                        SCORE_BATCH_SIZE,
                        max(MIN_SCORE_BATCH_SIZE, -(-len(mutated_replicates) // max(1, max_workers))),
                    )
                    score_batches = [mutated_replicates[start:start + score_batch_size] for start in range(0, len(mutated_replicates), score_batch_size)]
                    scoring_futures = {executor.submit(_score_mutated_batch_worker, batch, target_protein, case_index, cycle + 1, clear_worker_cache_on_case_change, stop_event): batch_index for batch_index, batch in enumerate(score_batches)}
                    for future in as_completed(scoring_futures):
                        if stop_event is not None and stop_event.is_set():
                            for pending_future in scoring_futures:
                                pending_future.cancel()
                            break
                        try:
                            scored.extend(future.result())
                        except Exception as error:
                            batch_index = scoring_futures[future]
                            log(f'⚠️ Error in scoring batch {batch_index}: {error}')
                    if stop_event is not None and stop_event.is_set():
                        simulation_status = 'cancelled'
                        break
                    if not scored:
                        log(f'⚠️ No valid ORF-containing replicates were found in cycle {cycle + 1}.')
                        simulation_status = 'no_scored_results'
                        break
                    cycles_run += 1
                    top = heapq.nlargest(top_k, scored, key=lambda item: item[2])
                    current_input_sequences = [(item[0], item[1]) for item in top]
                    if (cycle + 1) % 10 == 0:
                        best_cycle_item = max(top, key=lambda item: item[2])
                        with open(os.path.join(case_folder, 'best_replicates.fasta'), 'a', encoding='utf-8') as fasta_file:
                            fasta_file.write(f'>Cycle{cycle + 1}_best_replicate_sim{best_cycle_item[2]:.2f}\n')
                            fasta_file.write(best_cycle_item[0] + '\n\n')
                    similarities = [item[2] for item in top]
                    log_detail(f'[Cycle {cycle + 1}] Top {top_k} Similarity Range: {min(similarities):.2f}% ~ {max(similarities):.2f}%')
                    input_similarities = []
                    for rep_seq, parent_seq, target_score, selected_orf, frame_orfs in top:
                        output_protein = selected_orf.protein
                        parent_orfs = find_longest_complete_orfs(parent_seq) if parent_seq else ()
                        if parent_orfs:
                            parent_orf, stepwise_score = max(((orf, compare_proteins(output_protein, orf.protein)) for orf in parent_orfs), key=lambda item: item[1])
                            parent_protein = parent_orf.protein
                        else:
                            parent_protein = translate_complete_cds(parent_seq) if parent_seq else prot_initial
                            stepwise_score = compare_proteins(output_protein, parent_protein)
                        input_similarity = compare_proteins(output_protein, prot_initial)
                        input_similarities.append(input_similarity)
                        writer.writerow([cycle + 1, parent_seq if parent_seq else rep_seq, rep_seq, f'{input_similarity:.2f}%', f'{stepwise_score:.2f}%', f'{target_score:.2f}%', parent_protein, output_protein, selected_orf.frame, selected_orf.start_nt + 1, selected_orf.stop_nt + 3, len(output_protein), len(frame_orfs)])
                        if target_score > best_similarity:
                            best_similarity = target_score
                            best_replicate = rep_seq
                            best_replicate_protein = output_protein
                    target_similarities = [item[2] for item in top]
                    cycle_data.append((cycle + 1, max(target_similarities), min(target_similarities), max(input_similarities), min(input_similarities)))
                    with summary_lock:
                        _append_cycle_best_summary(summary_csv, case_tag, cycle + 1, max(target_similarities), input_name=case_input_name, target_name=case_target_name)
                    unchanged_count = sum((1 for rep_seq, parent_seq in current_input_sequences if rep_seq == parent_seq))
                    unchanged_selected_count += unchanged_count
                    log_detail(f'[Cycle {cycle + 1}] ✅ Best similarity so far: {best_similarity:.2f}%')
                    if (cycle + 1) % progress_log_interval == 0 or cycle + 1 == num_cycles:
                        log(f'Cycle {cycle + 1}/{num_cycles}, best {best_similarity:.2f}%')
                    report_case_progress(case_index, case_input_name, case_target_name,
                                         cycle + 1, best_similarity, 'running')
                    update_progress()
                    if cycle_gate is not None:
                        cycle_gate.arrive(cycle + 1)
                    if (cycle + 1) % 100 == 0:
                        validate_complete_cds.cache_clear()
                        translate_complete_cds.cache_clear()
                        find_longest_complete_orfs.cache_clear()
                        compare_proteins.cache_clear()
                        gc.collect()
                        log_detail('Cache cleared (every 100 cycles)')
                    scored = None
                    mutated_replicates = None
                    parent_score_cache = None
        finally:
            pass
        if simulation_status == 'cancelled':
            log('🛑 Simulation was manually stopped.')
        elif simulation_status == 'no_scored_results':
            log('⚠️ Simulation stopped because no valid scored replicates were available.')
        else:
            log('✅ Simulation completed normally.')
        if cycle_data:
            try:
                with plot_lock:
                    plot_similarity_graph(cycle_data, case_folder)
            except Exception as error:
                log(f'⚠️ Failed to generate similarity graph: {error}')
        if best_replicate and best_replicate_protein:
            try:
                append_simulation_result_to_csv(os.path.join(case_folder, 'Final_best_replicate.csv'), case_input_seq, best_replicate, best_replicate_protein)
                log_detail('Final best replicate saved')
            except Exception as error:
                log(f'⚠️ Failed to save final best replicate: {error}')
        else:
            log('No overall best replicate found.')
        validate_complete_cds.cache_clear()
        translate_complete_cds.cache_clear()
        find_longest_complete_orfs.cache_clear()
        compare_proteins.cache_clear()
        gc.collect()
        log_detail('Cache cleared (end of case)')
        return simulation_status
    worker_pool = ProcessPoolExecutor(max_workers=max_workers, initializer=_proc_init)
    status_lock = threading.Lock()
    case_times = {}

    summary_csv_path = os.path.join(result_folder, 'best_summary_cycles.csv')
    nj_tree_folder = os.path.join(result_folder, 'NJ_tree')
    live_tree = bool(build_nj_tree) and total_cases > 1 and max_concurrent_cases >= total_cases
    tree_request_queue = ThreadQueue() if live_tree else None

    def tree_log(message):
        if str(message).startswith('⚠️'):
            log(f'NJ tree: {message}')

    def request_live_tree(cycle):
        if tree_request_queue is None:
            return
        if cycle % NJ_TREE_CYCLE_INTERVAL and cycle != num_cycles:
            return
        tree_request_queue.put(cycle)

    def live_tree_worker():
        import nj_tree
        while True:
            cycle = tree_request_queue.get()
            if cycle is None:
                return
            stop_after = False
            while True:
                try:
                    newer = tree_request_queue.get_nowait()
                except Empty:
                    break
                if newer is None:
                    stop_after = True
                    break
                cycle = newer
            try:
                saved = nj_tree.build_nj_trees(
                    summary_csv_path,
                    out_dir=nj_tree_folder,
                    log=tree_log,
                    only_cycles=[cycle],
                    skip_existing=True,
                    make_animation=False,
                )
                if saved:
                    log(f'NJ tree updated (cycle {cycle})')
                    if queue:
                        queue.put(('nj_tree', nj_tree_folder))
            except Exception as error:
                log(f'⚠️ NJ tree could not be drawn at cycle {cycle}: {error}')
            if stop_after:
                return

    cycle_gate = CycleGate(total_cases, on_cycle_done=request_live_tree) if live_tree else None

    def log_case_timeline():
        with status_lock:
            timings = sorted(case_times.items())
        if not timings:
            return
        lines = ['Case timeline (wall clock):']
        for index, (started, finished) in timings:
            lines.append(
                f"  case {index:>3}  {started.strftime('%H:%M:%S')} → {finished.strftime('%H:%M:%S')}"
                f'  ({(finished - started).total_seconds():.1f} s)'
            )
        events = []
        for _index, (started, finished) in timings:
            events.append((started, 1))
            events.append((finished, 0))
        events.sort(key=lambda event: (event[0], event[1]))
        running = peak = 0
        for _moment, kind in events:
            running += 1 if kind else -1
            peak = max(peak, running)
        lines.append(
            f'Cases that actually overlapped: up to {peak} at a time '
            f'(limit was {max_concurrent_cases}).'
        )
        log('\n'.join(lines))

    def run_case_entry(case_index, path_1, sequence_1, path_2, sequence_2):
        try:
            return _run_case_entry(case_index, path_1, sequence_1, path_2, sequence_2)
        finally:
            if cycle_gate is not None:
                cycle_gate.leave()
            mark_case_log_finished(case_index)

    def _run_case_entry(case_index, path_1, sequence_1, path_2, sequence_2):
        if stop_event is not None and stop_event.is_set():
            return 'cancelled'
        case_started_at = datetime.now()
        input_file = os.path.basename(path_1)
        target_file = os.path.basename(path_2)
        input_name = os.path.splitext(input_file)[0]
        target_name = os.path.splitext(target_file)[0]
        case_tag = f'case{case_index:03d}__{sanitize(os.path.basename(path_1))}__VS__{sanitize(os.path.basename(path_2))}'
        start_prefix = f'[c{case_index:03d}] ' if max_concurrent_cases > 1 else ''
        case_log_path = os.path.join(result_folder, case_tag, 'case_log.txt')
        try:
            os.makedirs(os.path.dirname(case_log_path), exist_ok=True)
        except OSError:
            pass
        log(f'{start_prefix}===== CASE START: ({case_index}/{total_cases}) {case_tag} =====',
            case_log_path=case_log_path, shared=(total_cases == 1), case_index=case_index)
        note_case_started()
        report_case_progress(case_index, input_name, target_name, 0, None, 'running')
        if queue:
            queue.put(('case_start', {'index': case_index, 'total_cases': total_cases, 'input_file': input_file, 'target_file': target_file}))
        with progress_lock:
            case_progress_start = overall_done
        try:
            case_status = run_one_case(worker_pool, sequence_1, sequence_2, case_tag, case_index, input_name, target_name, input_file, target_file)
        except Exception as error:
            if stop_event is not None and stop_event.is_set():
                case_status = 'cancelled'
            else:
                case_status = 'skipped'
                log(f'❌ Unhandled error in {case_tag}; case skipped: {error}', case_index=case_index)
                with progress_lock:
                    completed_in_case = overall_done - case_progress_start
                update_progress(max(0, num_cycles - completed_in_case))
        case_finished_at = datetime.now()
        with status_lock:
            case_times[case_index] = (case_started_at, case_finished_at)
        case_prefix = f'[c{case_index:03d}] ' if max_concurrent_cases > 1 else ''
        log(
            f'{case_prefix}===== CASE END: ({case_index}/{total_cases}) status={case_status}, '
            f"ran {case_started_at.strftime('%H:%M:%S')} → {case_finished_at.strftime('%H:%M:%S')} "
            f'({(case_finished_at - case_started_at).total_seconds():.1f} s) =====',
            case_index=case_index
        )
        note_case_finished()
        report_case_progress(case_index, input_name, target_name, None, None, case_status)
        if queue:
            queue.put(('case_done', {'index': case_index, 'status': case_status}))
        return case_status

    try:
        log(f'Running {total_cases} case(s), up to {max_concurrent_cases} at a time, on {max_workers} worker process(es).')
        if live_tree:
            log(f'All cases run side by side, so an NJ tree is drawn every {NJ_TREE_CYCLE_INTERVAL} cycles during the run.')
            tree_drawer = threading.Thread(target=live_tree_worker, name='nj-tree', daemon=True)
            tree_drawer.start()
        else:
            tree_drawer = None
        case_runner = ThreadPoolExecutor(max_workers=max_concurrent_cases, thread_name_prefix='case')
        try:
            case_futures = [case_runner.submit(run_case_entry, index, *case) for index, case in enumerate(cases, 1)]
            for case_future in as_completed(case_futures):
                try:
                    case_status = case_future.result()
                except Exception as error:
                    case_status = 'skipped'
                    log(f'❌ Unhandled error while running a case: {error}')
                with status_lock:
                    if case_status == 'cancelled':
                        overall_status = 'cancelled'
                    elif case_status == 'skipped':
                        any_skipped = True
                if overall_status == 'cancelled':
                    if cycle_gate is not None:
                        cycle_gate.disable()
                    for pending in case_futures:
                        pending.cancel()
        finally:
            case_runner.shutdown(wait=True)
            if cycle_gate is not None:
                cycle_gate.disable()
            if tree_drawer is not None:
                tree_request_queue.put(None)
                tree_drawer.join(timeout=120)
            flush_all_case_logs()
            log_case_timeline()
    finally:
        try:
            worker_pool.shutdown(wait=True, cancel_futures=True)
        except TypeError:
            worker_pool.shutdown(wait=True)
        except Exception as error:
            log(f'⚠️ Failed to shut down worker pool cleanly: {error}')

    if overall_status != 'cancelled' and any_skipped:
        overall_status = 'completed_with_skips'
    log(f'Pairwise simulation finished: status={overall_status}, completed_cycle_steps={overall_done}/{total_cycles_all}')

    if build_nj_tree:
        if overall_status == 'cancelled':
            log('Run was stopped; drawing the NJ tree from the cycles every case finished.')
        summary_csv = os.path.join(result_folder, 'best_summary_cycles.csv')
        if not os.path.isfile(summary_csv):
            log('⚠️ NJ tree skipped: best_summary_cycles.csv was not created.')
        else:
            tree_folder = os.path.join(result_folder, 'NJ_tree')
            try:
                import nj_tree
                log('Building NJ tree from best_summary_cycles.csv ...')
                saved_figures = nj_tree.build_nj_trees(
                    summary_csv,
                    out_dir=tree_folder,
                    log=log,
                    cycle_interval=NJ_TREE_CYCLE_INTERVAL,
                    max_time_points=NJ_TREE_MAX_TIME_POINTS,
                    skip_existing=True,
                )
                if saved_figures:
                    log(f'✅ NJ tree saved: {len(saved_figures)} figure(s) in {tree_folder}')
                    if queue:
                        queue.put(('nj_tree', tree_folder))
                else:
                    log('⚠️ NJ tree produced no figure.')
            except ImportError as error:
                log(f'⚠️ NJ tree skipped; a required package is missing: {error}')
            except Exception as error:
                log(f'⚠️ NJ tree could not be built: {error}')

    if queue:
        queue.put(('done', overall_status))
    return overall_status
