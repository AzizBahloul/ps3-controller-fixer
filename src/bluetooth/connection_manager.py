"""PS3 controller connection establishment and management."""
import subprocess
import time
from typing import Dict, Optional
from src.utils.logger import logger


def connect_controller(mac_address: str) -> Dict[str, any]:
    """
    Execute connection sequence for PS3 controller.
    
    Args:
        mac_address: Controller MAC address
        
    Returns:
        Dictionary with success status and details
    """
    logger.info(f"Attempting to connect controller {mac_address}")
    
    # Step 1: Trust device
    trust_result = set_controller_trusted(mac_address, True)
    if not trust_result['success']:
        return trust_result
    
    time.sleep(1)
    
    # Step 2: Pair device
    pair_result = _execute_bluetoothctl_command('pair', mac_address, retries=3)
    if not pair_result['success']:
        logger.warning(f"Pairing failed, continuing anyway: {pair_result['error']}")
    
    time.sleep(2)
    
    # Step 3: Connect device
    connect_result = _execute_bluetoothctl_command('connect', mac_address, retries=3)
    
    return connect_result


def disconnect_controller(mac_address: str) -> Dict[str, any]:
    """
    Disconnect PS3 controller.
    
    Args:
        mac_address: Controller MAC address
        
    Returns:
        Dictionary with success status
    """
    logger.info(f"Disconnecting controller {mac_address}")
    return _execute_bluetoothctl_command('disconnect', mac_address)


def remove_controller(mac_address: str) -> Dict[str, any]:
    """
    Remove PS3 controller pairing.
    
    Args:
        mac_address: Controller MAC address
        
    Returns:
        Dictionary with success status
    """
    logger.info(f"Removing controller {mac_address}")
    return _execute_bluetoothctl_command('remove', mac_address)


def set_controller_trusted(mac_address: str, trusted: bool = True) -> Dict[str, any]:
    """
    Set controller trusted status.
    
    Args:
        mac_address: Controller MAC address
        trusted: Whether to trust the device
        
    Returns:
        Dictionary with success status
    """
    action = 'trust' if trusted else 'untrust'
    logger.debug(f"Setting controller {mac_address} trusted={trusted}")
    return _execute_bluetoothctl_command(action, mac_address)


def _execute_bluetoothctl_command(command: str, mac_address: str, 
                                  retries: int = 3) -> Dict[str, any]:
    """
    Execute bluetoothctl command with retry logic.
    
    Args:
        command: Bluetoothctl command (trust, pair, connect, etc.)
        mac_address: Device MAC address
        retries: Number of retry attempts
        
    Returns:
        Dictionary with success, error, and output
    """
    delays = [1, 2, 4]  # Exponential backoff
    
    for attempt in range(retries):
        try:
            result = subprocess.run(
                ['bluetoothctl', command, mac_address],
                capture_output=True,
                text=True,
                timeout=15,
                check=False
            )
            
            output = result.stdout + result.stderr
            logger.debug(f"Command '{command}' attempt {attempt + 1}: {output[:200]}")
            
            # Check for success indicators
            success_indicators = [
                'successful',
                'succeeded',
                'connected',
                'paired',
                'trusted',
                'removed'
            ]
            
            # Check for failure indicators
            failure_indicators = [
                'failed',
                'connection refused',
                'not available',
                'does not exist',
                'no default controller'
            ]
            
            output_lower = output.lower()
            
            if any(indicator in output_lower for indicator in success_indicators):
                logger.info(f"Command '{command}' succeeded for {mac_address}")
                return {
                    'success': True,
                    'error': None,
                    'output': output
                }
            
            if any(indicator in output_lower for indicator in failure_indicators):
                error_msg = f"Command failed: {output[:200]}"
                
                # Retry if not last attempt
                if attempt < retries - 1:
                    logger.warning(f"{error_msg}, retrying in {delays[attempt]}s...")
                    time.sleep(delays[attempt])
                    continue
                
                logger.error(error_msg)
                return {
                    'success': False,
                    'error': error_msg,
                    'output': output
                }
            
            # If no clear indicator, assume success if returncode is 0
            if result.returncode == 0:
                return {
                    'success': True,
                    'error': None,
                    'output': output
                }
            
            # Retry on ambiguous result
            if attempt < retries - 1:
                logger.warning(f"Ambiguous result, retrying in {delays[attempt]}s...")
                time.sleep(delays[attempt])
                continue
            
            return {
                'success': False,
                'error': f"Command returned {result.returncode}",
                'output': output
            }
        
        except subprocess.TimeoutExpired:
            error_msg = f"Command '{command}' timed out"
            if attempt < retries - 1:
                logger.warning(f"{error_msg}, retrying...")
                time.sleep(delays[attempt])
                continue
            
            logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg,
                'output': ''
            }
        
        except Exception as e:
            error_msg = f"Exception during '{command}': {str(e)}"
            logger.error(error_msg)
            return {
                'success': False,
                'error': error_msg,
                'output': ''
            }
    
    return {
        'success': False,
        'error': 'All retries exhausted',
        'output': ''
    }
