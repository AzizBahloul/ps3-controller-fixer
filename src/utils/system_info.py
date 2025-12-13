"""System diagnostics collection for troubleshooting."""
import subprocess
from typing import Dict, Any
from pathlib import Path


def run_command(cmd: list, timeout: int = 10) -> str:
    """
    Run command and return output.
    
    Args:
        cmd: Command as list of strings
        timeout: Timeout in seconds
        
    Returns:
        Command output or error message
    """
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False
        )
        if result.returncode == 0:
            return result.stdout.strip()
        return f"ERROR: {result.stderr.strip()}"
    except subprocess.TimeoutExpired:
        return "ERROR: Command timed out"
    except Exception as e:
        return f"ERROR: {str(e)}"


def get_system_info() -> Dict[str, Any]:
    """
    Collect comprehensive system diagnostics.
    
    Returns:
        Dictionary with system information
    """
    info: Dict[str, Any] = {}
    
    # OS information
    try:
        if Path('/etc/os-release').exists():
            with open('/etc/os-release', 'r') as f:
                os_release = {}
                for line in f:
                    if '=' in line:
                        key, val = line.strip().split('=', 1)
                        os_release[key] = val.strip('"')
                info['os_name'] = os_release.get('NAME', 'Unknown')
                info['os_version'] = os_release.get('VERSION', 'Unknown')
        else:
            info['os_name'] = 'Unknown'
            info['os_version'] = 'Unknown'
    except Exception as e:
        info['os_name'] = f"ERROR: {e}"
        info['os_version'] = f"ERROR: {e}"
    
    # Kernel version
    info['kernel_version'] = run_command(['uname', '-r'])
    
    # Bluetooth adapter info
    info['bluetooth_adapter_info'] = run_command(['hciconfig', '-a'])
    
    # Bluetooth service status
    info['bluetooth_service_status'] = run_command(['systemctl', 'status', 'bluetooth'])
    
    # Installed Bluetooth packages
    info['installed_bluetooth_packages'] = run_command(['dpkg', '-l'])
    if not info['installed_bluetooth_packages'].startswith('ERROR'):
        # Filter for bluetooth-related packages
        lines = info['installed_bluetooth_packages'].split('\n')
        bluetooth_lines = [l for l in lines if 'blue' in l.lower()]
        info['installed_bluetooth_packages'] = '\n'.join(bluetooth_lines)
    
    # Loaded kernel modules
    info['loaded_kernel_modules'] = run_command(['lsmod'])
    if not info['loaded_kernel_modules'].startswith('ERROR'):
        lines = info['loaded_kernel_modules'].split('\n')
        bt_lines = [l for l in lines if 'bluetooth' in l.lower() or 'btusb' in l.lower()]
        info['loaded_kernel_modules'] = '\n'.join(bt_lines)
    
    # dmesg Bluetooth errors
    info['dmesg_bluetooth_errors'] = run_command(
        ['dmesg'], timeout=15
    )
    if not info['dmesg_bluetooth_errors'].startswith('ERROR'):
        lines = info['dmesg_bluetooth_errors'].split('\n')
        bt_lines = [l for l in lines if 'bluetooth' in l.lower()]
        info['dmesg_bluetooth_errors'] = '\n'.join(bt_lines[-50:])
    
    # Journal Bluetooth errors
    info['journal_bluetooth_errors'] = run_command(
        ['journalctl', '-u', 'bluetooth', '-n', '50']
    )
    
    # PS3 controller vendor ID
    info['ps3_controller_vendor_id'] = run_command(['lsusb'])
    if not info['ps3_controller_vendor_id'].startswith('ERROR'):
        lines = info['ps3_controller_vendor_id'].split('\n')
        sony_lines = [l for l in lines if 'sony' in l.lower()]
        info['ps3_controller_vendor_id'] = '\n'.join(sony_lines) if sony_lines else 'None detected'
    
    return info


def get_connection_logs() -> str:
    """
    Get detailed Bluetooth connection logs.
    
    Returns:
        Recent Bluetooth logs
    """
    # Try to read syslog
    syslog_path = Path('/var/log/syslog')
    if syslog_path.exists():
        try:
            result = run_command(['grep', '-i', 'bluetooth', str(syslog_path)])
            if not result.startswith('ERROR'):
                lines = result.split('\n')
                return '\n'.join(lines[-100:])  # Last 100 lines
        except Exception:
            pass
    
    # Fallback to journal
    return run_command(['journalctl', '-b', '-n', '100'], timeout=15)
