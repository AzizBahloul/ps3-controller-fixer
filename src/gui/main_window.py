"""Primary application window with modern gaming UI."""
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QProgressBar, QStatusBar, QDialog, QFormLayout,
    QSpinBox, QDoubleSpinBox, QCheckBox, QDialogButtonBox, QLabel,
    QTextEdit, QFrame
)
from PyQt6.QtCore import QThread, pyqtSlot, Qt, QTimer, QPropertyAnimation, QRect
from PyQt6.QtGui import QAction, QPalette, QColor, QFont
from pathlib import Path

from src.gui.status_display import StatusDisplay
from src.gui.log_viewer import LogViewer
from src.fixes.fix_engine import FixEngine
from src.utils.logger import logger, QtLogHandler
from config.settings import settings


class SettingsDialog(QDialog):
    """Simple settings dialog (MVP)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(420)

        layout = QVBoxLayout()
        form = QFormLayout()

        self.retry_attempts = QSpinBox()
        self.retry_attempts.setRange(1, 20)
        self.retry_attempts.setValue(settings.RETRY_ATTEMPTS)
        form.addRow("Retry attempts", self.retry_attempts)

        self.retry_delay = QDoubleSpinBox()
        self.retry_delay.setRange(0.5, 30.0)
        self.retry_delay.setDecimals(1)
        self.retry_delay.setSingleStep(0.5)
        self.retry_delay.setValue(settings.RETRY_DELAY)
        form.addRow("Retry delay (s)", self.retry_delay)

        self.ai_enabled = QCheckBox("Enable AI fallback")
        self.ai_enabled.setChecked(settings.AI_FALLBACK_ENABLED)
        form.addRow(self.ai_enabled)

        self.auto_apply = QCheckBox("Auto-apply safe commands")
        self.auto_apply.setChecked(settings.AUTO_APPLY_SAFE_COMMANDS)
        form.addRow(self.auto_apply)

        hint = QLabel("Changes are saved to ~/.ps3_controller_fixer/config.json")
        hint.setStyleSheet("color: #555;")

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addLayout(form)
        layout.addWidget(hint)
        layout.addWidget(buttons)
        self.setLayout(layout)

    def apply(self):
        """Persist changes to settings."""
        settings.set("RETRY_ATTEMPTS", int(self.retry_attempts.value()))
        settings.set("RETRY_DELAY", float(self.retry_delay.value()))
        settings.set("AI_FALLBACK_ENABLED", bool(self.ai_enabled.isChecked()))
        settings.set("AUTO_APPLY_SAFE_COMMANDS", bool(self.auto_apply.isChecked()))
        settings.save_config()


class FixWorker(QThread):
    """Worker thread for fix operations."""
    
    def __init__(self, fix_engine):
        super().__init__()
        self.fix_engine = fix_engine
    
    def run(self):
        """Run fix process."""
        self.fix_engine.start_fix_process()


class MainWindow(QMainWindow):
    """Main application window."""
    
    def __init__(self):
        super().__init__()
        self.fix_engine = FixEngine()
        self.fix_worker = None
        self._init_ui()
        self._connect_signals()
        self._load_stylesheet()
    
    def _init_ui(self):
        """Initialize UI with modern gaming style."""
        self.setWindowTitle("PS3 CONTROLLER FIXER")
        self.setMinimumSize(1000, 700)
        
        # Dark gaming theme
        self.setStyleSheet("""
            QMainWindow {
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 #0a0e1a, stop:1 #1a1f2e);
            }
            QWidget {
                color: #e0e0e0;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel {
                color: #e0e0e0;
            }
        """)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Header with title
        header = QLabel("⚡ PS3 CONTROLLER DIAGNOSTIC SYSTEM ⚡")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #00d4ff;
            text-shadow: 0 0 10px #00d4ff;
            padding: 10px;
            background: rgba(0, 212, 255, 0.1);
            border-radius: 8px;
            border: 2px solid #00d4ff;
        """)
        main_layout.addWidget(header)
        
        # Status cards container
        status_container = QHBoxLayout()
        
        # Controller status card
        self.controller_card = self._create_status_card(
            "🎮 CONTROLLER",
            "Detecting...",
            "#7cb2e8"
        )
        status_container.addWidget(self.controller_card)
        
        # Bluetooth adapter card
        self.adapter_card = self._create_status_card(
            "📡 BLUETOOTH",
            "Checking...",
            "#40e2a0"
        )
        status_container.addWidget(self.adapter_card)
        
        # Problem detected card
        self.problem_card = self._create_status_card(
            "⚠ ISSUE",
            "Analyzing...",
            "#ff6666"
        )
        status_container.addWidget(self.problem_card)
        
        main_layout.addLayout(status_container)
        
        # Real-time activity log (LLM interaction display)
        activity_label = QLabel("🔍 REAL-TIME ACTIVITY")
        activity_label.setStyleSheet("""
            font-size: 14px;
            font-weight: bold;
            color: #40e2a0;
            padding: 5px;
        """)
        main_layout.addWidget(activity_label)
        
        self.activity_log = QTextEdit()
        self.activity_log.setReadOnly(True)
        self.activity_log.setMaximumHeight(200)
        self.activity_log.setStyleSheet("""
            QTextEdit {
                background: rgba(18, 24, 38, 0.8);
                border: 2px solid #40e2a0;
                border-radius: 8px;
                padding: 10px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
                color: #40e2a0;
            }
        """)
        main_layout.addWidget(self.activity_log)
        
        # Step flow visualization
        flow_label = QLabel("📊 FIX PROCESS FLOW")
        flow_label.setStyleSheet("""
            font-size: 14px;
            font-weight: bold;
            color: #ff69f8;
            padding: 5px;
        """)
        main_layout.addWidget(flow_label)
        
        self.flow_container = QWidget()
        self.flow_layout = QHBoxLayout(self.flow_container)
        self.flow_layout.setSpacing(10)
        
        self.flow_steps = []
        step_names = ["DETECT", "ANALYZE", "LOCAL FIX", "AI ASSIST", "VERIFY", "COMPLETE"]
        step_colors = ["#7cb2e8", "#40e2a0", "#ff69f8", "#ff6666", "#ffa500", "#00ff00"]
        
        for name, color in zip(step_names, step_colors):
            step = self._create_flow_step(name, color)
            self.flow_steps.append(step)
            self.flow_layout.addWidget(step)
        
        main_layout.addWidget(self.flow_container)
        
        # PlayStation-style control buttons
        ps_control = self._create_playstation_controls()
        main_layout.addWidget(ps_control)
        
        # Status bar with gaming style
        self.status_bar = QStatusBar()
        self.status_bar.setStyleSheet("""
            QStatusBar {
                background: rgba(0, 212, 255, 0.1);
                color: #00d4ff;
                border-top: 2px solid #00d4ff;
                padding: 5px;
            }
        """)
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("⚡ SYSTEM READY - Analyzing controller status...")
        
        # Auto-analyze on startup
        QTimer.singleShot(500, self._auto_analyze)
    
    def _connect_signals(self):
        """Connect signals to slots."""
        # Fix engine signals
        self.fix_engine.progress_update.connect(self._on_progress_update)
        self.fix_engine.fix_complete.connect(self._on_fix_complete)
        self.fix_engine.fix_failed.connect(self._on_fix_failed)
        
        # Setup Qt log handler
        qt_handler = QtLogHandler()
        qt_handler.log_message.connect(self.log_viewer.append_log)
        logger.add_gui_handler(qt_handler)
    
    def _create_status_card(self, title: str, status: str, color: str) -> QFrame:
        """Create a gaming-style status card."""
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background: rgba(26, 31, 46, 0.8);
                border: 2px solid {color};
                border-radius: 12px;
                padding: 15px;
            }}
        """)
        
        layout = QVBoxLayout(card)
        
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet(f"""
            font-size: 16px;
            font-weight: bold;
            color: {color};
            text-shadow: 0 0 5px {color};
        """)
        
        status_label = QLabel(status)
        status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_label.setStyleSheet("""
            font-size: 14px;
            color: #e0e0e0;
            margin-top: 5px;
        """)
        status_label.setWordWrap(True)
        
        layout.addWidget(title_label)
        layout.addWidget(status_label)
        
        # Store status label for updates
        card.status_label = status_label
        
        return card
    
    def _create_flow_step(self, name: str, color: str) -> QFrame:
        """Create a flow step indicator."""
        step = QFrame()
        step.setFixedSize(120, 60)
        step.setStyleSheet(f"""
            QFrame {{
                background: rgba(50, 50, 50, 0.5);
                border: 2px solid #323232;
                border-radius: 8px;
            }}
        """)
        
        layout = QVBoxLayout(step)
        label = QLabel(name)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("""
            color: #666;
            font-size: 11px;
            font-weight: bold;
        """)
        layout.addWidget(label)
        
        step.color = color
        step.label = label
        step.active = False
        
        return step
    
    def _activate_flow_step(self, index: int):
        """Activate a flow step with animation."""
        if 0 <= index < len(self.flow_steps):
            step = self.flow_steps[index]
            step.active = True
            step.setStyleSheet(f"""
                QFrame {{
                    background: {step.color};
                    border: 2px solid {step.color};
                    border-radius: 8px;
                    box-shadow: 0 0 20px {step.color};
                }}
            """)
            step.label.setStyleSheet(f"""
                color: #0a0e1a;
                font-size: 11px;
                font-weight: bold;
                text-shadow: 0 0 5px white;
            """)
    
    def _create_playstation_controls(self) -> QWidget:
        """Create PlayStation-style button layout."""
        container = QWidget()
        container.setFixedHeight(180)
        
        # Create the circular PlayStation pad
        ps_pad = QWidget(container)
        ps_pad.setFixedSize(160, 160)
        ps_pad.setStyleSheet("""
            QWidget {
                background-color: #212121;
                border-radius: 80px;
                border: 3px solid #323232;
            }
        """)
        
        # Position it centered
        ps_pad.move(420, 10)
        
        # Cross button (bottom) - FIX ME
        self.fix_btn = QPushButton("✕", ps_pad)
        self.fix_btn.setGeometry(58, 110, 44, 44)
        self.fix_btn.setStyleSheet("""
            QPushButton {
                background-color: #323232;
                border-radius: 22px;
                border: none;
                color: #7cb2e8;
                font-size: 24px;
                font-weight: bold;
                box-shadow: inset 0px 1px #969696, 0px 2px black;
            }
            QPushButton:hover {
                background-color: #404040;
                box-shadow: 0px 0px 15px #7cb2e8;
            }
            QPushButton:pressed {
                box-shadow: inset 0px 2px 2px black;
            }
        """)
        self.fix_btn.clicked.connect(self._on_fix_clicked)
        
        # Circle button (right) - REFRESH
        self.scan_btn = QPushButton("○", ps_pad)
        self.scan_btn.setGeometry(110, 58, 44, 44)
        self.scan_btn.setStyleSheet("""
            QPushButton {
                background-color: #323232;
                border-radius: 22px;
                border: 2px solid #ff6666;
                color: #ff6666;
                font-size: 24px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #404040;
                box-shadow: 0px 0px 15px #ff6666;
            }
            QPushButton:pressed {
                box-shadow: inset 0px 2px 2px black;
            }
        """)
        self.scan_btn.clicked.connect(self._on_scan_clicked)
        
        # Triangle button (top) - SETTINGS
        self.settings_btn = QPushButton("△", ps_pad)
        self.settings_btn.setGeometry(58, 6, 44, 44)
        self.settings_btn.setStyleSheet("""
            QPushButton {
                background-color: #323232;
                border-radius: 22px;
                border: none;
                color: #40e2a0;
                font-size: 24px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #404040;
                box-shadow: 0px 0px 15px #40e2a0;
            }
            QPushButton:pressed {
                box-shadow: inset 0px 2px 2px black;
            }
        """)
        self.settings_btn.clicked.connect(self._on_settings_clicked)
        
        # Square button (left) - LOGS
        logs_btn = QPushButton("□", ps_pad)
        logs_btn.setGeometry(6, 58, 44, 44)
        logs_btn.setStyleSheet("""
            QPushButton {
                background-color: #323232;
                border-radius: 22px;
                border: 2px solid #ff69f8;
                color: #ff69f8;
                font-size: 24px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #404040;
                box-shadow: 0px 0px 15px #ff69f8;
            }
            QPushButton:pressed {
                box-shadow: inset 0px 2px 2px black;
            }
        """)
        
        # Button labels
        labels_layout = QHBoxLayout()
        labels_layout.addStretch()
        
        fix_label = QLabel("✕ FIX ME")
        fix_label.setStyleSheet("""
            color: #7cb2e8;
            font-weight: bold;
            font-size: 16px;
            text-shadow: 0 0 10px #7cb2e8;
        """)
        
        refresh_label = QLabel("○ REFRESH")
        refresh_label.setStyleSheet("""
            color: #ff6666;
            font-weight: bold;
            font-size: 16px;
            margin-left: 40px;
        """)
        
        labels_layout.addWidget(fix_label)
        labels_layout.addWidget(refresh_label)
        labels_layout.addStretch()
        
        main_layout = QVBoxLayout(container)
        main_layout.addWidget(ps_pad)
        main_layout.addLayout(labels_layout)
        
        return container
    
    def _auto_analyze(self):
        """Auto-analyze controller status on startup."""
        self.log_activity("🔍 Starting automatic system analysis...")
        self._activate_flow_step(0)
        
        # Simulate detection
        QTimer.singleShot(800, lambda: self._update_detection_status())
    
    def _update_detection_status(self):
        """Update status cards with detection results."""
        from src.bluetooth.detector import get_bluetooth_adapter_status, detect_ps3_controllers
        
        self.log_activity("📡 Scanning Bluetooth adapter...")
        adapter = get_bluetooth_adapter_status()
        
        if adapter and adapter.get('enabled'):
            self.adapter_card.status_label.setText(f"✓ ENABLED\n{adapter.get('adapter_name', 'Unknown')}")
            self.adapter_card.setStyleSheet("""
                QFrame {
                    background: rgba(64, 226, 160, 0.1);
                    border: 2px solid #40e2a0;
                    border-radius: 12px;
                    padding: 15px;
                }
            """)
        else:
            self.adapter_card.status_label.setText("✗ DISABLED OR NOT FOUND")
        
        self.log_activity("🎮 Detecting PS3 controllers...")
        controllers = detect_ps3_controllers()
        
        if controllers:
            self.controller_card.status_label.setText(f"✓ DETECTED\n{len(controllers)} controller(s)")
            self.controller_card.setStyleSheet("""
                QFrame {
                    background: rgba(124, 178, 232, 0.1);
                    border: 2px solid #7cb2e8;
                    border-radius: 12px;
                    padding: 15px;
                }
            """)
            self.problem_card.status_label.setText("✓ NO ISSUES DETECTED")
            self.problem_card.setStyleSheet("""
                QFrame {
                    background: rgba(64, 226, 160, 0.1);
                    border: 2px solid #40e2a0;
                    border-radius: 12px;
                    padding: 15px;
                }
            """)
            self.log_activity("✓ Analysis complete - System healthy")
        else:
            self.controller_card.status_label.setText("✗ NOT DETECTED (Not Paired)")
            self.problem_card.status_label.setText("⚠ CONTROLLER NOT\nCONNECTED")
            self.log_activity("⚠ Issue detected: Controller not paired")
        
        self._activate_flow_step(1)
        self.status_bar.showMessage("⚡ Analysis complete - Click FIX ME (✕) to repair issues")
    
    def log_activity(self, message: str):
        """Add message to activity log with timestamp."""
        from datetime import datetime
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.activity_log.append(f"[{timestamp}] {message}")
        self.activity_log.ensureCursorVisible()
    
    def _load_stylesheet(self):
        """Load and apply QSS stylesheet."""
        stylesheet_path = Path(__file__).parent.parent.parent / 'resources' / 'styles.qss'
        if stylesheet_path.exists():
            try:
                with open(stylesheet_path, 'r') as f:
                    self.setStyleSheet(f.read())
            except Exception as e:
                logger.warning(f"Could not load stylesheet: {e}")
    
    def _on_fix_clicked(self):
        """Handle Fix Me button click with real-time activity display."""
        self.log_activity("⚡ FIX ME button activated!")
        self.log_activity("🔧 Initializing repair sequence...")
        
        # Reset flow
        for step in self.flow_steps:
            step.setStyleSheet("""
                QFrame {
                    background: rgba(50, 50, 50, 0.5);
                    border: 2px solid #323232;
                    border-radius: 8px;
                }
            """)
            step.label.setStyleSheet("""
                color: #666;
                font-size: 11px;
                font-weight: bold;
            """)
        
        self._activate_flow_step(2)  # LOCAL FIX step
        
        # Disable buttons during fix
        self.fix_btn.setEnabled(False)
        self.scan_btn.setEnabled(False)
        self.settings_btn.setEnabled(False)
        self.status_bar.showMessage("⚡ Repair in progress...")
        
        # Run fix in worker thread
        self.fix_worker = FixWorker(self.fix_engine)
        self.fix_worker.finished.connect(self._on_worker_finished)
        self.fix_worker.start()
    
    def _on_scan_clicked(self):
        """Handle Refresh button click."""
        self.log_activity("🔄 Refreshing system status...")
        self._update_detection_status()
        self.status_bar.showMessage("✓ Status refreshed")

    def _on_settings_clicked(self):
        """Open settings dialog."""
        dlg = SettingsDialog(self)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            dlg.apply()
            logger.info("Settings updated")
            self.status_bar.showMessage("Settings saved", 2000)
    
    @pyqtSlot(int, str)
    def _on_progress_update(self, percentage: int, message: str):
        """Handle progress update from fix engine with real-time logging."""
        self.log_activity(f"🔄 {message}")
        self.status_bar.showMessage(message)
        
        # Update flow steps based on progress
        if percentage >= 20 and percentage < 40:
            self._activate_flow_step(2)  # LOCAL FIX
        elif percentage >= 40 and percentage < 60:
            self.log_activity("🤖 Local fixes exhausted, consulting AI...")
            self._activate_flow_step(3)  # AI ASSIST
        elif percentage >= 60 and percentage < 80:
            self.log_activity("🧠 Gemini AI analyzing system state...")
        elif percentage >= 80:
            self._activate_flow_step(4)  # VERIFY
    
    @pyqtSlot(bool)
    def _on_fix_complete(self, success: bool):
        """Handle fix completion with visual feedback."""
        if success:
            self._activate_flow_step(5)  # COMPLETE
            self.log_activity("✅ FIX COMPLETE - Controller should now be operational!")
            self.status_bar.showMessage("✅ Repair successful! Controller fixed.")
            
            # Update problem card to show success
            self.problem_card.status_label.setText("✓ FIXED")
            self.problem_card.setStyleSheet("""
                QFrame {
                    background: rgba(64, 226, 160, 0.2);
                    border: 2px solid #40e2a0;
                    border-radius: 12px;
                    padding: 15px;
                }
            """)
        else:
            self.log_activity("⚠ Fix completed with warnings")
            self.status_bar.showMessage("⚠ Fix completed with issues")
    
    @pyqtSlot(str)
    def _on_fix_failed(self, error: str):
        """Handle fix failure with detailed logging."""
        self.log_activity(f"❌ FIX FAILED: {error}")
        self.log_activity("💡 Suggestion: Check Bluetooth adapter and try again")
        self.status_bar.showMessage(f"❌ Fix failed: {error}")
        
        # Update problem card to show failure
        self.problem_card.status_label.setText(f"❌ ERROR\n{error[:30]}...")
        self.problem_card.setStyleSheet("""
            QFrame {
                background: rgba(255, 102, 102, 0.2);
                border: 2px solid #ff6666;
                border-radius: 12px;
                padding: 15px;
            }
        """)
    
    def _on_worker_finished(self):
        """Handle worker thread completion."""
        self.fix_btn.setEnabled(True)
        self.scan_btn.setEnabled(True)
        self.settings_btn.setEnabled(True)
        self.log_activity("✓ Repair sequence completed")
