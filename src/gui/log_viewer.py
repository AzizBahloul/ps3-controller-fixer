"""Scrollable log display widget."""
from PyQt6.QtWidgets import QTextEdit, QVBoxLayout, QWidget, QPushButton, QHBoxLayout, QFileDialog
from PyQt6.QtGui import QColor, QTextCharFormat, QTextCursor
from PyQt6.QtCore import Qt, pyqtSlot
from datetime import datetime


class LogViewer(QWidget):
    """Scrollable log display with filtering and export."""
    
    def __init__(self):
        super().__init__()
        self._init_ui()
        self._max_lines = 10000
        self._line_count = 0
    
    def _init_ui(self):
        """Initialize UI components."""
        layout = QVBoxLayout()
        
        # Text display
        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setMaximumHeight(300)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        self.clear_btn = QPushButton("Clear Logs")
        self.clear_btn.clicked.connect(self._clear_logs)
        
        self.export_btn = QPushButton("Export Logs")
        self.export_btn.clicked.connect(self._export_logs)
        
        button_layout.addWidget(self.clear_btn)
        button_layout.addWidget(self.export_btn)
        button_layout.addStretch()
        
        layout.addWidget(self.text_edit)
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
    
    @pyqtSlot(str, str)
    def append_log(self, level: str, message: str):
        """
        Append log message with color coding.
        
        Args:
            level: Log level (DEBUG, INFO, WARNING, ERROR)
            message: Log message
        """
        # Color mapping
        colors = {
            'DEBUG': QColor(128, 128, 128),
            'INFO': QColor(0, 0, 0),
            'WARNING': QColor(255, 140, 0),
            'ERROR': QColor(255, 0, 0)
        }
        
        color = colors.get(level, QColor(0, 0, 0))
        
        # Create formatted text
        cursor = self.text_edit.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        
        fmt = QTextCharFormat()
        fmt.setForeground(color)
        
        cursor.insertText(message + '\n', fmt)
        
        # Auto-scroll to bottom
        self.text_edit.setTextCursor(cursor)
        self.text_edit.ensureCursorVisible()
        
        # Manage line limit
        self._line_count += 1
        if self._line_count > self._max_lines:
            self._trim_lines()
    
    def _trim_lines(self):
        """Trim excess lines (circular buffer)."""
        cursor = self.text_edit.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        
        # Remove first 1000 lines
        for _ in range(1000):
            cursor.select(QTextCursor.SelectionType.LineUnderCursor)
            cursor.removeSelectedText()
            cursor.deleteChar()  # Remove newline
        
        self._line_count -= 1000
    
    def _clear_logs(self):
        """Clear all logs."""
        self.text_edit.clear()
        self._line_count = 0
    
    def _export_logs(self):
        """Export logs to file."""
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Export Logs",
            f"ps3_fixer_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
            "Text Files (*.txt);;All Files (*)"
        )
        
        if filename:
            try:
                with open(filename, 'w') as f:
                    f.write(self.text_edit.toPlainText())
            except Exception as e:
                print(f"Error exporting logs: {e}")
