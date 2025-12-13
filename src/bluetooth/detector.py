"""PS3 controller detection and status monitoring."""
import subprocess
import re
from typing import Optional, Dict, Any
from src.utils.logger import logger


def detect_ps3_controllers() -> list:
    """
    Scan for SIXAXIS or DualShock3 devices.
    
    Returns:
        List of detected PS3 controller MAC addresses
    """
    try:
        result = subprocess.run(
            ['bluetoothctl', 'devices'],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )
        
        if result.returncode != 0:
            logger.error(f"bluetoothctl devices failed: {result.stderr}")
            return []
        
        controllers = []
        ps3_patterns = [
            'PLAYSTATION(R)3',
            'SIXAXIS',
            'DualShock 3',
            'Wireless Controller',
            'Sony Computer Entertainment'
        ]
        
        for line in result.stdout.split('\n'):
            if any(pattern.lower() in line.lower() for pattern in ps3_patterns):
                # Extract MAC address (format: Device XX:XX:XX:XX:XX:XX Name)
                match = re.search(r'([0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2}:[0-9A-Fa-f]{2})', line)
                if match:
                    controllers.append(match.group(1))
        
        return controllers
    
    except subprocess.TimeoutExpired:
        logger.error("bluetoothctl devices timed out")
        return []
    except Exception as e:
        logger.error(f"Error detecting PS3 controllers: {e}")
        return []


def get_controller_status(mac_address: str) -> Optional[Dict[str, Any]]:
    """
    Get detailed status of a PS3 controller.
    
    Args:
        mac_address: Controller MAC address
        
    Returns:
        Dictionary with status info or None on error
    """
    try:
        result = subprocess.run(
            ['bluetoothctl', 'info', mac_address],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )
        
        if result.returncode != 0:
            logger.debug(f"bluetoothctl info failed for {mac_address}")
            return None
        
        output = result.stdout
        
        status = {
            'connected': 'Connected: yes' in output,
            'paired': 'Paired: yes' in output,
            'trusted': 'Trusted: yes' in output,
            'battery': None
        }
        
        # Try to extract battery level
        battery_match = re.search(r'Battery.*?(\d+)', output, re.IGNORECASE)
        if battery_match:
            status['battery'] = int(battery_match.group(1))
        
        return status
    
    except subprocess.TimeoutExpired:
        logger.error(f"bluetoothctl info timed out for {mac_address}")
        return None
    except Exception as e:
        logger.error(f"Error getting controller status: {e}")
        return None


def get_bluetooth_adapter_status() -> Optional[Dict[str, Any]]:
    """
    Get Bluetooth adapter status.
    
    Returns:
        Dictionary with adapter info or None on error
    """
    try:
        # Try hciconfig first
        result = subprocess.run(
            ['hciconfig'],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )
        
        status = {
            'enabled': False,
            'powered': False,
            'discovering': False,
            'adapter_name': 'Unknown'
        }
        
        if result.returncode == 0 and result.stdout:
            output = result.stdout
            status['enabled'] = 'UP' in output
            status['powered'] = 'RUNNING' in output
            
            # Extract adapter name
            name_match = re.search(r'(hci\d+)', output)
            if name_match:
                status['adapter_name'] = name_match.group(1)
        
        # Try bluetoothctl show for more info
        result2 = subprocess.run(
            ['bluetoothctl', 'show'],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )
        
        if result2.returncode == 0:
            output2 = result2.stdout
            status['powered'] = 'Powered: yes' in output2
            status['discovering'] = 'Discovering: yes' in output2
        
        return status
    
    except subprocess.TimeoutExpired:
        logger.error("Bluetooth adapter status check timed out")
        return None
    except Exception as e:
        logger.error(f"Error getting adapter status: {e}")
        return None


def is_sixaxis_driver_loaded() -> bool:
    """
    Check if sixaxis driver is loaded.
    
    Returns:
        True if sixad module is loaded
    """
    try:
        result = subprocess.run(
            ['lsmod'],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )
        
        if result.returncode == 0:
            return 'sixad' in result.stdout.lower()
        
        return False
    
    except Exception as e:
        logger.error(f"Error checking sixaxis driver: {e}")
        return False
