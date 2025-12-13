"""Test fix implementations."""
import pytest
from unittest.mock import Mock, patch
from src.fixes.command_validator import validate_commands
from src.fixes import local_fixes
from src.fixes.fix_engine import FixEngine
from config.settings import settings


class TestCommandValidator:
    """Test command validation."""
    
    def test_validate_safe_commands(self):
        """Test validation of safe commands."""
        commands = [
            "sudo systemctl restart bluetooth",
            "sudo hciconfig hci0 reset"
        ]
        
        result = validate_commands(commands)
        
        assert result.safe is True
        assert len(result.safe_commands) == 2
        assert len(result.unsafe_commands) == 0
    
    def test_validate_unsafe_commands(self):
        """Test validation of unsafe commands."""
        commands = [
            "rm -rf /",
            "dd if=/dev/zero of=/dev/sda"
        ]
        
        result = validate_commands(commands)
        
        assert result.safe is False
        assert len(result.unsafe_commands) == 2
    
    def test_validate_mixed_commands(self):
        """Test validation of mixed safe/unsafe commands."""
        commands = [
            "sudo systemctl restart bluetooth",
            "rm -rf /tmp/test"
        ]
        
        result = validate_commands(commands)
        
        # First command is safe, second contains rm -rf pattern
        assert result.safe is False


class TestLocalFixes:
    """Test local fix implementations."""
    
    @patch('subprocess.run')
    def test_restart_bluetooth_service_success(self, mock_run):
        """Test successful Bluetooth service restart."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="",
            stderr=""
        )
        
        result = local_fixes.restart_bluetooth_service()
        
        assert result['applied'] is True
        assert result['success'] is True
    
    @patch('subprocess.run')
    def test_restart_bluetooth_service_failure(self, mock_run):
        """Test failed Bluetooth service restart."""
        mock_run.return_value = Mock(
            returncode=1,
            stdout="",
            stderr="Failed to restart bluetooth.service"
        )
        
        result = local_fixes.restart_bluetooth_service()
        
        assert result['applied'] is True
        assert result['success'] is False
    
    @patch('subprocess.run')
    @patch('time.sleep')
    def test_reload_bluetooth_modules_success(self, mock_sleep, mock_run):
        """Test successful Bluetooth module reload."""
        mock_run.return_value = Mock(
            returncode=0,
            stdout="",
            stderr=""
        )
        
        result = local_fixes.reload_bluetooth_modules()
        
        assert result['applied'] is True
        assert result['success'] is True

class TestFixEngineRetries:
    @patch('src.fixes.fix_engine.time.sleep', return_value=None)
    @patch('src.fixes.fix_engine.local_fixes.apply_all_fixes')
    def test_fix_engine_retries_then_success(self, mock_apply_all, _mock_sleep):
        # Fail twice, succeed third
        mock_apply_all.side_effect = [
            {'success': False},
            {'success': False},
            {'success': True},
        ]

        settings.set('RETRY_ATTEMPTS', 3)
        settings.set('RETRY_DELAY', 0.1)

        engine = FixEngine()

        # Direct call (signals are best-effort in tests)
        engine.start_fix_process()

        assert mock_apply_all.call_count == 3
