"""Centralized configuration management."""
import json
import os
from pathlib import Path
from typing import Dict, Any


class Settings:
    """Configuration manager with JSON persistence."""
    
    # Default configuration values
    DEFAULTS = {
        'RETRY_ATTEMPTS': 5,
        'RETRY_DELAY': 2.0,
        'SAFE_COMMANDS_WHITELIST': [
            'systemctl', 'bluetoothctl', 'hciconfig', 
            'rfkill', 'modprobe', 'lsmod', 'dmesg',
            'journalctl', 'dpkg', 'apt-get'
        ],
        'DANGEROUS_COMMANDS_BLACKLIST': [
            'rm -rf /', 'dd', 'mkfs', 'format',
            'fdisk', 'parted', 'shred'
        ],
        'LOG_LEVEL': 'INFO',
        'LOG_PATH': '~/.ps3_controller_fixer/logs/',
        'AI_FALLBACK_ENABLED': True,
        'AUTO_APPLY_SAFE_COMMANDS': True
    }
    
    def __init__(self):
        """Initialize settings, load from config file if exists."""
        self.config_dir = Path.home() / '.ps3_controller_fixer'
        self.config_file = self.config_dir / 'config.json'
        self._config = self.DEFAULTS.copy()
        self._load_config()
    
    def _load_config(self):
        """Load configuration from JSON file."""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    user_config = json.load(f)
                    self._config.update(user_config)
            except (json.JSONDecodeError, IOError) as e:
                print(f"Warning: Could not load config file: {e}")
    
    def save_config(self):
        """Persist current configuration to JSON file."""
        self.config_dir.mkdir(parents=True, exist_ok=True)
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self._config, f, indent=2)
        except IOError as e:
            print(f"Error: Could not save config file: {e}")
    
    def get(self, key: str, default=None) -> Any:
        """Get configuration value."""
        return self._config.get(key, default)
    
    def set(self, key: str, value: Any):
        """Set configuration value."""
        self._config[key] = value
    
    @property
    def RETRY_ATTEMPTS(self) -> int:
        return self._config['RETRY_ATTEMPTS']
    
    @property
    def RETRY_DELAY(self) -> float:
        return self._config['RETRY_DELAY']
    
    @property
    def SAFE_COMMANDS_WHITELIST(self) -> list:
        return self._config['SAFE_COMMANDS_WHITELIST']
    
    @property
    def DANGEROUS_COMMANDS_BLACKLIST(self) -> list:
        return self._config['DANGEROUS_COMMANDS_BLACKLIST']
    
    @property
    def LOG_LEVEL(self) -> str:
        return self._config['LOG_LEVEL']
    
    @property
    def LOG_PATH(self) -> str:
        return self._config['LOG_PATH']
    
    @property
    def AI_FALLBACK_ENABLED(self) -> bool:
        return self._config['AI_FALLBACK_ENABLED']
    
    @property
    def AUTO_APPLY_SAFE_COMMANDS(self) -> bool:
        return self._config['AUTO_APPLY_SAFE_COMMANDS']


# Singleton instance
settings = Settings()
