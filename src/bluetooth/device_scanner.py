"""Bluetooth device discovery and filtering."""
import subprocess
import time
import re
from typing import List, Dict, Optional
from PyQt6.QtCore import QObject, pyqtSignal, QThread
from src.utils.logger import logger


class DeviceScanner(QObject):
    """Bluetooth device scanner with signal support."""
    
    device_found = pyqtSignal(dict)
    scan_progress = pyqtSignal(int)
    scan_complete = pyqtSignal(list)
    
    def __init__(self):
        super().__init__()
    
    def scan_bluetooth_devices(self, duration: int = 15) -> List[Dict[str, any]]:
        """
        Perform Bluetooth device discovery.
        
        Args:
            duration: Scan duration in seconds
            
        Returns:
            List of discovered devices
        """
        logger.info(f"Starting Bluetooth scan for {duration} seconds")
        devices = []
        
        try:
            # Start scanning
            subprocess.run(
                ['bluetoothctl', 'scan', 'on'],
                capture_output=True,
                timeout=5,
                check=False
            )
            
            # Scan for specified duration with progress updates
            for i in range(duration):
                time.sleep(1)
                progress = int((i + 1) / duration * 100)
                self.scan_progress.emit(progress)
                
                # Get current devices
                if i % 3 == 0:  # Check every 3 seconds
                    current_devices = self._get_current_devices()
                    for device in current_devices:
                        if device not in devices:
                            devices.append(device)
                            self.device_found.emit(device)
            
            # Stop scanning
            subprocess.run(
                ['bluetoothctl', 'scan', 'off'],
                capture_output=True,
                timeout=5,
                check=False
            )
            
            logger.info(f"Scan complete, found {len(devices)} devices")
            self.scan_complete.emit(devices)
            return devices
        
        except Exception as e:
            logger.error(f"Error during Bluetooth scan: {e}")
            self.scan_complete.emit(devices)
            return devices
    
    def _get_current_devices(self) -> List[Dict[str, any]]:
        """Get currently discovered devices."""
        try:
            result = subprocess.run(
                ['bluetoothctl', 'devices'],
                capture_output=True,
                text=True,
                timeout=10,
                check=False
            )
            
            if result.returncode != 0:
                return []
            
            devices = []
            for line in result.stdout.split('\n'):
                if line.startswith('Device'):
                    # Extract MAC and name
                    parts = line.split(None, 2)
                    if len(parts) >= 3:
                        mac = parts[1]
                        name = parts[2] if len(parts) > 2 else 'Unknown'
                        devices.append({
                            'mac': mac,
                            'name': name,
                            'device_class': None,
                            'rssi': None
                        })
            
            return devices
        
        except Exception as e:
            logger.error(f"Error getting current devices: {e}")
            return []


def filter_ps3_controllers(devices: List[Dict[str, any]]) -> List[Dict[str, any]]:
    """
    Filter devices to identify PS3 controllers.
    
    Args:
        devices: List of discovered devices
        
    Returns:
        List of PS3 controller devices
    """
    ps3_patterns = [
        'PLAYSTATION(R)3',
        'SIXAXIS',
        'DualShock 3',
        'Wireless Controller',
        'Sony Computer Entertainment'
    ]
    
    ps3_class = '0x508'  # Joystick class
    
    controllers = []
    for device in devices:
        name = device.get('name', '').lower()
        device_class = device.get('device_class', '')
        
        # Check name patterns
        if any(pattern.lower() in name for pattern in ps3_patterns):
            controllers.append(device)
            continue
        
        # Check device class
        if device_class and ps3_class in device_class:
            controllers.append(device)
    
    logger.info(f"Filtered {len(controllers)} PS3 controllers from {len(devices)} devices")
    return controllers


def get_paired_devices() -> List[Dict[str, any]]:
    """
    Get list of already paired devices.
    
    Returns:
        List of paired devices
    """
    try:
        result = subprocess.run(
            ['bluetoothctl', 'paired-devices'],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )
        
        if result.returncode != 0:
            logger.error("Failed to get paired devices")
            return []
        
        devices = []
        for line in result.stdout.split('\n'):
            if line.startswith('Device'):
                parts = line.split(None, 2)
                if len(parts) >= 2:
                    mac = parts[1]
                    name = parts[2] if len(parts) > 2 else 'Unknown'
                    devices.append({
                        'mac': mac,
                        'name': name,
                        'device_class': None,
                        'rssi': None
                    })
        
        logger.info(f"Found {len(devices)} paired devices")
        return devices
    
    except Exception as e:
        logger.error(f"Error getting paired devices: {e}")
        return []
