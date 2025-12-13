"""Library of known PS3 controller Bluetooth fixes (MVP version)."""
import subprocess
import time
from typing import Dict, Optional
from src.utils.logger import logger
from src.bluetooth.detector import get_controller_status


def apply_all_fixes() -> Dict[str, any]:
    """
    Apply all MVP fixes in priority order.
    
    Returns:
        Dictionary with overall result
    """
    logger.info("Starting fix application sequence (MVP - 3 core fixes)")
    
    fixes = [
        restart_bluetooth_service,
        reload_bluetooth_modules,
        reset_bluetooth_adapter
    ]
    
    results = []
    
    for fix_func in fixes:
        logger.info(f"Applying fix: {fix_func.__name__}")
        result = fix_func()
        results.append(result)
        
        logger.log_fix_attempt(
            fix_name=fix_func.__name__,
            success=result['success'],
            error=result.get('error')
        )
        
        if result['applied'] and result['success']:
            # Wait for system to stabilize
            time.sleep(3)
            
            # Verify fix success
            if verify_fix_success():
                logger.info(f"Fix {fix_func.__name__} succeeded!")
                return {
                    'success': True,
                    'applied_fix': fix_func.__name__,
                    'results': results
                }
        
        # Wait between fixes
        time.sleep(2)
    
    logger.warning("All fixes attempted, none succeeded")
    return {
        'success': False,
        'applied_fix': None,
        'results': results
    }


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
