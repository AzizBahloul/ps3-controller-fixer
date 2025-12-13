"""Gemini API configuration and credentials management."""
import os
import json
from pathlib import Path
from typing import Optional


class ConfigurationError(Exception):
    """Raised when configuration is invalid or missing."""
    pass


class GeminiConfig:
    """Manages Gemini API credentials and configuration."""
    
    # API Configuration
    GEMINI_MODEL = "gemini-1.5-flash"
    GEMINI_TEMPERATURE = 0.2
    GEMINI_MAX_TOKENS = 2048
    GEMINI_TIMEOUT = 30
    
    def __init__(self):
        """Initialize Gemini configuration."""
        self.config_dir = Path.home() / '.ps3_controller_fixer'
        self.config_file = self.config_dir / 'gemini_config.json'
        self._api_key: Optional[str] = None
    
    def get_api_key(self) -> str:
        """
        Retrieve API key with fallback chain: .env -> env_var -> config_file.
        
        Returns:
            str: API key
            
        Raises:
            ConfigurationError: If no valid API key found
        """
        if self._api_key:
            return self._api_key
        
        # Try .env file in home directory first
        env_file = Path.home() / ".ps3_controller_fixer" / ".env"
        if env_file.exists():
            try:
                content = env_file.read_text().strip()
                # Handle both formats: "KEY=value" and just "value"
                if '=' in content:
                    for line in content.split('\n'):
                        if line.startswith('GEMINI_API_KEY='):
                            api_key = line.split('=', 1)[1].strip()
                            if api_key and len(api_key) > 20:
                                self._api_key = api_key
                                return api_key
                else:
                    # Just the key value
                    if content and len(content) > 20:
                        self._api_key = content
                        return content
            except Exception:
                pass
        
        # Try .env in installation directory
        env_file = Path("/usr/local/lib/ps3-controller-fixer/.env")
        if env_file.exists():
            try:
                content = env_file.read_text().strip()
                # Handle both formats: "KEY=value" and just "value"
                if '=' in content:
                    for line in content.split('\n'):
                        if line.startswith('GEMINI_API_KEY='):
                            api_key = line.split('=', 1)[1].strip()
                            if api_key and len(api_key) > 20:
                                self._api_key = api_key
                                return api_key
                else:
                    # Just the key value
                    if content and len(content) > 20:
                        self._api_key = content
                        return content
            except Exception:
                pass
        
        # Try environment variable
        api_key = os.getenv('GEMINI_API_KEY')
        if api_key:
            self._api_key = api_key
            return api_key
        
        # Try config file
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
                    api_key = config.get('api_key')
                    if api_key:
                        self._api_key = api_key
                        return api_key
            except (json.JSONDecodeError, IOError):
                pass
        
        raise ConfigurationError(
            "No Gemini API key found. Add it to .env file or set GEMINI_API_KEY"
        )
    
    def set_api_key(self, api_key: str):
        """
        Save API key to config file.
        
        Args:
            api_key: The API key to save
        """
        self.config_dir.mkdir(parents=True, exist_ok=True)
        config = {'api_key': api_key}
        try:
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            self._api_key = api_key
        except IOError as e:
            raise ConfigurationError(f"Could not save API key: {e}")
    
    def validate_api_key(self, api_key: str) -> bool:
        """
        Validate API key format.
        
        Args:
            api_key: Key to validate
            
        Returns:
            bool: True if key appears valid
        """
        # Basic validation - Gemini keys typically start with specific patterns
        if not api_key or len(api_key) < 20:
            return False
        return True
    
    def get_masked_key(self) -> str:
        """
        Get masked representation of API key for logging.
        
        Returns:
            str: Masked key like "AIza****xyz"
        """
        try:
            key = self.get_api_key()
            if len(key) > 8:
                return f"{key[:4]}****{key[-3:]}"
            return "****"
        except ConfigurationError:
            return "NOT_SET"


# Singleton instance
gemini_config = GeminiConfig()
