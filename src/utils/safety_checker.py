"""Pre-execution safety validation for shell commands."""
import re
from typing import Dict, List, Any
from config.settings import settings


class SafetyResult:
    """Result of safety check."""
    
    def __init__(self, safe: bool, risk_level: str, reversible: bool,
                 requires_confirmation: bool, warnings: List[str]):
        self.safe = safe
        self.risk_level = risk_level
        self.reversible = reversible
        self.requires_confirmation = requires_confirmation
        self.warnings = warnings
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            'safe': self.safe,
            'risk_level': self.risk_level,
            'reversible': self.reversible,
            'requires_confirmation': self.requires_confirmation,
            'warnings': self.warnings
        }


def is_safe_to_execute(command: str) -> SafetyResult:
    """
    Check if command is safe to execute.
    
    Args:
        command: Shell command to validate
        
    Returns:
        SafetyResult with safety assessment
    """
    warnings = []
    risk_score = 0
    
    # Check for dangerous commands
    dangerous = settings.DANGEROUS_COMMANDS_BLACKLIST
    for dangerous_cmd in dangerous:
        if dangerous_cmd in command:
            warnings.append(f"Contains dangerous command: {dangerous_cmd}")
            risk_score += 50
    
    # Check for critical system file modifications
    critical_paths = ['/etc/fstab', '/boot', '/etc/passwd', '/etc/shadow', '/etc/sudoers']
    for path in critical_paths:
        if path in command:
            warnings.append(f"Modifies critical system file: {path}")
            risk_score += 30
    
    # Check for command injection patterns
    injection_patterns = [r';\s*rm', r'\|\s*rm', r'`.*`', r'\$\(.*\)']
    for pattern in injection_patterns:
        if re.search(pattern, command):
            warnings.append(f"Potential command injection detected")
            risk_score += 40
    
    # Check for path traversal
    if '../' in command or '~root' in command:
        warnings.append("Path traversal detected")
        risk_score += 20
    
    # Check if modifies system files outside allowed areas
    write_operators = ['>', '>>', 'tee']
    has_write = any(op in command for op in write_operators)
    if has_write:
        allowed_paths = ['/tmp', '/var/cache', '/home']
        if not any(path in command for path in allowed_paths):
            warnings.append("Writes to system area")
            risk_score += 25
    
    # Check for package operations
    if 'apt-get' in command or 'dpkg' in command:
        if 'remove' in command or 'purge' in command:
            warnings.append("Removes packages")
            risk_score += 15
        if 'install' in command:
            warnings.append("Installs packages")
            risk_score += 10
    
    # Check for kernel module operations
    if 'modprobe' in command or 'insmod' in command or 'rmmod' in command:
        warnings.append("Modifies kernel modules")
        risk_score += 15
    
    # Determine risk level
    if risk_score >= 70:
        risk_level = "CRITICAL"
        safe = False
        reversible = False
    elif risk_score >= 50:
        risk_level = "HIGH"
        safe = False
        reversible = False
    elif risk_score >= 30:
        risk_level = "MEDIUM"
        safe = True
        reversible = False
    elif risk_score >= 10:
        risk_level = "LOW"
        safe = True
        reversible = True
    else:
        risk_level = "SAFE"
        safe = True
        reversible = True
    
    # Requires confirmation for MEDIUM and above
    requires_confirmation = risk_level in ["MEDIUM", "HIGH", "CRITICAL"]
    
    return SafetyResult(
        safe=safe,
        risk_level=risk_level,
        reversible=reversible,
        requires_confirmation=requires_confirmation,
        warnings=warnings
    )
