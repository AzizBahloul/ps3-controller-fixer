"""Safety validation for shell commands before execution."""
import shlex
from typing import List, Dict, Any
from config.settings import settings
from src.utils.logger import logger


class ValidationResult:
    """Result of command validation."""
    
    def __init__(self, safe: bool, safe_commands: List[str], 
                 unsafe_commands: List[str], reasons: List[str]):
        self.safe = safe
        self.safe_commands = safe_commands
        self.unsafe_commands = unsafe_commands
        self.reasons = reasons
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'safe': self.safe,
            'safe_commands': self.safe_commands,
            'unsafe_commands': self.unsafe_commands,
            'reasons': self.reasons
        }


def validate_commands(commands: List[str]) -> ValidationResult:
    """
    Validate list of shell commands against safety rules.
    
    Args:
        commands: List of shell commands to validate
        
    Returns:
        ValidationResult with safety assessment
    """
    safe_commands = []
    unsafe_commands = []
    reasons = []
    
    whitelist = settings.SAFE_COMMANDS_WHITELIST
    blacklist = settings.DANGEROUS_COMMANDS_BLACKLIST
    
    for cmd in commands:
        is_safe, cmd_reasons = _validate_single_command(cmd, whitelist, blacklist)
        
        if is_safe:
            safe_commands.append(cmd)
        else:
            unsafe_commands.append(cmd)
            reasons.extend(cmd_reasons)
    
    overall_safe = len(unsafe_commands) == 0
    
    if overall_safe:
        logger.info(f"All {len(commands)} commands validated as safe")
    else:
        logger.warning(f"{len(unsafe_commands)} unsafe commands detected")
    
    return ValidationResult(
        safe=overall_safe,
        safe_commands=safe_commands,
        unsafe_commands=unsafe_commands,
        reasons=reasons
    )


def _validate_single_command(command: str, whitelist: List[str], 
                             blacklist: List[str]) -> tuple:
    """
    Validate a single command.
    
    Returns:
        Tuple of (is_safe: bool, reasons: List[str])
    """
    reasons = []
    
    # Parse command
    try:
        tokens = shlex.split(command)
    except ValueError:
        reasons.append(f"Invalid shell syntax: {command}")
        return False, reasons
    
    if not tokens:
        reasons.append("Empty command")
        return False, reasons
    
    base_command = tokens[0].split('/')[-1]  # Get command name without path
    
    # Check blacklist first
    for dangerous in blacklist:
        if dangerous in command:
            reasons.append(f"Contains blacklisted command/pattern: {dangerous}")
            return False, reasons
    
    # Check if base command is in whitelist
    if base_command not in whitelist and not base_command.startswith('sudo'):
        reasons.append(f"Command '{base_command}' not in whitelist")
        return False, reasons
    
    # If using sudo, check the actual command
    if base_command == 'sudo' and len(tokens) > 1:
        actual_command = tokens[1].split('/')[-1]
        if actual_command not in whitelist:
            reasons.append(f"Sudo command '{actual_command}' not in whitelist")
            return False, reasons
    
    # Check for command injection patterns
    dangerous_chars = [';', '&&', '||', '|', '`', '$(']
    for char in dangerous_chars:
        if char in command and char != '|':  # Allow single pipes for grep, etc.
            # Exception: Allow pipe for specific safe patterns
            if char == '|' and any(safe in command for safe in ['grep', 'tail', 'head', 'tee']):
                continue
            reasons.append(f"Potentially dangerous pattern: {char}")
            return False, reasons
    
    # Check for path traversal
    if '../' in command or '/root' in command:
        reasons.append("Path traversal detected")
        return False, reasons
    
    # Check for critical file modifications
    critical_files = ['/etc/fstab', '/boot/', '/etc/passwd', '/etc/shadow']
    for critical in critical_files:
        if critical in command:
            reasons.append(f"Modifies critical file: {critical}")
            return False, reasons
    
    return True, reasons
