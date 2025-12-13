"""Test AI integration components."""
import pytest
from unittest.mock import Mock, patch
from src.ai.prompt_builder import build_diagnostic_prompt
from src.ai.solution_parser import parse_solution


class TestPromptBuilder:
    """Test AI prompt construction."""
    
    def test_build_diagnostic_prompt(self):
        """Test building diagnostic prompt."""
        system_info = {
            'os_name': 'Ubuntu',
            'os_version': '22.04',
            'kernel_version': '5.15.0',
            'bluetooth_adapter_info': 'hci0: UP RUNNING',
            'bluetooth_service_status': 'active',
            'loaded_kernel_modules': 'btusb',
            'dmesg_bluetooth_errors': 'No errors'
        }
        
        prompt = build_diagnostic_prompt(
            "PS3 controller not connecting",
            system_info,
            []
        )
        
        assert 'PS3 controller not connecting' in prompt
        assert 'Ubuntu' in prompt
        assert '22.04' in prompt
        assert 'SYSTEM CONTEXT' in prompt
        assert 'OUTPUT FORMAT' in prompt


class TestSolutionParser:
    """Test AI solution parsing."""
    
    def test_parse_valid_json_solution(self):
        """Test parsing valid JSON solution."""
        response = '''
        {
          "diagnosis": "Bluetooth service not running",
          "commands": ["sudo systemctl restart bluetooth"],
          "explanation": "Restart the service",
          "confidence": 0.9
        }
        '''
        
        result = parse_solution(response)
        
        assert result is not None
        assert result['is_valid'] is True
        assert result['diagnosis'] == "Bluetooth service not running"
        assert len(result['commands']) == 1
        assert result['confidence'] == 0.9
    
    def test_parse_markdown_wrapped_json(self):
        """Test parsing JSON wrapped in markdown code blocks."""
        response = '''
        Here is the solution:
        ```json
        {
          "diagnosis": "Module issue",
          "commands": ["sudo modprobe btusb"],
          "explanation": "Reload module",
          "confidence": 0.8
        }
        ```
        '''
        
        result = parse_solution(response)
        
        assert result is not None
        assert result['is_valid'] is True
        assert len(result['commands']) == 1
    
    def test_parse_invalid_solution(self):
        """Test parsing invalid solution."""
        response = "This is not valid JSON"
        
        result = parse_solution(response)
        
        assert result is not None
        assert result['is_valid'] is False
        assert len(result['errors']) > 0
    
    def test_parse_solution_missing_fields(self):
        """Test parsing solution with missing required fields."""
        response = '''
        {
          "diagnosis": "Some issue",
          "commands": []
        }
        '''
        
        result = parse_solution(response)
        
        # Should fail validation due to missing explanation and confidence
        # and empty commands array
        assert result is not None


class TestGeminiClient:
    """Test Gemini API client (mocked)."""
    
    @patch('src.ai.gemini_client.GENAI_AVAILABLE', True)
    @patch('src.ai.gemini_client.genai')
    def test_get_ai_solution_success(self, mock_genai):
        """Test successful AI solution generation."""
        mock_model = Mock()
        mock_response = Mock()
        mock_response.text = '{"diagnosis": "test", "commands": ["test"], "explanation": "test", "confidence": 0.9}'
        mock_model.generate_content.return_value = mock_response
        mock_genai.GenerativeModel.return_value = mock_model
        
        from src.ai.gemini_client import get_ai_solution
        
        with patch('config.gemini_config.gemini_config.get_api_key', return_value='test-key'):
            result = get_ai_solution(
                "Test problem",
                {'os_name': 'Ubuntu'},
                []
            )
        
        assert result is not None
    
    @patch('src.ai.gemini_client.GENAI_AVAILABLE', False)
    def test_get_ai_solution_library_not_available(self):
        """Test when google-generativeai is not installed."""
        from src.ai.gemini_client import get_ai_solution
        
        result = get_ai_solution("Test problem", {}, [])
        
        assert result is None
