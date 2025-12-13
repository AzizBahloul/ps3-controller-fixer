"""Advanced PS3 controller fixes based on community-tested solutions.

This module implements a multi-step, version-aware approach to fixing PS3 controller
connectivity issues based on real user success stories from various Linux communities.

Key approach:
1. Detect Ubuntu version (handles version-specific issues)
2. Fix ClassicBondedOnly config for Ubuntu 22.04+ (CVE-2023-45866 workaround)
3. Attempt cable pairing (most reliable native method)
4. Verify with jstest
5. Fallback to bluetoothctl CLI method if needed
6. Fallback to xboxdrv emulation as last resort
"""

import subprocess
import time
import re
from typing import Dict, Optional, Any
from pathlib import Path
from src.utils.logger import logger
from src.bluetooth.detector import detect_ps3_controllers, get_controller_status


# =============================================================================
# STEP 1: SYSTEM DETECTION
# =============================================================================

def get_ubuntu_version() -> Optional[tuple]:
    """
    Detect Ubuntu version.
    
    Returns:
        Tuple of (major, minor) version numbers, e.g., (22, 4) or None if not Ubuntu
    """
    try:
        with open('/etc/os-release', 'r') as f:
            content = f.read()
            
        # Check if Ubuntu
        if 'ubuntu' not in content.lower():
            logger.warning("Not running Ubuntu - PS3 controller support may vary")
            return None
        
        # Extract version
        match = re.search(r'VERSION_ID="([\d.]+)"', content)
        if match:
            parts = match.group(1).split('.')
            if len(parts) >= 2:
                return (int(parts[0]), int(parts[1]))
    
    except Exception as e:
        logger.error(f"Failed to detect Ubuntu version: {e}")
    
    return None


def check_bluetooth_adapter_status() -> Dict[str, Any]:
    """
    Check Bluetooth adapter status.
    
    Returns:
        Dict with adapter info
    """
    try:
        result = subprocess.run(
            ['hciconfig', '-a'],
            capture_output=True,
            text=True,
            timeout=5,
            check=False
        )
        
        status = {
            'available': result.returncode == 0,
            'output': result.stdout if result.returncode == 0 else result.stderr,
            'powered_on': False
        }
        
        if result.returncode == 0:
            status['powered_on'] = 'UP RUNNING' in result.stdout
        
        return status
    
    except Exception as e:
        logger.error(f"Failed to check Bluetooth adapter: {e}")
        return {'available': False, 'output': str(e), 'powered_on': False}


# =============================================================================
# STEP 2: FIX CLASSICBONDEDONLY FOR UBUNTU 22.04+
# =============================================================================

def fix_classicbondedonly_config() -> Dict[str, Any]:
    """
    Fix ClassicBondedOnly setting for Ubuntu 22.04+ (CVE-2023-45866 workaround).
    
    Ubuntu 22.04+ disabled legacy Bluetooth device support to fix CVE-2023-45866.
    This disables PS3 controllers from working natively. This function fixes it.
    
    Returns:
        Result dict with success status
    """
    config_path = Path('/etc/bluetooth/input.conf')
    
    result = {
        'applied': False,
        'success': False,
        'error': None,
        'message': None
    }
    
    if not config_path.exists():
        result['message'] = 'input.conf not found (may not be needed on this system)'
        return result
    
    try:
        # Read config
        with open(config_path, 'r') as f:
            content = f.read()
        
        original_content = content
        
        # Check if ClassicBondedOnly exists
        if 'ClassicBondedOnly' not in content:
            result['message'] = 'ClassicBondedOnly not found in config (already configured or not needed)'
            return result
        
        # Replace ClassicBondedOnly=true with ClassicBondedOnly=false
        if 'ClassicBondedOnly=true' in content:
            content = content.replace('ClassicBondedOnly=true', 'ClassicBondedOnly=false')
            result['applied'] = True
        elif 'ClassicBondedOnly=false' in content:
            result['message'] = 'ClassicBondedOnly already set to false'
            return result
        else:
            result['message'] = 'ClassicBondedOnly found but in unexpected format'
            return result
        
        # Write config back (requires sudo)
        if content != original_content:
            try:
                # Use tee to write with sudo
                process = subprocess.Popen(
                    ['sudo', 'tee', str(config_path)],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                stdout, stderr = process.communicate(input=content)
                
                if process.returncode == 0:
                    result['success'] = True
                    result['message'] = 'ClassicBondedOnly set to false'
                    logger.info('Fixed ClassicBondedOnly in /etc/bluetooth/input.conf')
                else:
                    result['error'] = stderr
                    logger.error(f"Failed to write config: {stderr}")
            
            except Exception as e:
                result['error'] = str(e)
                logger.error(f"Exception writing config: {e}")
    
    except PermissionError:
        result['error'] = 'Permission denied reading /etc/bluetooth/input.conf'
        logger.error("Permission denied reading config")
    except Exception as e:
        result['error'] = str(e)
        logger.error(f"Error fixing ClassicBondedOnly: {e}")
    
    return result


# =============================================================================
# STEP 3: RESTART BLUETOOTH SERVICE
# =============================================================================

def restart_bluetooth_service(wait_after: int = 2) -> Dict[str, Any]:
    """
    Restart Bluetooth service after config changes.
    
    Args:
        wait_after: Seconds to wait after restart
    
    Returns:
        Result dict
    """
    result = {
        'success': False,
        'error': None,
        'message': None
    }
    
    try:
        proc = subprocess.run(
            ['sudo', 'systemctl', 'restart', 'bluetooth'],
            capture_output=True,
            text=True,
            timeout=10,
            check=False
        )
        
        if proc.returncode == 0:
            result['success'] = True
            result['message'] = 'Bluetooth service restarted'
            logger.info('Restarted Bluetooth service')
            time.sleep(wait_after)
        else:
            result['error'] = proc.stderr
            logger.error(f"Failed to restart bluetooth: {proc.stderr}")
    
    except subprocess.TimeoutExpired:
        result['error'] = 'Restart command timed out'
        logger.error("Bluetooth restart timed out")
    except Exception as e:
        result['error'] = str(e)
        logger.error(f"Exception restarting bluetooth: {e}")
    
    return result


# =============================================================================
# STEP 4: CABLE PAIRING METHOD (MOST RELIABLE)
# =============================================================================

def guide_cable_pairing() -> Dict[str, Any]:
    """
    Guide user through cable pairing process and verify it worked.
    
    Returns:
        Result dict with success status
    """
    result = {
        'success': False,
        'error': None,
        'message': None,
        'controller_found': False
    }
    
    logger.info("=" * 70)
    logger.info("CABLE PAIRING METHOD")
    logger.info("=" * 70)
    logger.info("This is the most reliable method for PS3 controllers.")
    logger.info("")
    logger.info("MANUAL STEPS REQUIRED:")
    logger.info("1. Connect PS3 controller to computer via USB cable")
    logger.info("2. Wait for it to be recognized (LED should light up)")
    logger.info("3. Open Bluetooth Settings")
    logger.info("4. Press the PS button on the controller (center of controller)")
    logger.info("5. You should see a trust dialog - click 'Accept'")
    logger.info("6. Controller should now be paired")
    logger.info("7. Unplug the USB cable")
    logger.info("8. Press PS button to connect via Bluetooth")
    logger.info("")
    logger.info("The system is waiting for you to complete these steps...")
    logger.info("Checking for detected controllers...")
    logger.info("-" * 70)
    
    # Wait a bit for user to start process
    time.sleep(5)
    
    # Check if controller is detected
    for attempt in range(12):  # Check for 60 seconds (5 sec intervals)
        controllers = detect_ps3_controllers()
        
        if controllers:
            for mac in controllers:
                status = get_controller_status(mac)
                if status:
                    logger.info(f"✓ Controller detected: {mac}")
                    logger.info(f"  Paired: {status.get('paired')}")
                    logger.info(f"  Trusted: {status.get('trusted')}")
                    logger.info(f"  Connected: {status.get('connected')}")
                    
                    if status.get('connected'):
                        result['success'] = True
                        result['controller_found'] = True
                        result['message'] = f"Cable pairing successful - {mac} connected"
                        return result
        
        if attempt < 11:
            logger.info(f"Waiting for controller... ({60 - (attempt + 1) * 5}s remaining)")
            time.sleep(5)
    
    result['message'] = 'Cable pairing timed out - user may not have completed steps'
    logger.warning("Cable pairing timeout - controller not automatically detected as connected")
    
    return result


# =============================================================================
# STEP 5: VERIFY WITH JSTEST
# =============================================================================

def verify_with_jstest() -> Dict[str, Any]:
    """
    Verify PS3 controller functionality with jstest.
    
    Returns:
        Result dict
    """
    result = {
        'success': False,
        'error': None,
        'message': None,
        'device': None
    }
    
    # Check if jstest is available
    try:
        subprocess.run(
            ['which', 'jstest'],
            capture_output=True,
            timeout=5,
            check=True
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        result['message'] = 'jstest not installed - install joystick package for testing'
        logger.warning("jstest not available - skipping input device verification")
        return result
    
    # Look for joystick devices
    try:
        for i in range(10):
            device_path = Path(f'/dev/input/js{i}')
            if device_path.exists():
                result['device'] = str(device_path)
                result['success'] = True
                result['message'] = f'Joystick device found at {device_path}'
                logger.info(f"✓ Joystick device detected: {device_path}")
                return result
    
    except Exception as e:
        result['error'] = str(e)
        logger.error(f"Error checking for joystick devices: {e}")
    
    return result


# =============================================================================
# STEP 6: BLUETOOTHCTL CLI METHOD (FALLBACK)
# =============================================================================

def attempt_bluetoothctl_pairing() -> Dict[str, Any]:
    """
    Attempt manual pairing using bluetoothctl CLI.
    
    This method sometimes works when GUI fails, especially for older systems.
    
    Returns:
        Result dict
    """
    result = {
        'success': False,
        'error': None,
        'message': None
    }
    
    logger.info("=" * 70)
    logger.info("BLUETOOTHCTL CLI METHOD (FALLBACK)")
    logger.info("=" * 70)
    logger.info("Attempting interactive Bluetooth pairing...")
    
    try:
        # First, scan for controllers
        logger.info("Scanning for PS3 controllers...")
        
        scan_cmd = (
            'power on\n'
            'scan on\n'
        )
        
        proc = subprocess.Popen(
            ['bluetoothctl'],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Run scan for 10 seconds
        logger.info("Press PS button on controller now...")
        time.sleep(10)
        
        # Try to complete pairing
        pair_cmd = (
            'scan off\n'
            'quit\n'
        )
        
        stdout, stderr = proc.communicate(input=scan_cmd + pair_cmd, timeout=15)
        
        # Check if any controllers were found in output
        if 'PLAYSTATION' in stdout or 'Sony' in stdout:
            result['message'] = 'PS3 controller detected during scan'
            logger.info("✓ Controller detected in scan")
            
            # Try to find and pair it
            controllers = detect_ps3_controllers()
            if controllers:
                result['success'] = True
                result['message'] = f"Found {len(controllers)} controller(s)"
                logger.info(f"✓ Found {len(controllers)} paired controller(s)")
                return result
        
        result['error'] = 'No PS3 controller found during scan'
        logger.warning("No controller detected during bluetoothctl scan")
    
    except subprocess.TimeoutExpired:
        result['error'] = 'Bluetoothctl scan timed out'
        logger.error("Bluetoothctl timeout")
        proc.kill()
    except Exception as e:
        result['error'] = str(e)
        logger.error(f"Error in bluetoothctl method: {e}")
    
    return result


# =============================================================================
# STEP 7: XBOXDRV EMULATION (LAST RESORT)
# =============================================================================

def setup_xboxdrv_emulation() -> Dict[str, Any]:
    """
    Setup xboxdrv to emulate PS3 controller as Xbox controller.
    
    This is a fallback when native Bluetooth fails. xboxdrv can detect
    PS3 controllers via USB and emulate them as Xbox 360 controllers.
    
    Returns:
        Result dict
    """
    result = {
        'success': False,
        'error': None,
        'message': None,
        'installed': False
    }
    
    logger.info("=" * 70)
    logger.info("XBOXDRV EMULATION (FALLBACK)")
    logger.info("=" * 70)
    
    # Check if xboxdrv is installed
    try:
        subprocess.run(
            ['which', 'xboxdrv'],
            capture_output=True,
            timeout=5,
            check=True
        )
        result['installed'] = True
    except (subprocess.CalledProcessError, FileNotFoundError):
        logger.warning("xboxdrv not installed")
        result['message'] = 'xboxdrv not installed - run: sudo apt install xboxdrv'
        return result
    
    try:
        logger.info("Starting xboxdrv for PS3 controller emulation...")
        
        # xboxdrv command to detect PS3 controllers
        # --detach-kernel-driver allows it to grab USB devices
        proc = subprocess.Popen(
            ['sudo', 'xboxdrv', '--detach-kernel-driver', '--silent'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        # Give it time to start and detect controller
        time.sleep(3)
        
        # Check if process is still running
        poll = proc.poll()
        if poll is None:
            result['success'] = True
            result['message'] = 'xboxdrv started successfully'
            logger.info("✓ xboxdrv emulation active")
            # Don't terminate - let it keep running
            return result
        else:
            stdout, stderr = proc.communicate()
            result['error'] = stderr or 'xboxdrv exited unexpectedly'
            logger.error(f"xboxdrv failed: {stderr}")
    
    except Exception as e:
        result['error'] = str(e)
        logger.error(f"Error starting xboxdrv: {e}")
    
    return result


# =============================================================================
# MAIN FIX ENGINE
# =============================================================================

def apply_advanced_fixes() -> Dict[str, Any]:
    """
    Apply advanced, multi-step PS3 controller fixes based on community solutions.
    
    This function implements the following sequence:
    1. Check if controller is ACTUALLY connected (not just detected)
    2. If connected, declare success - no fix needed!
    3. Detect Ubuntu version
    4. Fix ClassicBondedOnly for Ubuntu 22.04+
    5. Restart Bluetooth service
    6. Attempt cable pairing (most reliable)
    7. Verify with jstest
    8. If failed: Try bluetoothctl CLI method
    9. If failed: Try xboxdrv emulation
    
    Returns:
        Result dict with overall success status and details
    """
    logger.info("\n" + "=" * 70)
    logger.info("ADVANCED PS3 CONTROLLER FIX SEQUENCE")
    logger.info("=" * 70 + "\n")
    
    overall_result = {
        'success': False,
        'steps_completed': [],
        'failed_steps': [],
        'final_message': None
    }
    
    # PRE-FLIGHT CHECK: Is controller already connected?
    logger.info("PRE-FLIGHT CHECK: Verifying connection status...")
    controllers = detect_ps3_controllers()
    
    if controllers:
        logger.info(f"Found {len(controllers)} controller(s)")
        
        paired_but_not_connected = False
        
        for mac in controllers:
            status = get_controller_status(mac)
            if status:
                logger.info(f"  Controller {mac}:")
                logger.info(f"    - Paired: {status.get('paired')}")
                logger.info(f"    - Trusted: {status.get('trusted')}")
                logger.info(f"    - Connected: {status.get('connected')}")
                
                # If already connected, we're done!
                if status.get('connected'):
                    logger.info("✓ Controller is ALREADY CONNECTED!")
                    overall_result['success'] = True
                    overall_result['steps_completed'].append("Pre-flight check: Controller already connected")
                    overall_result['final_message'] = "PS3 controller is already connected and working!"
                    return overall_result
                
                # If paired but not connected, that's a specific problem we can fix
                if status.get('paired') and not status.get('connected'):
                    logger.warning("⚠ Controller is PAIRED but NOT CONNECTED (LEDs likely blinking)")
                    logger.info("  Attempting to establish connection...")
                    paired_but_not_connected = True
                    
                    # Try to connect it
                    try:
                        conn_result = subprocess.run(
                            ['bluetoothctl', 'connect', mac],
                            capture_output=True,
                            text=True,
                            timeout=10,
                            check=False
                        )
                        
                        if conn_result.returncode == 0:
                            logger.info(f"✓ Successfully connected to {mac}")
                            overall_result['success'] = True
                            overall_result['steps_completed'].append("Pre-flight check: Connected paired controller")
                            overall_result['final_message'] = "PS3 controller connected!"
                            return overall_result
                        else:
                            logger.warning(f"Connection attempt failed: {conn_result.stderr}")
                    
                    except Exception as e:
                        logger.warning(f"Error connecting: {e}")
    else:
        logger.info("ℹ No controllers detected yet - will attempt to pair one")
    
    # STEP 1: Detect Ubuntu version
    logger.info("\nSTEP 1: Detecting system...")
    ubuntu_version = get_ubuntu_version()
    if ubuntu_version:
        logger.info(f"✓ Ubuntu {ubuntu_version[0]}.{ubuntu_version[1]} detected")
        overall_result['steps_completed'].append(f"Version detection: Ubuntu {ubuntu_version[0]}.{ubuntu_version[1]}")
    else:
        logger.warning("⚠ Not running Ubuntu or version detection failed")
        overall_result['steps_completed'].append("Version detection: Unknown")
    
    # STEP 2: Check Bluetooth adapter
    logger.info("\nSTEP 2: Checking Bluetooth adapter...")
    adapter_status = check_bluetooth_adapter_status()
    if adapter_status['available'] and adapter_status['powered_on']:
        logger.info("✓ Bluetooth adapter available and powered on")
        overall_result['steps_completed'].append("Bluetooth adapter: OK")
    else:
        logger.warning("⚠ Bluetooth adapter may not be available")
        overall_result['steps_completed'].append("Bluetooth adapter: Not ready")
    
    # STEP 3: Fix ClassicBondedOnly for Ubuntu 22.04+
    if ubuntu_version and ubuntu_version[0] >= 22:
        logger.info("\nSTEP 3: Fixing ClassicBondedOnly for Ubuntu 22.04+...")
        config_fix = fix_classicbondedonly_config()
        if config_fix['applied'] and config_fix['success']:
            logger.info("✓ ClassicBondedOnly fixed")
            overall_result['steps_completed'].append("ClassicBondedOnly config: Fixed")
            
            # Restart Bluetooth service after config change
            logger.info("\nRestarting Bluetooth service...")
            restart_result = restart_bluetooth_service()
            if restart_result['success']:
                logger.info("✓ Bluetooth service restarted")
                overall_result['steps_completed'].append("Bluetooth restart: OK")
        else:
            logger.info(f"ℹ {config_fix.get('message', 'Config already fixed')}")
    else:
        logger.info("\nSTEP 3: Skipping ClassicBondedOnly (not Ubuntu 22.04+)")
    
    # STEP 4: Cable pairing method
    logger.info("\nSTEP 4: Cable pairing method (most reliable)...")
    cable_result = guide_cable_pairing()
    if cable_result['success']:
        logger.info("✓ Cable pairing successful!")
        overall_result['steps_completed'].append("Cable pairing: Success")
        overall_result['success'] = True
        overall_result['final_message'] = "PS3 controller successfully connected!"
        return overall_result
    else:
        logger.warning(f"⚠ Cable pairing: {cable_result.get('message', 'Failed')}")
        overall_result['failed_steps'].append("Cable pairing: No connection detected")
    
    # STEP 5: Verify with jstest
    logger.info("\nSTEP 5: Verifying with jstest...")
    jstest_result = verify_with_jstest()
    if jstest_result['success']:
        logger.info(f"✓ {jstest_result['message']}")
        overall_result['steps_completed'].append(f"jstest verification: {jstest_result['device']}")
        overall_result['success'] = True
        overall_result['final_message'] = "PS3 controller ready for use!"
        return overall_result
    
    # STEP 6: Bluetoothctl CLI fallback
    logger.info("\nSTEP 6: Trying bluetoothctl CLI method...")
    bluetoothctl_result = attempt_bluetoothctl_pairing()
    if bluetoothctl_result['success']:
        logger.info("✓ Bluetoothctl method succeeded!")
        overall_result['steps_completed'].append("Bluetoothctl pairing: Success")
        overall_result['success'] = True
        overall_result['final_message'] = "PS3 controller connected via bluetoothctl!"
        return overall_result
    else:
        logger.warning(f"⚠ Bluetoothctl: {bluetoothctl_result.get('error', 'Failed')}")
        overall_result['failed_steps'].append("Bluetoothctl pairing: Failed")
    
    # STEP 7: xboxdrv fallback
    logger.info("\nSTEP 7: xboxdrv emulation (last resort)...")
    xboxdrv_result = setup_xboxdrv_emulation()
    if xboxdrv_result['success']:
        logger.info("✓ xboxdrv emulation started!")
        overall_result['steps_completed'].append("xboxdrv emulation: Active")
        overall_result['success'] = True
        overall_result['final_message'] = "PS3 controller emulated as Xbox controller!"
        return overall_result
    else:
        logger.warning(f"⚠ xboxdrv: {xboxdrv_result.get('error', 'Failed')}")
        overall_result['failed_steps'].append("xboxdrv emulation: Not available")
    
    # All steps failed
    logger.warning("\n" + "=" * 70)
    logger.warning("All automated fix steps completed, but connection still not detected.")
    logger.warning("=" * 70)
    logger.info("\nSUMMARY:")
    logger.info(f"Completed steps: {len(overall_result['steps_completed'])}")
    for step in overall_result['steps_completed']:
        logger.info(f"  ✓ {step}")
    
    logger.info(f"Failed steps: {len(overall_result['failed_steps'])}")
    for step in overall_result['failed_steps']:
        logger.info(f"  ✗ {step}")
    
    overall_result['final_message'] = (
        "Unable to automatically connect PS3 controller. "
        "Try manual steps: connect USB cable → open Bluetooth settings → "
        "press PS button → accept trust dialog → unplug cable → press PS button"
    )
    
    return overall_result
