"""Real-time Bluetooth controller status widget."""
from PyQt6.QtWidgets import QWidget, QGridLayout, QLabel
from PyQt6.QtCore import QTimer, pyqtSignal
from PyQt6.QtGui import QFont
from src.bluetooth.detector import (
    detect_ps3_controllers,
    get_controller_status,
    get_bluetooth_adapter_status
)


class StatusDisplay(QWidget):
    """Real-time status display for PS3 controllers."""
    
    status_changed = pyqtSignal(dict)
    
    def __init__(self):
        super().__init__()
        self._init_ui()
        self._setup_timer()
    
    def _init_ui(self):
        """Initialize UI components."""
        layout = QGridLayout()
        
        # Title
        title = QLabel("Bluetooth Status")
        title_font = QFont()
        title_font.setPointSize(12)
        title_font.setBold(True)
        title.setFont(title_font)
        
        # Status labels
        self.controller_status_label = QLabel("Controller: Checking...")
        self.controller_status_label.setStyleSheet("color: gray;")
        
        self.adapter_status_label = QLabel("Adapter: Checking...")
        self.adapter_status_label.setStyleSheet("color: gray;")
        
        self.mac_label = QLabel("MAC: N/A")
        self.mac_label.setStyleSheet("color: gray; font-family: monospace;")
        
        # Add to layout
        layout.addWidget(title, 0, 0, 1, 2)
        layout.addWidget(QLabel("Controller:"), 1, 0)
        layout.addWidget(self.controller_status_label, 1, 1)
        layout.addWidget(QLabel("Adapter:"), 2, 0)
        layout.addWidget(self.adapter_status_label, 2, 1)
        layout.addWidget(QLabel("MAC Address:"), 3, 0)
        layout.addWidget(self.mac_label, 3, 1)
        
        self.setLayout(layout)
    
    def _setup_timer(self):
        """Setup auto-refresh timer."""
        self.timer = QTimer()
        self.timer.timeout.connect(self._update_status)
        self.timer.start(2000)  # Update every 2 seconds
    
    def _update_status(self):
        """Update status information."""
        # Check adapter
        adapter_status = get_bluetooth_adapter_status()
        if adapter_status:
            if adapter_status.get('powered'):
                self.adapter_status_label.setText("Enabled")
                self.adapter_status_label.setStyleSheet("color: green; font-weight: bold;")
            else:
                self.adapter_status_label.setText("Disabled")
                self.adapter_status_label.setStyleSheet("color: red; font-weight: bold;")
        else:
            self.adapter_status_label.setText("Not Found")
            self.adapter_status_label.setStyleSheet("color: red; font-weight: bold;")
        
        # Check controllers
        controllers = detect_ps3_controllers()
        
        if not controllers:
            self.controller_status_label.setText("Disconnected")
            self.controller_status_label.setStyleSheet("color: red; font-weight: bold;")
            self.mac_label.setText("N/A")
            self.mac_label.setStyleSheet("color: gray; font-family: monospace;")
            return
        
        # Check first controller
        mac = controllers[0]
        status = get_controller_status(mac)
        
        if status and status.get('connected'):
            self.controller_status_label.setText("Connected")
            self.controller_status_label.setStyleSheet("color: green; font-weight: bold;")
            self.mac_label.setText(mac)
            self.mac_label.setStyleSheet("color: green; font-family: monospace;")
        elif status and status.get('paired'):
            self.controller_status_label.setText("Paired (Not Connected)")
            self.controller_status_label.setStyleSheet("color: orange; font-weight: bold;")
            self.mac_label.setText(mac)
            self.mac_label.setStyleSheet("color: orange; font-family: monospace;")
        else:
            self.controller_status_label.setText("Detected (Not Paired)")
            self.controller_status_label.setStyleSheet("color: yellow; font-weight: bold;")
            self.mac_label.setText(mac)
            self.mac_label.setStyleSheet("color: gray; font-family: monospace;")
        
        # Emit status change
        self.status_changed.emit({
            'mac': mac,
            'status': status
        })
    
    def force_update(self):
        """Force immediate status update."""
        self._update_status()
