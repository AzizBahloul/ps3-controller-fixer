"""Application entry point and orchestrator."""
import sys
import os
import signal
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt

from config.settings import settings
from src.gui.main_window import MainWindow
from src.utils.logger import logger


def check_privileges() -> bool:
    """
    Check if running with sudo/root privileges.
    
    Returns:
        True if running as root
    """
    return os.geteuid() == 0


def show_privilege_error():
    """Show error dialog for insufficient privileges."""
    app = QApplication(sys.argv)
    
    msg = QMessageBox()
    msg.setIcon(QMessageBox.Icon.Warning)
    msg.setWindowTitle("Insufficient Privileges")
    msg.setText("This application requires root privileges to fix Bluetooth issues.")
    msg.setInformativeText("Please launch from the Applications menu or run:\n\nps3-controller-fixer\n\n(The launcher will request privileges automatically)")
    msg.setStandardButtons(QMessageBox.StandardButton.Ok)
    msg.exec()


def setup_signal_handlers():
    """Setup graceful shutdown handlers."""
    def signal_handler(signum, frame):
        logger.info(f"Received signal {signum}, shutting down...")
        QApplication.quit()
    
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)


def main():
    """Main entry point."""
    # Check privileges
    if not check_privileges():
        logger.warning("Application started without root privileges")
        show_privilege_error()
        return 1
    
    logger.info("=== PS3 Controller Fixer Starting ===")
    
    # Setup signal handlers
    setup_signal_handlers()
    
    try:
        # Create Qt application
        app = QApplication(sys.argv)
        app.setApplicationName("PS3 Controller Fixer")
        
        # Create and show main window
        window = MainWindow()
        window.show()
        
        logger.info("GUI initialized successfully")
        
        # Run event loop
        exit_code = app.exec()
        
        logger.info(f"Application exiting with code {exit_code}")
        return exit_code
    
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        return 2


if __name__ == '__main__':
    sys.exit(main())
