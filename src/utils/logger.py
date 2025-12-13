"""Centralized logging system with GUI integration."""
import logging
import threading
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional
from PyQt6.QtCore import QObject, pyqtSignal


class QtLogHandler(logging.Handler, QObject):
    """Custom log handler that emits Qt signals for GUI updates."""
    
    log_message = pyqtSignal(str, str)  # level, message
    
    def __init__(self):
        logging.Handler.__init__(self)
        QObject.__init__(self)
    
    def emit(self, record):
        """Emit log record as Qt signal."""
        try:
            msg = self.format(record)
            self.log_message.emit(record.levelname, msg)
        except Exception:
            self.handleError(record)


class Logger:
    """Singleton logger with file and GUI output."""
    
    _instance: Optional['Logger'] = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """Initialize logger with file and GUI handlers."""
        if hasattr(self, '_initialized'):
            return
        
        self._initialized = True
        self._lock = threading.Lock()
        
        # Create log directory
        log_dir = Path.home() / '.ps3_controller_fixer' / 'logs'
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Configure main logger
        self.logger = logging.getLogger('ps3_controller_fixer')
        self.logger.setLevel(logging.DEBUG)
        
        # File handler with rotation
        log_file = log_dir / 'app.log'
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5
        )
        file_handler.setLevel(logging.DEBUG)
        
        # Debug file handler
        debug_log_file = log_dir / 'debug.log'
        debug_handler = RotatingFileHandler(
            debug_log_file,
            maxBytes=10*1024*1024,
            backupCount=5
        )
        debug_handler.setLevel(logging.DEBUG)
        
        # Formatter
        formatter = logging.Formatter(
            '[%(asctime)s] [%(levelname)s] [%(filename)s:%(lineno)d] %(message)s',
            datefmt='%H:%M:%S.%f'
        )
        file_handler.setFormatter(formatter)
        debug_handler.setFormatter(formatter)
        
        # Add handlers
        self.logger.addHandler(file_handler)
        self.logger.addHandler(debug_handler)
        
        # Qt handler for GUI (added later when GUI is ready)
        self.qt_handler: Optional[QtLogHandler] = None
    
    def add_gui_handler(self, handler: QtLogHandler):
        """Add Qt handler for GUI updates."""
        if self.qt_handler:
            self.logger.removeHandler(self.qt_handler)
        
        formatter = logging.Formatter(
            '[%(asctime)s] [%(levelname)s] %(message)s',
            datefmt='%H:%M:%S.%f'
        )
        handler.setFormatter(formatter)
        handler.setLevel(logging.INFO)
        
        self.qt_handler = handler
        self.logger.addHandler(handler)
    
    def debug(self, msg: str):
        """Log debug message."""
        with self._lock:
            self.logger.debug(msg)
    
    def info(self, msg: str):
        """Log info message."""
        with self._lock:
            self.logger.info(msg)
    
    def warning(self, msg: str):
        """Log warning message."""
        with self._lock:
            self.logger.warning(msg)
    
    def error(self, msg: str):
        """Log error message."""
        with self._lock:
            self.logger.error(msg)
    
    def log_command_execution(self, command: str, returncode: int, 
                             stdout: str, stderr: str):
        """Log command execution details."""
        with self._lock:
            self.logger.debug(f"Command: {command}")
            self.logger.debug(f"Return code: {returncode}")
            if stdout:
                self.logger.debug(f"STDOUT: {stdout[:500]}")
            if stderr:
                self.logger.debug(f"STDERR: {stderr[:500]}")
    
    def log_fix_attempt(self, fix_name: str, success: bool, error: Optional[str] = None):
        """Log fix attempt result."""
        with self._lock:
            if success:
                self.logger.info(f"Fix '{fix_name}' applied successfully")
            else:
                self.logger.warning(f"Fix '{fix_name}' failed: {error}")
    
    def log_ai_interaction(self, prompt_summary: str, response_summary: str, api_time: float):
        """Log AI API interaction."""
        with self._lock:
            self.logger.info(f"AI request: {prompt_summary[:100]}...")
            self.logger.info(f"AI response: {response_summary[:100]}...")
            self.logger.debug(f"API call took {api_time:.2f}s")


# Singleton instance
logger = Logger()
