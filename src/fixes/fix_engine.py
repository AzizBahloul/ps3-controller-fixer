"""Main fix orchestration engine with fallback chain (MVP version)."""
from enum import Enum
from typing import Optional
import time
from PyQt6.QtCore import QObject, pyqtSignal
from config.settings import settings
from src.utils.logger import logger
from src.fixes import local_fixes
from src.fixes.command_validator import validate_commands


class FixState(Enum):
    """Fix process states."""
    IDLE = "idle"
    DETECTING = "detecting"
    APPLYING_LOCAL_FIXES = "applying_local_fixes"
    RETRYING = "retrying"
    AI_FALLBACK = "ai_fallback"
    APPLYING_AI_FIX = "applying_ai_fix"
    SUCCESS = "success"
    FAILED = "failed"


class FixEngine(QObject):
    """Main fix orchestration engine."""
    
    progress_update = pyqtSignal(int, str)
    fix_complete = pyqtSignal(bool)
    fix_failed = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.state = FixState.IDLE
        self.fix_history = []
    
    def start_fix_process(self):
        """Main entry point for fix process."""
        logger.info("=== Starting fix process ===")
        self.state = FixState.DETECTING
        self.progress_update.emit(0, "Detecting issue...")
        
        try:
            # Apply local fixes
            self.state = FixState.APPLYING_LOCAL_FIXES
            attempts = max(1, int(settings.RETRY_ATTEMPTS))
            delay = float(settings.RETRY_DELAY)

            last_result = None
            for attempt in range(1, attempts + 1):
                pct = 20 + int((attempt - 1) / max(1, attempts) * 20)
                self.progress_update.emit(pct, f"Applying local fixes (attempt {attempt}/{attempts})...")

                last_result = local_fixes.apply_all_fixes()
                if last_result.get('success'):
                    self.state = FixState.SUCCESS
                    self.progress_update.emit(100, "Fix successful!")
                    self.fix_complete.emit(True)
                    logger.info("Fix process completed successfully")
                    return

                if attempt < attempts:
                    self.state = FixState.RETRYING
                    self.progress_update.emit(pct + 5, f"Retrying in {delay:.1f}s...")
                    time.sleep(delay)

            result = last_result or {'success': False}
            
            # If local fixes failed, try AI fallback if enabled
            if settings.AI_FALLBACK_ENABLED:
                self.state = FixState.AI_FALLBACK
                self.progress_update.emit(50, "Trying AI-powered solution...")
                
                ai_result = self._apply_ai_fix()
                
                if ai_result:
                    self.state = FixState.SUCCESS
                    self.progress_update.emit(100, "AI fix successful!")
                    self.fix_complete.emit(True)
                    logger.info("AI fix completed successfully")
                    return
            
            # All fixes failed
            self.state = FixState.FAILED
            self.progress_update.emit(100, "All fixes failed")
            self.fix_failed.emit("All attempted fixes failed to resolve the issue")
            logger.error("Fix process failed - all attempts exhausted")
        
        except Exception as e:
            self.state = FixState.FAILED
            error_msg = f"Fix process error: {str(e)}"
            logger.error(error_msg)
            self.fix_failed.emit(error_msg)
    
    def _apply_ai_fix(self) -> bool:
        """
        Apply AI-generated fix.
        
        Returns:
            True if AI fix succeeded
        """
        try:
            from src.ai.gemini_client import get_ai_solution
            from src.ai.solution_parser import parse_solution
            from src.utils.system_info import get_system_info
            import subprocess
            
            # Get system info
            system_info = get_system_info()
            
            # Get AI solution
            self.progress_update.emit(60, "Consulting AI...")
            ai_response = get_ai_solution(
                problem_description="PS3 controller not connecting via Bluetooth",
                system_info=system_info,
                failed_fixes=self.fix_history
            )
            
            if not ai_response:
                logger.error("AI solution generation failed")
                return False
            
            # Parse solution
            self.progress_update.emit(70, "Parsing AI solution...")
            parsed = parse_solution(ai_response)
            
            if not parsed or not parsed.get('is_valid'):
                logger.error("AI solution parsing failed")
                return False
            
            commands = parsed.get('commands', [])
            if not commands:
                logger.error("No commands in AI solution")
                return False
            
            # Validate commands
            self.progress_update.emit(75, "Validating AI commands...")
            validation = validate_commands(commands)
            
            if not validation.safe:
                logger.error(f"Unsafe AI commands detected: {validation.reasons}")
                return False
            
            # Apply commands
            self.state = FixState.APPLYING_AI_FIX
            self.progress_update.emit(80, "Applying AI fix...")
            
            for i, cmd in enumerate(validation.safe_commands):
                logger.info(f"Executing AI command: {cmd}")
                
                try:
                    result = subprocess.run(
                        cmd.split(),
                        capture_output=True,
                        text=True,
                        timeout=30,
                        check=False
                    )
                    
                    logger.log_command_execution(
                        cmd,
                        result.returncode,
                        result.stdout,
                        result.stderr
                    )
                    
                    progress = 80 + int((i + 1) / len(validation.safe_commands) * 15)
                    self.progress_update.emit(progress, f"Executing command {i+1}/{len(validation.safe_commands)}")
                
                except Exception as e:
                    logger.error(f"Error executing AI command: {e}")
            
            # Verify fix
            self.progress_update.emit(95, "Verifying fix...")
            if local_fixes.verify_fix_success():
                return True
            
            return False
        
        except Exception as e:
            logger.error(f"Error in AI fix process: {e}")
            return False
