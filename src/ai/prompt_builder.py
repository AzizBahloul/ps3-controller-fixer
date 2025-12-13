"""Constructs optimized prompts for Gemini API."""
from typing import Dict, Any, List


def build_diagnostic_prompt(problem: str, system_info: Dict[str, Any], 
                            failed_fixes: List[str]) -> str:
    """
    Build structured diagnostic prompt for Gemini.
    
    Args:
        problem: Problem description
        system_info: System diagnostics dictionary
        failed_fixes: List of already attempted fixes
        
    Returns:
        Formatted prompt string
    """
    prompt = """# SYSTEM CONTEXT
You are an expert Linux system administrator specializing in Bluetooth troubleshooting for PS3 controllers on Ubuntu/Debian systems.

# PROBLEM STATEMENT
{problem}

# SYSTEM INFORMATION
OS: {os_name} {os_version}
Kernel: {kernel_version}

## Bluetooth Adapter Status
{adapter_info}

## Bluetooth Service Status
{service_status}

## Loaded Modules
{modules}

## Recent Errors
{errors}

# FAILED FIXES
The following fixes have already been attempted without success:
{failed_fixes}

# OUTPUT FORMAT
Return ONLY valid JSON with the following structure:
{{
  "diagnosis": "Brief diagnosis of the root cause",
  "commands": ["command1", "command2", "command3"],
  "explanation": "Explanation of what these commands do and why they will fix the issue",
  "confidence": 0.85
}}

# CONSTRAINTS
1. Commands must be safe for unattended execution
2. Avoid destructive operations (no rm -rf, no formatting, no dd)
3. Prefer bluetooth/bluez-specific commands over system-wide changes
4. Use only these approved commands: systemctl, bluetoothctl, hciconfig, rfkill, modprobe
5. Each command must be a single valid bash command
6. Confidence should be a float between 0.0 and 1.0
7. Return ONLY the JSON, no additional text

# EXAMPLE
{{
  "diagnosis": "Bluetooth service is not properly initialized",
  "commands": [
    "sudo systemctl restart bluetooth",
    "sudo rfkill unblock bluetooth"
  ],
  "explanation": "Restarting the Bluetooth service and unblocking it via rfkill will reinitialize the Bluetooth stack",
  "confidence": 0.9
}}
"""
    
    # Format the prompt with actual data
    failed_fixes_text = "\n".join(f"- {fix}" for fix in failed_fixes) if failed_fixes else "None"
    
    formatted_prompt = prompt.format(
        problem=problem,
        os_name=system_info.get('os_name', 'Unknown'),
        os_version=system_info.get('os_version', 'Unknown'),
        kernel_version=system_info.get('kernel_version', 'Unknown'),
        adapter_info=_truncate(system_info.get('bluetooth_adapter_info', 'Not available'), 500),
        service_status=_truncate(system_info.get('bluetooth_service_status', 'Not available'), 500),
        modules=_truncate(system_info.get('loaded_kernel_modules', 'Not available'), 300),
        errors=_truncate(system_info.get('dmesg_bluetooth_errors', 'Not available'), 600),
        failed_fixes=failed_fixes_text
    )
    
    return formatted_prompt


def build_retry_prompt(problem: str, previous_attempt: Dict[str, Any], 
                       error_logs: str) -> str:
    """
    Build prompt for retry after initial AI fix failed.
    
    Args:
        problem: Original problem description
        previous_attempt: Previous AI solution that failed
        error_logs: Error logs from failed attempt
        
    Returns:
        Formatted retry prompt
    """
    prompt = """# RETRY REQUEST
The previous AI-generated fix did not resolve the issue.

# ORIGINAL PROBLEM
{problem}

# PREVIOUS SOLUTION ATTEMPTED
Commands: {commands}
Diagnosis: {diagnosis}

# ERROR LOGS FROM PREVIOUS ATTEMPT
{error_logs}

# NEW APPROACH NEEDED
Provide an alternative solution that addresses why the previous approach failed.
Follow the same JSON format as before.
"""
    
    formatted_prompt = prompt.format(
        problem=problem,
        commands=previous_attempt.get('commands', []),
        diagnosis=previous_attempt.get('diagnosis', 'Unknown'),
        error_logs=_truncate(error_logs, 800)
    )
    
    return formatted_prompt


def _truncate(text: str, max_length: int) -> str:
    """
    Truncate text to maximum length.
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        
    Returns:
        Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length] + "\n... (truncated)"
