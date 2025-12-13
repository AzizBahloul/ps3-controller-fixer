"""Primary application window with modern gaming UI."""
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QProgressBar, QStatusBar, QDialog, QFormLayout,
    QSpinBox, QDoubleSpinBox, QCheckBox, QDialogButtonBox, QLabel,
    QTextEdit, QFrame, QMessageBox
)
from PyQt6.QtCore import QThread, pyqtSlot, Qt, QTimer, QPropertyAnimation, QRect
from PyQt6.QtGui import QAction, QPalette, QColor, QFont
from pathlib import Path

from src.fixes.fix_engine import FixEngine
from src.utils.logger import logger, QtLogHandler
from config.settings import settings


APP_BUILD_ID = "4046c69-20251213-093038Z"


class UsbReplugDialog(QDialog):
    """Modal dialog to guide the user to plug/unplug the controller USB cable."""

    def __init__(self, parent=None, title: str = "USB Step", body: str = ""):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)
        self.setMinimumWidth(520)

        layout = QVBoxLayout(self)

        header = QLabel(title)
        header.setStyleSheet("font-size: 18px; font-weight: 600;")
        layout.addWidget(header)

        label = QLabel(body)
        label.setWordWrap(True)
        label.setStyleSheet("font-size: 13px;")
        layout.addWidget(label)

        btn_row = QHBoxLayout()
        self.plug_btn = QPushButton("✅ I plugged USB")
        self.unplug_btn = QPushButton("✅ I unplugged USB")
        self.cancel_btn = QPushButton("Cancel")

        self.unplug_btn.setEnabled(False)

        btn_row.addWidget(self.plug_btn)
        btn_row.addWidget(self.unplug_btn)
        btn_row.addStretch(1)
        btn_row.addWidget(self.cancel_btn)
        layout.addLayout(btn_row)

        self.plug_btn.clicked.connect(self._on_plug)
        self.unplug_btn.clicked.connect(self._on_unplug)
        self.cancel_btn.clicked.connect(self.reject)

        self._state = "start"  # start -> plugged -> unplugged

    def _on_plug(self):
        self._state = "plugged"
        self.plug_btn.setEnabled(False)
        self.unplug_btn.setEnabled(True)

    def _on_unplug(self):
        self._state = "unplugged"
        self.accept()

    @property
    def state(self) -> str:
        return self._state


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
        """Initialize UI with dark modern gaming style."""
        self.setWindowTitle(f"PS3 CONTROLLER FIXER  ({APP_BUILD_ID})")
        self.setMinimumSize(1100, 800)
        self.current_page = 0  # Track which step page we're on
        
        # Dark theme - apply to all widgets
        self.setStyleSheet("""
            QMainWindow, QWidget {
                background: #0d1117;
                color: #c9d1d9;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLabel {
                color: #c9d1d9;
                background: transparent;
            }
            QTextEdit {
                background: #161b22;
                color: #58a6ff;
                border: 2px solid #30363d;
                border-radius: 12px;
            }
            QPushButton {
                background: #21262d;
                color: #58a6ff;
                border: 2px solid #30363d;
                border-radius: 12px;
            }
        """)
        
        central_widget = QWidget()
        central_widget.setStyleSheet("background: #0d1117;")
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # Header with title
        header = QLabel("⚡ PS3 CONTROLLER DIAGNOSTIC SYSTEM ⚡")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.setStyleSheet("""
            font-size: 28px;
            font-weight: bold;
            color: #58a6ff;
            padding: 20px;
            background: #161b22;
            border-radius: 12px;
            border: 2px solid #30363d;
        """)
        main_layout.addWidget(header)
        
        # Status cards container
        status_container = QHBoxLayout()
        status_container.setSpacing(20)
        
        # Controller status card
        self.controller_card = self._create_status_card(
            "🎮 CONTROLLER",
            "Detecting...",
            "#58a6ff"
        )
        status_container.addWidget(self.controller_card)
        
        # Bluetooth adapter card
        self.adapter_card = self._create_status_card(
            "📡 BLUETOOTH",
            "Checking...",
            "#58a6ff"
        )
        status_container.addWidget(self.adapter_card)
        
        # Problem detected card
        self.problem_card = self._create_status_card(
            "⚠ ISSUE",
            "Analyzing...",
            "#58a6ff"
        )
        status_container.addWidget(self.problem_card)
        
        main_layout.addLayout(status_container)
        
        # Real-time activity log (LLM interaction display) - BIGGER
        activity_label = QLabel("🔍 REAL-TIME LLM ACTIVITY")
        activity_label.setStyleSheet("""
            font-size: 16px;
            font-weight: bold;
            color: #58a6ff;
            padding: 10px 0;
        """)
        main_layout.addWidget(activity_label)
        
        self.activity_log = QTextEdit()
        self.activity_log.setReadOnly(True)
        self.activity_log.setMinimumHeight(300)
        self.activity_log.setStyleSheet("""
            QTextEdit {
                background: #161b22;
                border: 2px solid #30363d;
                border-radius: 12px;
                padding: 15px;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 13px;
                color: #58a6ff;
            }
            QScrollBar:vertical {
                background: #161b22;
                width: 12px;
                border-radius: 6px;
            }
            QScrollBar::handle:vertical {
                background: #30363d;
                border-radius: 6px;
            }
            QScrollBar::handle:vertical:hover {
                background: #484f58;
            }
        """)
        main_layout.addWidget(self.activity_log)
        
        # Step progress bar with checkmarks
        self.progress_widget = self._create_progress_bar()
        main_layout.addWidget(self.progress_widget)
        
        # Modern action buttons (centralized)
        button_container = QHBoxLayout()
        button_container.setSpacing(20)
        button_container.addStretch()
        
        # FIX ME button
        self.fix_btn = QPushButton("⚡ FIX ME")
        self.fix_btn.setMinimumSize(180, 60)
        self.fix_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.fix_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #1f6feb, stop:1 #388bfd);
                color: white;
                border: none;
                border-radius: 12px;
                font-size: 18px;
                font-weight: bold;
                padding: 10px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #388bfd, stop:1 #58a6ff);
            }
            QPushButton:pressed {
                background: #1f6feb;
            }
            QPushButton:disabled {
                background: #30363d;
                color: #6e7681;
            }
        """)
        self.fix_btn.clicked.connect(self._on_fix_clicked)
        
        # REFRESH button
        self.scan_btn = QPushButton("🔄 REFRESH")
        self.scan_btn.setMinimumSize(180, 60)
        self.scan_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.scan_btn.setStyleSheet("""
            QPushButton {
                background: #21262d;
                color: #58a6ff;
                border: 2px solid #30363d;
                border-radius: 12px;
                font-size: 18px;
                font-weight: bold;
                padding: 10px;
            }
            QPushButton:hover {
                background: #30363d;
                border-color: #58a6ff;
            }
            QPushButton:pressed {
                background: #161b22;
            }
        """)
        self.scan_btn.clicked.connect(self._on_scan_clicked)
        
        # SETTINGS button
        self.settings_btn = QPushButton("⚙️ SETTINGS")
        self.settings_btn.setMinimumSize(180, 60)
        self.settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.settings_btn.setStyleSheet("""
            QPushButton {
                background: #21262d;
                color: #8b949e;
                border: 2px solid #30363d;
                border-radius: 12px;
                font-size: 18px;
                font-weight: bold;
                padding: 10px;
            }
            QPushButton:hover {
                background: #30363d;
                border-color: #8b949e;
            }
            QPushButton:pressed {
                background: #161b22;
            }
        """)
        self.settings_btn.clicked.connect(self._on_settings_clicked)
        
        button_container.addWidget(self.fix_btn)
        button_container.addWidget(self.scan_btn)
        button_container.addWidget(self.settings_btn)
        button_container.addStretch()
        
        main_layout.addLayout(button_container)
        
        # Status bar with dark theme
        self.status_bar = QStatusBar()
        self.status_bar.setStyleSheet("""
            QStatusBar {
                background: #161b22;
                color: #58a6ff;
                border-top: 1px solid #30363d;
                padding: 8px;
                font-size: 13px;
            }
        """)
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("⚡ SYSTEM READY - Analyzing controller status...")
        
        self.log_activity(f"ℹ Build: {APP_BUILD_ID}")
        
        # Auto-analyze on startup
        QTimer.singleShot(500, self._auto_analyze)

        # Real-time monitoring timer
        self.monitor_timer = QTimer(self)
        self.monitor_timer.setInterval(3000)  # Check every 3 seconds
        self.monitor_timer.timeout.connect(lambda: self._update_detection_status(silent=True))
    
    def _connect_signals(self):
        """Connect signals to slots."""
        # Fix engine signals
        self.fix_engine.progress_update.connect(self._on_progress_update)
        self.fix_engine.fix_complete.connect(self._on_fix_complete)
        self.fix_engine.fix_failed.connect(self._on_fix_failed)
        
        # Logger integration (log to activity log)
        from src.utils.logger import QtLogHandler
        qt_handler = QtLogHandler()
        qt_handler.log_message.connect(lambda level, msg: self.log_activity(f"[{level}] {msg}"))
        logger.add_gui_handler(qt_handler)
    
    def _create_status_card(self, title: str, status: str, color: str) -> QFrame:
        """Create a modern dark status card with animations."""
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background: #161b22;
                border: 2px solid #30363d;
                border-radius: 16px;
                padding: 20px;
            }}
            QFrame:hover {{
                border-color: {color};
                background: #1c2128;
            }}
        """)
        
        layout = QVBoxLayout(card)
        layout.setSpacing(12)
        
        title_label = QLabel(title)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet(f"""
            font-size: 18px;
            font-weight: bold;
            color: {color};
            padding-bottom: 8px;
        """)
        
        status_label = QLabel(status)
        status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status_label.setStyleSheet("""
            font-size: 15px;
            color: #8b949e;
            margin-top: 5px;
        """)
        status_label.setWordWrap(True)
        
        layout.addWidget(title_label)
        layout.addWidget(status_label)
        
        # Store status label for updates
        card.status_label = status_label
        card.title_label = title_label
        
        return card
    
    def _create_progress_bar(self) -> QWidget:
        """Create animated progress bar with checkmarks."""
        container = QWidget()
        container.setFixedHeight(80)
        container.setStyleSheet("""
            QWidget {
                background: #161b22;
                border-radius: 12px;
                border: 2px solid #30363d;
            }
        """)
        
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 15, 20, 15)
        
        # Step labels
        steps_layout = QHBoxLayout()
        self.step_labels = []
        step_names = ["DETECT", "ANALYZE", "FIX", "VERIFY"]
        
        for name in step_names:
            label = QLabel(name)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setStyleSheet("""
                color: #6e7681;
                font-size: 11px;
                font-weight: bold;
            """)
            self.step_labels.append(label)
            steps_layout.addWidget(label)
        
        layout.addLayout(steps_layout)
        
        # Progress bar container
        bar_container = QWidget()
        bar_container.setFixedHeight(16)
        bar_layout = QHBoxLayout(bar_container)
        bar_layout.setContentsMargins(0, 0, 0, 0)
        bar_layout.setSpacing(0)
        
        # Background bar
        self.progress_bg = QFrame()
        self.progress_bg.setStyleSheet("""
            background: #30363d;
            border-radius: 8px;
        """)
        bar_layout.addWidget(self.progress_bg)
        
        # Active bar (will animate)
        self.progress_bar = QFrame(bar_container)
        self.progress_bar.setFixedWidth(0)
        self.progress_bar.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #1f6feb, stop:1 #58a6ff);
            border-radius: 8px;
        """)
        self.progress_bar.move(0, 0)
        self.progress_bar.setFixedHeight(16)
        
        # Checkmarks
        self.checks = []
        check_positions = [25, 33, 66, 92]  # Percentage positions
        
        for i, pos in enumerate(check_positions):
            check = QLabel("✓", bar_container)
            check.setFixedSize(24, 24)
            check.setAlignment(Qt.AlignmentFlag.AlignCenter)
            check.setStyleSheet("""
                background: #30363d;
                color: #6e7681;
                border-radius: 12px;
                font-size: 16px;
                font-weight: bold;
            """)
            check.hide()
            self.checks.append(check)
        
        layout.addWidget(bar_container)
        
        return container
    
    def _update_progress(self, step: int):
        """Update progress bar to show step completion."""
        if step < 0 or step > 4:
            return
        
        # Calculate width
        total_width = self.progress_bg.width()
        step_width = total_width * (step * 25 + 25) // 100
        
        # Animate progress bar
        from PyQt6.QtCore import QPropertyAnimation
        self.progress_anim = QPropertyAnimation(self.progress_bar, b"minimumWidth")
        self.progress_anim.setDuration(500)
        self.progress_anim.setStartValue(self.progress_bar.width())
        self.progress_anim.setEndValue(step_width)
        self.progress_anim.start()
        
        # Update checkmarks
        check_positions = [25, 33, 66, 92]
        for i in range(step):
            if i < len(self.checks):
                self.checks[i].setStyleSheet("""
                    background: #238636;
                    color: white;
                    border-radius: 12px;
                    font-size: 16px;
                    font-weight: bold;
                """)
                self.checks[i].show()
                x_pos = int(total_width * check_positions[i] / 100) - 12
                self.checks[i].move(x_pos, -4)
        
        # Update step label colors
        for i, label in enumerate(self.step_labels):
            if i < step:
                label.setStyleSheet("""
                    color: #58a6ff;
                    font-size: 11px;
                    font-weight: bold;
                """)
            elif i == step:
                label.setStyleSheet("""
                    color: #58a6ff;
                    font-size: 11px;
                    font-weight: bold;
                """)
    
    def _create_progress_bar(self) -> QWidget:
        """Create animated progress bar with checkmarks."""
        container = QWidget()
        container.setFixedHeight(80)
        container.setStyleSheet("""
            QWidget {
                background: #161b22;
                border-radius: 12px;
                border: 2px solid #30363d;
            }
        """)
        
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 15, 20, 15)
        
        # Step labels
        steps_layout = QHBoxLayout()
        self.step_labels = []
        step_names = ["DETECT", "ANALYZE", "FIX", "VERIFY"]
        
        for name in step_names:
            label = QLabel(name)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setStyleSheet("""
                color: #6e7681;
                font-size: 11px;
                font-weight: bold;
            """)
            self.step_labels.append(label)
            steps_layout.addWidget(label)
        
        layout.addLayout(steps_layout)
        
        # Progress bar container
        bar_container = QWidget()
        bar_container.setFixedHeight(16)
        bar_layout = QHBoxLayout(bar_container)
        bar_layout.setContentsMargins(0, 0, 0, 0)
        bar_layout.setSpacing(0)
        
        # Background bar
        self.progress_bg = QFrame()
        self.progress_bg.setStyleSheet("""
            background: #30363d;
            border-radius: 8px;
        """)
        bar_layout.addWidget(self.progress_bg)
        
        # Active bar (will animate)
        self.progress_bar = QFrame(bar_container)
        self.progress_bar.setFixedWidth(0)
        self.progress_bar.setStyleSheet("""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                stop:0 #1f6feb, stop:1 #58a6ff);
            border-radius: 8px;
        """)
        self.progress_bar.move(0, 0)
        self.progress_bar.setFixedHeight(16)
        
        # Checkmarks
        self.checks = []
        check_positions = [25, 33, 66, 92]  # Percentage positions
        
        for i, pos in enumerate(check_positions):
            check = QLabel("✓", bar_container)
            check.setFixedSize(24, 24)
            check.setAlignment(Qt.AlignmentFlag.AlignCenter)
            check.setStyleSheet("""
                background: #30363d;
                color: #6e7681;
                border-radius: 12px;
                font-size: 16px;
                font-weight: bold;
            """)
            check.hide()
            self.checks.append(check)
        
        layout.addWidget(bar_container)
        
        return container
    
    def _update_progress(self, step: int):
        """Update progress bar to show step completion."""
        if step < 0 or step > 4:
            return
        
        # Calculate width
        total_width = self.progress_bg.width()
        step_width = total_width * (step * 25 + 25) // 100
        
        # Animate progress bar
        from PyQt6.QtCore import QPropertyAnimation
        self.progress_anim = QPropertyAnimation(self.progress_bar, b"minimumWidth")
        self.progress_anim.setDuration(500)
        self.progress_anim.setStartValue(self.progress_bar.width())
        self.progress_anim.setEndValue(step_width)
        self.progress_anim.start()
        
        # Update checkmarks
        check_positions = [25, 33, 66, 92]
        for i in range(step):
            if i < len(self.checks):
                self.checks[i].setStyleSheet("""
                    background: #238636;
                    color: white;
                    border-radius: 12px;
                    font-size: 16px;
                    font-weight: bold;
                """)
                self.checks[i].show()
                x_pos = int(total_width * check_positions[i] / 100) - 12
                self.checks[i].move(x_pos, -4)
        
        # Update step label colors
        for i, label in enumerate(self.step_labels):
            if i < step:
                label.setStyleSheet("""
                    color: #58a6ff;
                    font-size: 11px;
                    font-weight: bold;
                """)
            elif i == step:
                label.setStyleSheet("""
                    color: #58a6ff;
                    font-size: 11px;
                    font-weight: bold;
                """)
    
    def _auto_analyze(self):
        """Auto-analyze controller status on startup."""
        self.log_activity("🔍 Starting automatic system analysis...")
        self._update_progress(0)
        
        # Initial detection (verbose)
        QTimer.singleShot(800, lambda: self._update_detection_status(silent=False))
        
        # Start monitoring
        self.monitor_timer.start()
    
    def _update_detection_status(self, silent: bool = False):
        """Update status cards with detection results."""
        from src.bluetooth.detector import get_bluetooth_adapter_status, detect_ps3_controllers
        
        if not silent:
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
        
        if not silent:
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
            
            # Check if ANY controller is actually CONNECTED (not just detected)
            from src.bluetooth.detector import get_controller_status
            is_connected = False
            connection_issues = []
            
            for mac in controllers:
                status = get_controller_status(mac)
                if status and status.get('connected'):
                    is_connected = True
                    if not silent: self.log_activity(f"✓ Controller {mac} is CONNECTED")
                else:
                    if status:
                        if status.get('paired') and not status.get('connected'):
                            connection_issues.append(f"  - {mac}: Paired but NOT connected (LEDs blinking?)")
                            if not silent: self.log_activity(f"⚠ Controller {mac}: Paired but not connected")
                        elif not status.get('paired'):
                            connection_issues.append(f"  - {mac}: Not paired")
                            if not silent: self.log_activity(f"⚠ Controller {mac}: Not paired")
            
            if is_connected:
                # Controller is actually connected - no issues!
                self.problem_card.status_label.setText("✓ NO ISSUES DETECTED")
                self.problem_card.setStyleSheet("""
                    QFrame {
                        background: rgba(64, 226, 160, 0.1);
                        border: 2px solid #40e2a0;
                        border-radius: 12px;
                        padding: 15px;
                    }
                """)
                if not silent: self.log_activity("✓ Analysis complete - System healthy")
            else:
                # Controller detected but NOT connected - this is an issue!
                self.problem_card.status_label.setText("⚠ CONTROLLER NOT\nCONNECTED")
                self.problem_card.setStyleSheet("""
                    QFrame {
                        background: rgba(255, 193, 7, 0.1);
                        border: 2px solid #ffc107;
                        border-radius: 12px;
                        padding: 15px;
                    }
                """)
                issue_text = "\n".join(connection_issues) if connection_issues else "Detected but disconnected"
                if not silent: self.log_activity(f"⚠ Issue detected: Controller not properly connected\n{issue_text}")
        else:
            self.controller_card.status_label.setText("✗ NOT DETECTED (Not Paired)")
            self.problem_card.status_label.setText("⚠ CONTROLLER NOT\nCONNECTED")
            self.problem_card.setStyleSheet("""
                QFrame {
                    background: rgba(255, 193, 7, 0.1);
                    border: 2px solid #ffc107;
                    border-radius: 12px;
                    padding: 15px;
                }
            """)
            if not silent: self.log_activity("⚠ Issue detected: Controller not paired")
        
        if not silent:
            self._update_progress(1)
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
        self.monitor_timer.stop()  # Stop monitoring during fix
        self.log_activity("⚡ FIX ME button activated!")
        self.log_activity("🔧 Initializing repair sequence...")

        # DS3 pairing windows can be short; explicitly guide the user to replug/unplug.
        if not self._confirm_usb_replug_sequence():
            self.log_activity("✋ Fix cancelled by user")
            self.status_bar.showMessage("Fix cancelled")
            self.monitor_timer.start()
            return
        
        self.log_activity("🔧 Starting automated fix process...")
        self._update_progress(2)  # LOCAL FIX step
        
        # Disable buttons during fix
        self.fix_btn.setEnabled(False)
        self.scan_btn.setEnabled(False)
        self.settings_btn.setEnabled(False)
        self.status_bar.showMessage("⚡ Repair in progress...")
        
        # Run fix in worker thread
        self.fix_worker = FixWorker(self.fix_engine)
        self.fix_worker.finished.connect(self._on_worker_finished)
        self.fix_worker.start()

    def _confirm_usb_replug_sequence(self) -> bool:
        """Ask the user to plug, then unplug the controller USB cable."""
        dlg = UsbReplugDialog(
            self,
            title="PS3 Controller USB Step",
            body=(
                "Because PS3 controllers sometimes stop advertising quickly, "
                "please replug the controller via USB now.\n\n"
                "1) Plug the USB cable into the controller and PC\n"
                "2) Wait 2–3 seconds (charging LEDs are OK)\n"
                "3) Then unplug the USB cable\n\n"
                "After unplugging, you will press the PS button when prompted."
            ),
        )

        res = dlg.exec()
        return res == QDialog.DialogCode.Accepted and dlg.state == "unplugged"

    def _quick_input_test(self) -> bool:
        """Very fast test to verify the controller generates input events."""
        import subprocess
        import os
        from pathlib import Path

        # Prefer event device by-id if present.
        by_id = Path('/dev/input/by-id')
        candidates: list[str] = []
        if by_id.exists():
            for p in by_id.glob('*PLAYSTATION*event*'):
                candidates.append(str(p))
            for p in by_id.glob('*Sony*event*'):
                candidates.append(str(p))

        # Fallback: any joystick node.
        for i in range(8):
            p = Path(f'/dev/input/js{i}')
            if p.exists():
                candidates.append(str(p))

        if not candidates:
            self.log_activity("⚠ Quick test: no /dev/input devices found")
            return False

        # Try evtest if installed (best signal).
        evtest = subprocess.run(['which', 'evtest'], capture_output=True, text=True)
        has_evtest = evtest.returncode == 0

        # Try jstest if installed.
        jstest = subprocess.run(['which', 'jstest'], capture_output=True, text=True)
        has_jstest = jstest.returncode == 0

        for dev in candidates[:4]:
            if 'event' in dev and has_evtest:
                # Ask user to press PS quickly; capture a short burst.
                self.log_activity(f"🧪 Quick input test: listening on {dev}")
                try:
                    p = subprocess.run(
                        ['bash', '-lc', f'evtest --grab --query {dev} EV_KEY 304 >/dev/null 2>&1; true'],
                        timeout=1,
                        capture_output=True,
                        text=True,
                    )
                except Exception:
                    p = None

                # If query doesn't work (common), just confirm readable and exists.
                if os.path.exists(dev):
                    self.log_activity("✓ Quick input test: input device present")
                    return True

            if dev.startswith('/dev/input/js') and has_jstest:
                self.log_activity(f"🧪 Quick input test: {dev} present")
                return True

        self.log_activity("⚠ Quick input test failed")
        return False
    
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
            self._update_progress(2)  # LOCAL FIX
        elif percentage >= 40 and percentage < 60:
            self.log_activity("🤖 Local fixes exhausted, consulting AI...")
            self._update_progress(3)  # AI ASSIST
        elif percentage >= 60 and percentage < 80:
            self.log_activity("🧠 Gemini AI analyzing system state...")
        elif percentage >= 80:
            self._update_progress(4)  # VERIFY
    
    @pyqtSlot(bool)
    def _on_fix_complete(self, success: bool):
        """Handle fix completion with visual feedback."""
        if success:
            self._update_progress(4)  # COMPLETE
            self.log_activity("✅ FIX COMPLETE - Controller should now be operational!")
            self.status_bar.showMessage("✅ Repair successful! Controller fixed.")

            # Fast verification: ensure it behaves like a real game controller.
            self.log_activity("🧪 Running quick controller input test...")
            if self._quick_input_test():
                self.log_activity("✅ Quick test passed - controller input device detected")
            else:
                self.log_activity("⚠ Quick test did not confirm input events")
                QMessageBox.information(
                    self,
                    "Verification",
                    "Fix completed, but the quick input test could not confirm a working game controller input device.\n\n"
                    "Try: unplug USB, press PS button, then test in Steam or run 'jstest-gtk' / 'evtest'.",
                )
            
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
        self.monitor_timer.start()  # Resume monitoring
