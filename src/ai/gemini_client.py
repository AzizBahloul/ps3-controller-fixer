"""Gemini API integration for AI-powered fix generation."""
import time
from typing import Dict, Any, Optional, List
try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False

from config.gemini_config import gemini_config, ConfigurationError
from src.ai.prompt_builder import build_diagnostic_prompt
from src.utils.logger import logger


def get_ai_solution(problem_description: str, system_info: Dict[str, Any],
                    failed_fixes: List[str]) -> Optional[str]:
    """
    Get AI-powered solution from Gemini.
    
    Args:
        problem_description: Description of the problem
        system_info: System diagnostics dictionary
        failed_fixes: List of already attempted fixes
        
    Returns:
        AI response text or None on failure
    """
    if not GENAI_AVAILABLE:
        logger.error("google-generativeai library not installed")
        return None
    
    try:
        # Get API key
        api_key = gemini_config.get_api_key()
        logger.info(f"Using Gemini API key: {gemini_config.get_masked_key()}")
        
        # Configure Gemini
        genai.configure(api_key=api_key)
        
        # Create model
        model = genai.GenerativeModel(
            model_name=gemini_config.GEMINI_MODEL,
            generation_config={
                'temperature': gemini_config.GEMINI_TEMPERATURE,
                'max_output_tokens': gemini_config.GEMINI_MAX_TOKENS,
            }
        )
        
        # Build prompt
        prompt = build_diagnostic_prompt(problem_description, system_info, failed_fixes)
        logger.debug(f"Prompt: {prompt[:200]}...")
        
        # Retry logic with exponential backoff
        max_retries = 3
        delays = [1, 3, 9]
        
        for attempt in range(max_retries):
            try:
                start_time = time.time()
                
                # Generate response
                response = model.generate_content(prompt)
                
                api_time = time.time() - start_time
                
                if response and response.text:
                    logger.log_ai_interaction(
                        prompt_summary=problem_description,
                        response_summary=response.text[:100],
                        api_time=api_time
                    )
                    
                    return response.text
                
                logger.warning(f"Empty response from Gemini (attempt {attempt + 1})")
                
            except Exception as e:
                error_msg = str(e)
                
                # Check for rate limiting
                if 'quota' in error_msg.lower() or 'rate' in error_msg.lower():
                    logger.error(f"API rate limit/quota exceeded: {error_msg}")
                    return None
                
                # Check for invalid API key
                if 'api key' in error_msg.lower() or 'authentication' in error_msg.lower():
                    logger.error(f"Invalid API key: {error_msg}")
                    return None
                
                # Retry on other errors
                if attempt < max_retries - 1:
                    logger.warning(f"API call failed (attempt {attempt + 1}): {error_msg}, retrying in {delays[attempt]}s...")
                    time.sleep(delays[attempt])
                    continue
                
                logger.error(f"API call failed after {max_retries} attempts: {error_msg}")
                return None
        
        return None
    
    except ConfigurationError as e:
        logger.error(f"Configuration error: {e}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error in AI solution generation: {e}")
        return None
