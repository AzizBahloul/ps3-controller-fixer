"""Test Bluetooth detection and connection functionality."""
import pytest
from unittest.mock import Mock, patch, MagicMock
from src.bluetooth.detector import (
    detect_ps3_controllers,
    get_controller_status,
    get_bluetooth_adapter_status,
    is_sixaxis_driver_loaded
)
from src.bluetooth.connection_manager import (
    connect_controller,
    disconnect_controller,
    set_controller_trusted
)


class TestDetector:
    """Test Bluetooth detector functions."""
    
    @patch('subprocess.run')
    def test_detect_ps3_controllers_success(self, mock_run):
        """Test successful PS3 controller detection."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="Device 00:11:22:33:44:55 PLAYSTATION(R)3 Controller\n"
        )
        
        controllers = detect_ps3_controllers()
        
        assert len(controllers) == 1
        assert controllers[0] == "00:11:22:33:44:55"
    
    @patch('subprocess.run')
    def test_detect_ps3_controllers_none_found(self, mock_run):
        """Test when no PS3 controllers are found."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="Device 11:22:33:44:55:66 Some Other Device\n"
        )
        
        controllers = detect_ps3_controllers()
        
        assert len(controllers) == 0
    
    @patch('subprocess.run')
    def test_get_controller_status_connected(self, mock_run):
        """Test getting status of connected controller."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="Connected: yes\nPaired: yes\nTrusted: yes\n"
        )
        
        status = get_controller_status("00:11:22:33:44:55")
        
        assert status is not None
        assert status['connected'] is True
        assert status['paired'] is True
        assert status['trusted'] is True
    
    @patch('subprocess.run')
    def test_get_bluetooth_adapter_status(self, mock_run):
        """Test getting Bluetooth adapter status."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="hci0: UP RUNNING\n"
        )
        
        status = get_bluetooth_adapter_status()
        
        assert status is not None
        assert 'enabled' in status
        assert 'powered' in status


class TestConnectionManager:
    """Test Bluetooth connection manager."""
    
    @patch('subprocess.run')
    @patch('time.sleep')
    def test_connect_controller_success(self, mock_sleep, mock_run):
        """Test successful controller connection."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="successful\n",
            stderr=""
        )
        
        result = connect_controller("00:11:22:33:44:55")
        
        assert result['success'] is True
    
    @patch('subprocess.run')
    def test_disconnect_controller(self, mock_run):
        """Test controller disconnection."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="successful\n",
            stderr=""
        )
        
        result = disconnect_controller("00:11:22:33:44:55")
        
        assert result['success'] is True
    
    @patch('subprocess.run')
    def test_set_controller_trusted(self, mock_run):
        """Test setting controller as trusted."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="successful\n",
            stderr=""
        )
        
        result = set_controller_trusted("00:11:22:33:44:55", True)
        
        assert result['success'] is True
