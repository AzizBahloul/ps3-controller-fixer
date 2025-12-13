"""Library of known PS3 controller Bluetooth fixes.

This module now delegates to advanced_fixes.py which implements community-tested,
multi-step solutions that are version-aware and include proper verification steps.
"""
import subprocess
import time
from typing import Dict, Optional
from src.utils.logger import logger
from src.bluetooth.detector import get_controller_status
from src.fixes.advanced_fixes import apply_advanced_fixes


def apply_all_fixes() -> Dict[str, any]:
    """
    Apply all fixes using advanced, community-tested multi-step approach.
    
    This replaces the old retry-based approach with intelligent, sequential
    steps that include proper verification and fallback strategies.
    
    Returns:
        Dictionary with overall result
    """
    logger.info("Starting fix application with advanced community-tested methods")
    
    # Use new advanced fix strategy
    result = apply_advanced_fixes()
    
    return {
        'success': result.get('success', False),
        'message': result.get('final_message'),
        'steps_completed': result.get('steps_completed', []),
        'failed_steps': result.get('failed_steps', [])
    }


# =============================================================================
# LEGACY FIXES (for backward compatibility and manual/direct invocation)
# =============================================================================

def restart_bluetooth_service() -> Dict[str, any]:
    """
    Restart Bluetooth service.
    
    Returns:
        Fix result dictionary
    """
    try:
        result = subprocess.run(
            ['sudo', 'systemctl', 'restart', 'bluetooth'],
            capture_output=True,
            text=True,
            timeout=15,
            check=False
        )
        
        if hasattr(logger, 'log_command_execution'):
            logger.log_command_execution(
                'systemctl restart bluetooth',
                result.returncode,
                result.stdout,
                result.stderr
            )
        
        success = result.returncode == 0
        
        return {
            'applied': True,
            'success': success,
            'error': result.stderr if not success else None
        }
    
    except subprocess.TimeoutExpired:
        return {
            'applied': True,
            'success': False,
            'error': 'Command timed out'
        }
    except Exception as e:
        return {
            'applied': False,
            'success': False,
            'error': str(e)
        }


def reload_bluetooth_modules() -> Dict[str, any]:
    """
    Reload Bluetooth kernel modules.
    
    Returns:
        Fix result dictionary
    """
    try:
        # Remove module
        result1 = subprocess.run(
            ['sudo', 'modprobe', '-r', 'btusb'],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )
        
        time.sleep(1)
        
        # Reload module
        result2 = subprocess.run(
            ['sudo', 'modprobe', 'btusb'],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )
        
        if hasattr(logger, 'log_command_execution'):
            logger.log_command_execution(
                'modprobe -r btusb && modprobe btusb',
                result2.returncode,
                result2.stdout,
                result2.stderr
            )
        
        success = result1.returncode == 0 and result2.returncode == 0
        
        return {
            'applied': True,
            'success': success,
            'error': result2.stderr if not success else None
        }
    
    except subprocess.TimeoutExpired:
        return {
            'applied': True,
            'success': False,
            'error': 'Command timed out'
        }
    except Exception as e:
        return {
            'applied': False,
            'success': False,
            'error': str(e)
        }


def reset_bluetooth_adapter() -> Dict[str, any]:
    """
    Reset Bluetooth adapter using hciconfig.
    
    Returns:
        Fix result dictionary
    """
    try:
        result = subprocess.run(
            ['sudo', 'hciconfig', 'hci0', 'reset'],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )
        
        if hasattr(logger, 'log_command_execution'):
            logger.log_command_execution(
                'hciconfig hci0 reset',
                result.returncode,
                result.stdout,
                result.stderr
            )
        
        success = result.returncode == 0
        
        return {
            'applied': True,
            'success': success,
            'error': result.stderr if not success else None
        }
    
    except subprocess.TimeoutExpired:
        return {
            'applied': True,
            'success': False,
            'error': 'Command timed out'
        }
    except Exception as e:
        return {
            'applied': False,
            'success': False,
            'error': str(e)
        }


def verify_fix_success() -> bool:
    """
    Verify if fix was successful by checking controller connection.
    
    Returns:
        True if controller is now connected
    """
    try:
        # Check for any connected PS3 controller
        from src.bluetooth.detector import detect_ps3_controllers
        
        controllers = detect_ps3_controllers()
        if not controllers:
            return False
        
        # Check if any controller is connected
        for mac in controllers:
            status = get_controller_status(mac)
            if status and status.get('connected'):
                logger.info(f"Controller {mac} is now connected")
                return True
        
        return False
    
    except Exception as e:
        logger.error(f"Error verifying fix: {e}")
        return False
