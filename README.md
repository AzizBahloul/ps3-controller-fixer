# PS3 Controller Bluetooth Fixer

A Debian/Ubuntu desktop utility designed to diagnose and repair wireless pairing problems with PS3 controllers (SIXAXIS and DualShock 3).

## Features

- **GUI Application**: Easy-to-use PyQt6 interface
- **Automated Fixes**: Applies common Bluetooth fixes automatically
- **AI-Powered Fallback**: Uses Google Gemini AI when standard fixes fail
- **Safe Execution**: Validates all commands before execution
- **Real-time Status**: Live monitoring of controller and adapter status
- **Detailed Logging**: Comprehensive logging for troubleshooting

## Requirements

- **OS**: Ubuntu 20.04+ or Debian-based Linux
- **Python**: 3.8 or higher
- **Privileges**: Must run with sudo/root privileges
- **System Packages**: bluez, bluetooth

## Installation

### 1. Install System Dependencies

```bash
sudo apt-get update
sudo apt-get install bluez bluetooth python3-pip
```

### 2. Install Python Package

```bash
git clone https://github.com/AzizBahloul/ps3-controller-fixer.git
cd ps3-controller-fixer
pip3 install -r requirements.txt
```

### 3. (Optional) Setup Gemini API Key

For AI-powered fixes, set your Gemini API key:

```bash
export GEMINI_API_KEY="your-api-key-here"
```

Or save it to config:

```bash
mkdir -p ~/.ps3_controller_fixer
echo '{"api_key": "your-api-key-here"}' > ~/.ps3_controller_fixer/gemini_config.json
```

## Usage

### Run the Application

```bash
sudo python3 src/main.py
```

### Using the GUI

1. **Check Status**: The top panel shows real-time Bluetooth and controller status
2. **Fix Issues**: Click "Fix Now" to automatically apply fixes
3. **View Logs**: Monitor the log viewer for detailed information
4. **Refresh**: Click "Refresh Status" to update the status display

## How It Works

### Fix Process

1. **Detection**: Scans for PS3 controllers and Bluetooth adapter
2. **Local Fixes**: Applies 3 core fixes in order:
   - Restart Bluetooth service
   - Reload Bluetooth kernel modules
   - Reset Bluetooth adapter
3. **AI Fallback**: If local fixes fail, consults Gemini AI for advanced solutions
4. **Validation**: All commands are validated for safety before execution
5. **Verification**: Tests controller connection after each fix

### Supported Fixes

**MVP (Current)**:
- Bluetooth service restart
- Kernel module reload
- Adapter reset

**Post-MVP** (Planned):
- Package reinstallation
- Cache clearing
- Driver compilation
- Module blacklisting

## Configuration

Configuration is stored in `~/.ps3_controller_fixer/config.json`:

```json
{
  "RETRY_ATTEMPTS": 5,
  "RETRY_DELAY": 2.0,
  "LOG_LEVEL": "INFO",
  "AI_FALLBACK_ENABLED": true,
  "AUTO_APPLY_SAFE_COMMANDS": true
}
```

## Development

### Run Tests

```bash
pytest tests/
```

### Project Structure

```
ps3-controller-fixer/
├── src/
│   ├── main.py              # Application entry point
│   ├── gui/                 # PyQt6 interface
│   ├── bluetooth/           # Bluetooth operations
│   ├── fixes/               # Fix implementations
│   ├── ai/                  # Gemini AI integration
│   └── utils/               # Utilities and helpers
├── config/                  # Configuration management
├── resources/               # UI resources
└── tests/                   # Unit tests
```

## Troubleshooting

### Application won't start

- Ensure you're running with sudo: `sudo python3 src/main.py`
- Check Python version: `python3 --version` (must be 3.8+)

### Fixes not working

- Check logs in `~/.ps3_controller_fixer/logs/app.log`
- Ensure bluez is installed: `dpkg -l | grep bluez`
- Check Bluetooth adapter: `hciconfig`

### AI fallback not working

- Verify Gemini API key is set
- Check internet connection
- Review logs for API errors

## License

MIT License - see LICENSE file for details

## Contributing

Contributions welcome! Please open an issue or pull request.

## Author

Mohamed Aziz Bahloul (siaziz)
- Launchpad: https://launchpad.net/~siaziz
- Email: azizbahloul5@gmail.com

## Acknowledgments

- Built for the Ubuntu/Debian community
- Uses Google Gemini AI for advanced troubleshooting
- Inspired by common PS3 controller pairing issues
