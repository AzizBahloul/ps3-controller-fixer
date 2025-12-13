# PS3 Controller Fixer - Quick Start Guide

## Installation Complete! ✓

All project files have been generated and installed successfully.

## Project Status
- ✅ 25 Python files implemented
- ✅ All dependencies installed (PyQt6, google-generativeai, pytest)
- ✅ 20 unit tests passing
- ✅ Package installed in editable mode

## Running the Application

### 1. Set up Gemini API Key (Required for AI features)
```bash
export GEMINI_API_KEY="your-api-key-here"
```

Or create a config file:
```bash
mkdir -p ~/.ps3_controller_fixer
echo '{"gemini_api_key": "your-api-key-here"}' > ~/.ps3_controller_fixer/config.json
```

### 2. Run the Application (requires sudo for Bluetooth operations)
```bash
source venv/bin/activate
sudo -E venv/bin/python src/main.py
```

The `-E` flag preserves your environment variables (including GEMINI_API_KEY).

### 3. Run Tests
```bash
source venv/bin/activate
pytest tests/ -v
```

## Features Implemented

### Core Functionality
- **Bluetooth Detection**: Auto-detects PS3 controllers and adapter status
- **Local Fixes**: 3 primary fixes (restart service, reload modules, reset adapter)
- **AI Fallback**: Gemini API integration when local fixes fail
- **Command Validation**: Whitelist-based safety system
- **GUI**: PyQt6 interface with status display, log viewer, and control buttons

### MVP Scope (v0.1.0)
The current implementation focuses on:
1. GUI with real-time status updates
2. Basic local fixes (3 most common)
3. Gemini API integration with intelligent prompts
4. Safe command execution with validation
5. Comprehensive logging

### Not Yet Implemented (Future)
- Advanced fallback strategies
- System backup/restore
- Settings dialog UI
- Device scanning UI
- Battery level display
- Fix history learning

## File Structure
```
ps3-controller-fixer/
├── config/               # Configuration management
├── src/
│   ├── main.py          # Application entry point
│   ├── gui/             # PyQt6 interface
│   ├── bluetooth/       # PS3 controller detection
│   ├── fixes/           # Fix orchestration
│   ├── ai/              # Gemini API integration
│   └── utils/           # Logging, system info, safety
├── tests/               # Unit tests (20 tests)
└── resources/           # Styles and icons
```

## Troubleshooting

### "Permission denied" errors
Run with sudo: `sudo -E venv/bin/python src/main.py`

### "No module named 'PyQt6'"
Activate venv first: `source venv/bin/activate`

### GUI doesn't appear
Make sure you have X11/Wayland display available. For headless systems, the GUI won't work.

### Gemini API errors
1. Check your API key is set: `echo $GEMINI_API_KEY`
2. Verify API key is valid at https://makersuite.google.com/app/apikey
3. Check network connectivity

## Next Steps

1. **Get a Gemini API key** from https://makersuite.google.com/app/apikey
2. **Connect your PS3 controller** via USB first to pair it
3. **Run the application** and click "Fix Now" if you have connection issues
4. **Check the logs** in the GUI for detailed troubleshooting

## Development

### Adding New Fixes
Edit `src/fixes/local_fixes.py` and add your fix function to the `FIXES` list.

### Modifying Command Whitelist
Edit `config/settings.py` and update `SAFE_COMMANDS_WHITELIST`.

### Running Specific Tests
```bash
pytest tests/test_bluetooth.py -v      # Bluetooth tests only
pytest tests/test_ai.py -v             # AI tests only
pytest tests/test_fixes.py -v          # Fix tests only
```

## Contributing
All core modules follow the LLM-optimized documentation in the project requirements.
Each module has clear input/output contracts and comprehensive error handling.

---

**Project Version**: 0.1.0 (MVP)  
**Python**: 3.8+  
**License**: MIT
