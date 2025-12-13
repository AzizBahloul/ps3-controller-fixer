"""Parses and validates Gemini API responses."""
import json
import re
from typing import Dict, Any, Optional, List


def parse_solution(api_response: str) -> Optional[Dict[str, Any]]:
    """
    Parse Gemini API response into structured solution.
    
    Args:
        api_response: Raw API response text
        
    Returns:
        Parsed solution dictionary or None on failure
    """
    if not api_response:
        return None
    
    # Try strict JSON parsing first
    parsed = _parse_json_strict(api_response)
    if parsed and _validate_solution(parsed):
        return {
            **parsed,
            'is_valid': True,
            'errors': []
        }
    
    # Try fuzzy extraction
    parsed = _parse_json_fuzzy(api_response)
    if parsed and _validate_solution(parsed):
        return {
            **parsed,
            'is_valid': True,
            'errors': []
        }
    
    # Failed to parse
    return {
        'diagnosis': '',
        'commands': [],
        'explanation': '',
        'confidence': 0.0,
        'is_valid': False,
        'errors': ['Failed to parse API response']
    }


def _parse_json_strict(text: str) -> Optional[Dict[str, Any]]:
    """
    Try to parse JSON strictly.
    
    Args:
        text: Text containing JSON
        
    Returns:
        Parsed dictionary or None
    """
    try:
        # Try direct parsing
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    
    # Try extracting from markdown code blocks
    json_pattern = r'```(?:json)?\s*(\{.*?\})\s*```'
    matches = re.findall(json_pattern, text, re.DOTALL)
    
    for match in matches:
        try:
            return json.loads(match)
        except json.JSONDecodeError:
            continue
    
    # Try finding JSON object in text
    json_pattern2 = r'\{[^{}]*"diagnosis"[^{}]*\}'
    matches2 = re.findall(json_pattern2, text, re.DOTALL)
    
    for match in matches2:
        try:
            return json.loads(match)
        except json.JSONDecodeError:
            continue
    
    return None


def _parse_json_fuzzy(text: str) -> Optional[Dict[str, Any]]:
    """
    Try fuzzy extraction of solution components.
    
    Args:
        text: Text to parse
        
    Returns:
        Parsed dictionary or None
    """
    try:
        result = {}
        
        # Extract diagnosis
        diagnosis_pattern = r'"diagnosis"\s*:\s*"([^"]*)"'
        diagnosis_match = re.search(diagnosis_pattern, text)
        if diagnosis_match:
            result['diagnosis'] = diagnosis_match.group(1)
        else:
            result['diagnosis'] = ''
        
        # Extract commands array
        commands_pattern = r'"commands"\s*:\s*\[(.*?)\]'
        commands_match = re.search(commands_pattern, text, re.DOTALL)
        if commands_match:
            commands_str = commands_match.group(1)
            # Extract individual commands
            command_items = re.findall(r'"([^"]*)"', commands_str)
            result['commands'] = command_items
        else:
            # Try to find commands in code blocks
            code_blocks = re.findall(r'```(?:bash)?\s*(.+?)\s*```', text, re.DOTALL)
            if code_blocks:
                commands = []
                for block in code_blocks:
                    commands.extend([line.strip() for line in block.split('\n') if line.strip() and not line.strip().startswith('#')])
                result['commands'] = commands
            else:
                result['commands'] = []
        
        # Extract explanation
        explanation_pattern = r'"explanation"\s*:\s*"([^"]*)"'
        explanation_match = re.search(explanation_pattern, text)
        if explanation_match:
            result['explanation'] = explanation_match.group(1)
        else:
            result['explanation'] = ''
        
        # Extract confidence
        confidence_pattern = r'"confidence"\s*:\s*([0-9.]+)'
        confidence_match = re.search(confidence_pattern, text)
        if confidence_match:
            result['confidence'] = float(confidence_match.group(1))
        else:
            result['confidence'] = 0.5
        
        return result if result.get('commands') else None
    
    except Exception:
        return None


def _validate_solution(solution: Dict[str, Any]) -> bool:
    """
    Validate solution structure.
    
    Args:
        solution: Solution dictionary to validate
        
    Returns:
        True if valid
    """
    # Check required keys
    required_keys = ['diagnosis', 'commands', 'explanation', 'confidence']
    if not all(key in solution for key in required_keys):
        return False
    
    # Validate types
    if not isinstance(solution['diagnosis'], str):
        return False
    
    if not isinstance(solution['commands'], list):
        return False
    
    if not all(isinstance(cmd, str) for cmd in solution['commands']):
        return False
    
    if not isinstance(solution['explanation'], str):
        return False
    
    if not isinstance(solution['confidence'], (int, float)):
        return False
    
    # Validate confidence range
    if not 0.0 <= solution['confidence'] <= 1.0:
        return False
    
    # Must have at least one command
    if not solution['commands']:
        return False
    
    return True
