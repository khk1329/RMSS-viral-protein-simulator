import multiprocessing
import os
import threading
from queue import Queue

from PySide6.QtCore import QTimer, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap, QTextCursor, QValidator
from PySide6.QtWidgets import (
    QApplication,
    QDoubleSpinBox,
    QFileDialog,
    QListWidgetItem,
    QMessageBox,
    QWidget,
)

from ui.Mutation_simulator_GUI import Ui_CovSimulatorGUI
from simulation_core import load_sequence_from_fasta, simulate_multiple_cycles

MODE_SINGLE_PAIR = 0
MODE_PAIRWISE_DIRECTIONAL = 1

LOG_GEOMETRY_SINGLE = (610, 50, 511, 631)
LOG_GEOMETRY_PAIRWISE = (610, 552, 511, 180)

DEFAULT_SIMULATION_MODE = MODE_PAIRWISE_DIRECTIONAL

NJ_TREE_FILE_PREFIXES = ('NJ_rooted_midpoint',)
OPEN_TREE_BUTTON_GEOMETRY_WIDE = (610, 518, 511, 26)


class HybridSpinBox(QDoubleSpinBox):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setDecimals(18)
        self.setKeyboardTracking(False)

    def validate(self, text, position):
        try:
            float(text)
            return QValidator.Acceptable, text, position
        except ValueError:
            return QValidator.Intermediate, text, position

    def textFromValue(self, value):
        return f"{value:.15f}".rstrip("0").rstrip(".")

    def valueFromText(self, text):
        try:
            return float(text)
        except ValueError:
            return 0.0


class CovSimulator(QWidget):
    def __init__(self):
        super().__init__()
        self.ui = Ui_CovSimulatorGUI()
        self.ui.setupUi(self)

        self.closing_allowed = True
        self.process = None
        self.input_paths = []
        self.single_input_path = None
        self.single_target_path = None
        self.output_folder = None
        self.last_result_folder = None

        self.manager = multiprocessing.Manager()
        self.stop_event = self.manager.Event()
        self.process_queue = multiprocessing.Queue()
        self.gui_queue = Queue()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll_queue)
        self.timer.start(100)

        self._replace_mutation_rate_spinbox()

        self.ui.CancelBtn.hide()
        self.ui.loadInputBtn.clicked.connect(self.load_input_files)
        self.ui.chooseOutputFolderBtn.clicked.connect(self.choose_output_folder)
        self.ui.startBtn.clicked.connect(self.start_simulation_process)
        self.ui.CancelBtn.clicked.connect(self.handle_cancel)
        self.ui.simulationModeCombo.currentIndexChanged.connect(self.on_simulation_mode_changed)
        self.ui.loadSingleInputBtn.clicked.connect(self.load_single_input_file)
        self.ui.loadSingleTargetBtn.clicked.connect(self.load_single_target_file)
        self.ui.buildNjTreeCheckBox.toggled.connect(self._remember_nj_preference)

        self._setup_concurrent_cases_spinbox()
        self._setup_log_pane()
        self._setup_tree_viewer()

        self.nj_preference = self.ui.buildNjTreeCheckBox.isChecked()
        self.ui.simulationModeCombo.setCurrentIndex(DEFAULT_SIMULATION_MODE)
        self.on_simulation_mode_changed(self.ui.simulationModeCombo.currentIndex())
        
    def _setup_log_pane(self):
        self.case_board = {}
        self.log_lines = []
        self.log_pane_dirty = False
        self.ui.logOutput.setStyleSheet(
            self.ui.logOutput.styleSheet() + '\nQTextEdit{font-family: Consolas, "Courier New", monospace;}')

    def reset_log_pane(self):
        self.case_board = {}
        self.log_lines = []
        self.log_pane_dirty = True

    def _case_board_line(self, index):
        row = self.case_board[index]
        pair = f"{row['input'][:12]} -> {row['target'][:12]}"
        cycle = row.get('cycle')
        total = row.get('total')
        progress = f"{cycle}/{total}" if cycle is not None and total else '-'
        best = row.get('best')
        best_text = f'{best:.2f}%' if isinstance(best, (int, float)) and best >= 0 else '-'
        return f"c{index:03d} {pair:<30} {progress:>11}  best {best_text:>8}  {row.get('status', '')}"

    def render_log_pane(self):
        bar = self.ui.logOutput.verticalScrollBar()
        previous = bar.value()
        at_bottom = previous >= bar.maximum() - 2 and bar.maximum() > 0
        lines = []
        if self.case_board:
            finished = sum(1 for row in self.case_board.values() if row.get('status') != 'running')
            lines.append(f'--- Cases ({finished}/{len(self.case_board)} finished) ---')
            lines.extend(self._case_board_line(index) for index in sorted(self.case_board))
            lines.append('')
        lines.extend(self.log_lines[-400:])
        self.ui.logOutput.setPlainText('\n'.join(lines))
        bar.setValue(bar.maximum() if at_bottom else min(previous, bar.maximum()))
        self.log_pane_dirty = False

    def _setup_tree_viewer(self):
        self.nj_tree_folder = None
        self.nj_tree_figures = {index: [] for index in range(len(NJ_TREE_FILE_PREFIXES))}
        self.nj_tree_pixmap = None
        if len(NJ_TREE_FILE_PREFIXES) < 2:
            self.ui.njTreeStyleCombo.hide()
            self.ui.openTreeFolderBtn.setGeometry(*OPEN_TREE_BUTTON_GEOMETRY_WIDE)
        self.ui.njCycleSlider.setEnabled(False)
        self.ui.njTreeStyleCombo.setEnabled(False)
        self.ui.openTreeFolderBtn.setEnabled(False)
        self.ui.njCycleSlider.valueChanged.connect(self.show_selected_tree)
        self.ui.njTreeStyleCombo.currentIndexChanged.connect(self.on_tree_style_changed)
        self.ui.openTreeFolderBtn.clicked.connect(self.open_tree_folder)

    def clear_tree_viewer(self, message='The NJ tree appears here when the run finishes.'):
        self.nj_tree_folder = None
        self.nj_tree_figures = {index: [] for index in range(len(NJ_TREE_FILE_PREFIXES))}
        self.nj_tree_pixmap = None
        self.ui.njTreeView.setPixmap(QPixmap())
        self.ui.njTreeView.setText(message)
        self.ui.njCycleSlider.setEnabled(False)
        self.ui.njCycleSlider.setMaximum(0)
        self.ui.njTreeStyleCombo.setEnabled(False)
        self.ui.openTreeFolderBtn.setEnabled(False)
        self.ui.njCycleLabel.setText('Cycle -')

    def _collect_tree_figures(self, folder, prefix):
        found = []
        try:
            names = os.listdir(folder)
        except OSError:
            return found
        for name in names:
            if not name.startswith(prefix) or not name.lower().endswith('.png'):
                continue
            rest = name[len(prefix):-4]
            if rest.startswith('_cycle_'):
                try:
                    found.append((int(rest[len('_cycle_'):]), os.path.join(folder, name)))
                except ValueError:
                    continue
            elif rest == '':
                found.append((None, os.path.join(folder, name)))
        return sorted(found, key=lambda item: (item[0] is None, item[0]))

    def load_tree_figures(self, folder):
        figures = {index: self._collect_tree_figures(folder, prefix)
                   for index, prefix in enumerate(NJ_TREE_FILE_PREFIXES)}
        if not any(figures.values()):
            self.clear_tree_viewer('No NJ tree figure was found.')
            return
        self.nj_tree_folder = folder
        self.nj_tree_figures = figures
        self.ui.openTreeFolderBtn.setEnabled(True)
        with_figures = [index for index, found in figures.items() if found]
        self.ui.njTreeStyleCombo.setEnabled(len(with_figures) > 1)
        if not figures.get(self._tree_style_index()):
            self.ui.njTreeStyleCombo.setCurrentIndex(with_figures[0])
        self._refresh_tree_slider(select_last=True)

    def _tree_style_index(self):
        return min(self.ui.njTreeStyleCombo.currentIndex(), len(NJ_TREE_FILE_PREFIXES) - 1)

    def _refresh_tree_slider(self, select_last=False):
        figures = self.nj_tree_figures.get(self._tree_style_index(), [])
        self.ui.njCycleSlider.blockSignals(True)
        self.ui.njCycleSlider.setMaximum(max(0, len(figures) - 1))
        self.ui.njCycleSlider.setEnabled(len(figures) > 1)
        if select_last:
            self.ui.njCycleSlider.setValue(max(0, len(figures) - 1))
        else:
            self.ui.njCycleSlider.setValue(min(self.ui.njCycleSlider.value(), max(0, len(figures) - 1)))
        self.ui.njCycleSlider.blockSignals(False)
        self.show_selected_tree()

    def on_tree_style_changed(self, _index=None):
        self._refresh_tree_slider()

    def show_selected_tree(self, _value=None):
        figures = self.nj_tree_figures.get(self._tree_style_index(), [])
        if not figures:
            return
        index = min(self.ui.njCycleSlider.value(), len(figures) - 1)
        cycle, path = figures[index]
        pixmap = QPixmap(path)
        if pixmap.isNull():
            self.ui.njTreeView.setText(f'Could not read {os.path.basename(path)}')
            return
        self.nj_tree_pixmap = pixmap
        self.ui.njTreeView.setPixmap(pixmap.scaled(
            self.ui.njTreeView.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.ui.njCycleLabel.setText('Cycle -' if cycle is None else f'Cycle {cycle}')

    def open_tree_folder(self):
        if self.nj_tree_folder and os.path.isdir(self.nj_tree_folder):
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.nj_tree_folder))

    def set_controls_enabled(self, enabled):
        self.ui.loadInputBtn.setEnabled(enabled)
        self.ui.loadSingleInputBtn.setEnabled(enabled)
        self.ui.loadSingleTargetBtn.setEnabled(enabled)
        self.ui.chooseOutputFolderBtn.setEnabled(enabled)
        self.ui.startBtn.setEnabled(enabled)
        self.ui.inputfilesList.setEnabled(enabled)
        self.ui.simulationModeCombo.setEnabled(enabled)
        self.ui.concurrentCasesSpinBox.setEnabled(enabled)
        self.ui.buildNjTreeCheckBox.setEnabled(enabled)
        if enabled:
            self._refresh_mode_dependent_controls()
        
    def _replace_mutation_rate_spinbox(self):
        old_spinbox = self.ui.mutationRate
        parent_layout = self.ui.mutationLayout
        insert_index = 0

        for index in range(parent_layout.count()):
            item = parent_layout.itemAt(index)
            if item and item.widget() == old_spinbox:
                insert_index = index
                parent_layout.takeAt(index)
                old_spinbox.deleteLater()
                break

        hybrid_spinbox = HybridSpinBox()
        hybrid_spinbox.setObjectName("mutationRate")
        hybrid_spinbox.setDecimals(18)
        hybrid_spinbox.setValue(0.00000376)
        hybrid_spinbox.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        hybrid_spinbox.setStyleSheet(
            "QDoubleSpinBox { background-color: white; color: black; }"
        )

        parent_layout.insertWidget(insert_index, hybrid_spinbox)
        self.ui.mutationRate = hybrid_spinbox

    def log(self, message):
        if not hasattr(self, 'log_lines'):
            self._setup_log_pane()
        for line in str(message).split('\n'):
            self.log_lines.append(line)
        self.log_pane_dirty = True

    def poll_queue(self):
        try:
            self._poll_queue_once()
        finally:
            if getattr(self, 'log_pane_dirty', False):
                self.render_log_pane()

    def _poll_queue_once(self):
        while not self.gui_queue.empty():
            try:
                msg_type, content = self.gui_queue.get_nowait()
    
                if msg_type == 'log':
                    self.log(content)
                    
                elif msg_type == 'result_folder':
                    self.last_result_folder = content

                elif msg_type == 'nj_tree':
                    self.load_tree_figures(content)

                elif msg_type == 'case_progress':
                    index = int(content['index'])
                    row = self.case_board.setdefault(index, {})
                    for key in ('input', 'target', 'total', 'status'):
                        if content.get(key) is not None:
                            row[key] = content[key]
                    for key in ('cycle', 'best'):
                        if content.get(key) is not None:
                            row[key] = content[key]
                    self.log_pane_dirty = True

                elif msg_type == 'case_start':
                    total = content['total_cases']
    
                elif msg_type in ('progress', 'overall_progress'):
                    current, total = content
                    self.ui.progressBar.setRange(0, total)
                    self.ui.progressBar.setValue(current)
    
                elif msg_type == 'done':
                    simulation_status = content
                    self.closing_allowed = True
                
                    self.set_controls_enabled(True)
                
                    self.ui.CancelBtn.setEnabled(True)
                    self.ui.CancelBtn.hide()
                    self.ui.startBtn.show()
                
                    self.cleanup_process()
                
                    QApplication.alert(self)
                
                    msg_box = QMessageBox(self)
    
                    if simulation_status == 'completed':
                        self.ui.progressBar.setMaximum(100)
                        self.ui.progressBar.setValue(100)
    
                        msg_box.setWindowTitle('Finished')
                        msg_box.setText('Simulation completed successfully!')
                        msg_box.setIcon(QMessageBox.Information)
    
                    elif simulation_status == 'cancelled':
                        msg_box.setWindowTitle('Stopped')
                        msg_box.setText('Simulation was stopped by the user.')
                        msg_box.setIcon(QMessageBox.Information)
    
                    elif simulation_status == 'no_scored_results':
                        msg_box.setWindowTitle('Simulation Stopped')
                        msg_box.setText(
                            'The simulation was stopped because no valid '
                            'ORF-containing replicates were available.'
                        )
                        msg_box.setIcon(QMessageBox.Warning)
    
                    else:
                        msg_box.setWindowTitle('Simulation Ended')
                        msg_box.setText(
                            'The simulation ended before completion.'
                        )
                        msg_box.setIcon(QMessageBox.Warning)
    
                    ok_button = msg_box.addButton(QMessageBox.Ok)
                    ok_button.setCursor(Qt.PointingHandCursor)
                    ok_button.setStyleSheet("""
                        QPushButton {
                            font-size: 13px;
                            font-weight: bold;
                            padding: 6px 12px;
                            min-width: 20px;
                            min-height: 10px;
                        }
                    """)
    
                    msg_box.activateWindow()
                    msg_box.exec()
       
            except Exception as e:
                print(f'Queue error: {e}')

    def _setup_concurrent_cases_spinbox(self):
        self.ui.concurrentCasesSpinBox.setToolTip(
            "How many pairwise cases may be in progress at once. They share the same\n"
            "worker processes, so this does not add CPU load; it keeps the workers busy\n"
            "while a case is between steps. Each case in progress holds its own\n"
            "replicates in memory, so raise it gradually and watch memory use.\n"
            "1 means one case at a time.\n"
            "With every case running at once, the NJ tree can be drawn while the run goes on,\n"
            "because a cycle's distance table is only complete when every case has passed it."
        )
        self.concurrent_cases_preference = 10 ** 6
        self._restoring_concurrent_cases = False
        self.ui.concurrentCasesSpinBox.valueChanged.connect(
            self._remember_concurrent_cases_preference
        )

    def _remember_concurrent_cases_preference(self, value):
        if not self._restoring_concurrent_cases:
            self.concurrent_cases_preference = value

    def current_simulation_mode(self):
        return self.ui.simulationModeCombo.currentIndex()

    def _remember_nj_preference(self, checked):
        if self.ui.buildNjTreeCheckBox.isEnabled():
            self.nj_preference = checked

    def _refresh_file_list_display(self):
        self.ui.inputfilesList.clear()

        if self.current_simulation_mode() == MODE_SINGLE_PAIR:
            rows = [("[Input] ", self.single_input_path), ("[Target]", self.single_target_path)]
            chosen = 0
            for prefix, path in rows:
                if path:
                    chosen += 1
                    item = QListWidgetItem(f"{prefix}  {os.path.basename(path)}")
                    item.setToolTip(path)
                else:
                    item = QListWidgetItem(f"{prefix}  (not selected)")
                self.ui.inputfilesList.addItem(item)
            self.ui.inputfilesLabel.setText(f"Input files : {chosen} / 2")
            return

        for path in self.input_paths:
            item = QListWidgetItem(os.path.basename(path))
            item.setToolTip(path)
            self.ui.inputfilesList.addItem(item)
        self.ui.inputfilesLabel.setText(f"Input files : {len(self.input_paths)}")

    def _possible_case_count(self):
        mode = self.current_simulation_mode()
        if mode == MODE_SINGLE_PAIR:
            return 1
        file_count = len(self.input_paths)
        if file_count < 2:
            return 0
        return file_count * (file_count - 1)

    def _refresh_mode_dependent_controls(self):
        single_pair = self.current_simulation_mode() == MODE_SINGLE_PAIR

        for widget in (self.ui.njTreeView, self.ui.njCycleSlider, self.ui.njCycleLabel,
                       self.ui.njTreeStyleCombo, self.ui.openTreeFolderBtn):
            widget.setVisible(not single_pair)
        if len(NJ_TREE_FILE_PREFIXES) < 2:
            self.ui.njTreeStyleCombo.hide()
        self.ui.logOutput.setGeometry(
            *(LOG_GEOMETRY_SINGLE if single_pair else LOG_GEOMETRY_PAIRWISE))

        self.ui.loadInputBtn.setVisible(not single_pair)
        self.ui.loadSingleInputBtn.setVisible(single_pair)
        self.ui.loadSingleTargetBtn.setVisible(single_pair)

        possible_cases = self._possible_case_count()
        several_cases_possible = possible_cases > 1
        self.ui.concurrentCasesLabel.setVisible(several_cases_possible)
        self.ui.concurrentCasesSpinBox.setVisible(several_cases_possible)
        self._restoring_concurrent_cases = True
        self.ui.concurrentCasesSpinBox.setMaximum(max(1, possible_cases))
        self.ui.concurrentCasesSpinBox.setValue(
            max(1, min(self.concurrent_cases_preference, max(1, possible_cases)))
        )
        self._restoring_concurrent_cases = False
        self.ui.concurrentCasesLabel.setText(
            f"Cases running at the same time (of {possible_cases}):"
            if several_cases_possible else "Cases running at the same time:"
        )

        nj_possible = (not single_pair) and len(self.input_paths) >= 3
        self.ui.buildNjTreeCheckBox.setVisible(not single_pair)
        self.ui.buildNjTreeCheckBox.setEnabled(nj_possible)
        self.ui.buildNjTreeCheckBox.setChecked(self.nj_preference if nj_possible else False)

    def on_simulation_mode_changed(self, _index=None):
        self._refresh_mode_dependent_controls()
        self._refresh_file_list_display()

    def _ask_for_one_fasta(self, caption):
        path, _ = QFileDialog.getOpenFileName(
            self,
            caption,
            "",
            "FASTA Files (*.fasta *.fa *.fna *.fas)",
        )
        return path

    def load_single_input_file(self):
        path = self._ask_for_one_fasta("Select the INPUT FASTA file")
        if path:
            self.single_input_path = path
            self._refresh_file_list_display()

    def load_single_target_file(self):
        path = self._ask_for_one_fasta("Select the TARGET FASTA file")
        if path:
            self.single_target_path = path
            self._refresh_file_list_display()

    def load_input_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Open FASTA Files for Pairwise Simulation",
            "",
            "FASTA Files (*.fasta *.fa *.fna *.fas)",
        )

        if not files:
            return

        self.input_paths = list(dict.fromkeys(files))

        self._refresh_file_list_display()
        self._refresh_mode_dependent_controls()

    def choose_output_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            "Select Output Folder",
        )
        if folder:
            self.output_folder = folder
            self.ui.outputFolderLabel.setText(folder)

    def transfer_queue_data(self):
        while True:
            msg = self.process_queue.get()
            self.gui_queue.put(msg)
            if msg[0] == 'done':
                break

    def start_simulation_process(self):
        mode = self.current_simulation_mode()

        if mode == MODE_SINGLE_PAIR:
            if not self.single_input_path or not self.single_target_path:
                QMessageBox.warning(
                    self,
                    "Missing Input",
                    "Please select both an input FASTA file and a target FASTA file.",
                )
                return
        elif len(self.input_paths) < 2:
            QMessageBox.warning(
                self,
                "Missing Input",
                "Please select at least two FASTA files.",
            )
            return

        if not self.output_folder:
            QMessageBox.warning(
                self,
                "Missing Output Folder",
                "Please select an output folder.",
            )
            return

        if mode == MODE_SINGLE_PAIR:
            input_path, target_path = self.single_input_path, self.single_target_path
            input_seq = load_sequence_from_fasta(input_path)
            target_seq = load_sequence_from_fasta(target_path)

            if not input_seq or not target_seq:
                QMessageBox.warning(
                    self,
                    "Unreadable FASTA",
                    "At least one of the two FASTA files holds no readable sequence.",
                )
                return

            if input_seq == target_seq:
                QMessageBox.warning(
                    self,
                    "Identical Sequences",
                    "The input and the target sequence are identical, so there is nothing to simulate.",
                )
                return

            cases = [(input_path, input_seq, target_path, target_seq)]
        else:
            cases = load_sequence_from_fasta(
                self.input_paths,
                directional=True,
                skip_identical_seq=True,
            )

            if not cases:
                QMessageBox.warning(
                    self,
                    "No Pairwise Cases",
                    "No valid pairwise cases could be created from the selected FASTA files.",
                )
                return

        self.stop_event.clear()
        self.set_controls_enabled(False)
        self.ui.CancelBtn.setEnabled(True)
        self.ui.startBtn.hide()
        self.ui.CancelBtn.show()
        self.closing_allowed = False
        self.ui.progressBar.setRange(0, 0)
        self.reset_log_pane()
        self.clear_tree_viewer(
            'Running. The NJ tree appears here when every case has finished.'
            if self.ui.buildNjTreeCheckBox.isChecked() and self.ui.buildNjTreeCheckBox.isVisible()
            else 'The NJ tree option is off for this run.'
        )

        self.process_queue = multiprocessing.Queue()
        self.process = multiprocessing.Process(
            target=simulate_multiple_cycles,
            args=(
                cases,
                self.ui.cyclesSpinBox.value(),
                self.ui.replicationsSpinBox.value(),
                self.ui.mutationRate.value(),
                self.ui.subRatio.value(),
                self.ui.indelRatio.value(),
                self.ui.tranRatio.value(),
                self.ui.transvRatio.value(),
            ),
            kwargs={
                "queue": self.process_queue,
                "output_folder": self.output_folder,
                "top_k": self.ui.topKSpinBox.value(),
                "mutation_rate_str": self.ui.mutationRate.text(),
                "build_nj_tree": self.ui.buildNjTreeCheckBox.isChecked(),
                "max_concurrent_cases": self.ui.concurrentCasesSpinBox.value(),
                "stop_event": self.stop_event,
            },
        )
        self.process.start()

        threading.Thread(
            target=self.transfer_queue_data,
            daemon=True,
        ).start()

    def closeEvent(self, event):
        if not self.closing_allowed:
            caution_box = QMessageBox(self)
            caution_box.setWindowTitle("Simulation Running")
            caution_box.setText("Cannot close the window during simulation.")
            caution_box.setIcon(QMessageBox.Information)
            ok_button = caution_box.addButton(QMessageBox.Ok)
            ok_button.setCursor(Qt.PointingHandCursor)
            ok_button.setStyleSheet("""
                QPushButton {
                    font-size: 13px;
                    font-weight: bold;
                    padding: 6px 12px;
                    min-width: 20px;
                    min-height: 10px;
                }
            """)
            caution_box.activateWindow()
            caution_box.exec()
            event.ignore()
            return
    
        event.accept()

    def cleanup_process(self):
        if self.process is None:
            return
    
        self.process.join(timeout=2)
    
        if self.process.is_alive():
            self.process.terminate()
            self.process.join(timeout=2)
    
        if self.process.is_alive() and hasattr(self.process, 'kill'):
            self.process.kill()
            self.process.join()
    
        self.process = None

    def handle_cancel(self):
        msg_box = QMessageBox(self)
        msg_box.setText("Simulation is running.\nDo you want to stop it?")
        msg_box.setWindowTitle("Stop Simulation")
        msg_box.setIcon(QMessageBox.Warning)
    
        yes_button = msg_box.addButton(QMessageBox.Yes)
        no_button = msg_box.addButton(QMessageBox.No)
        
        for button in [yes_button, no_button]:
            button.setCursor(Qt.PointingHandCursor)
            button.setStyleSheet("""
                QPushButton {
                    font-size: 13px;
                    font-weight: bold;
                    padding: 6px 12px;
                    min-width: 10px;
                    min-height: 5px;
                    border-radius: 6px;
                }
            """)
            
        msg_box.setDefaultButton(no_button)
        msg_box.exec()
    
        if msg_box.clickedButton() == yes_button:
            if hasattr(self, 'stop_event'):
                self.stop_event.set() 
            self.ui.CancelBtn.setEnabled(False)
            self.log("   ---------------- Stopping simulation... Please wait.----------------")
