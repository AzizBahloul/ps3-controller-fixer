#!/bin/bash
# Install PS3 Controller Fixer as Ubuntu desktop application

set -e

echo "====================================="
echo "PS3 Controller Fixer - Installation"
echo "====================================="
echo ""

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "Error: Please run with sudo"
    echo "Usage: sudo bash install.sh"
    exit 1
fi

echo "Creating installation directory..."
mkdir -p /usr/local/lib/ps3-controller-fixer
mkdir -p /usr/share/applications
mkdir -p /usr/share/pixmaps

echo "Copying application files..."
cp -r src /usr/local/lib/ps3-controller-fixer/
cp -r config /usr/local/lib/ps3-controller-fixer/
cp -r resources /usr/local/lib/ps3-controller-fixer/
cp ps3-controller-fixer-runner.py /usr/local/lib/ps3-controller-fixer/

echo "Creating bundled virtual environment..."
python3 -m venv /usr/local/lib/ps3-controller-fixer/venv
/usr/local/lib/ps3-controller-fixer/venv/bin/pip install --upgrade pip -q
/usr/local/lib/ps3-controller-fixer/venv/bin/pip install PyQt6 google-generativeai -q
echo "✓ Dependencies installed in bundled venv"

echo "Installing launcher script..."
cp ps3-controller-fixer-launcher /usr/local/bin/ps3-controller-fixer
chmod +x /usr/local/bin/ps3-controller-fixer

echo "Installing desktop entry..."
cp ps3-controller-fixer.desktop /usr/share/applications/
chmod 644 /usr/share/applications/ps3-controller-fixer.desktop

# Create a simple icon if doesn't exist
if [ ! -f /usr/share/pixmaps/ps3-controller-fixer.png ]; then
    echo "Creating placeholder icon..."
    # Using a base64-encoded minimal PNG (1x1 transparent pixel as fallback)
    echo "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==" | base64 -d > /usr/share/pixmaps/ps3-controller-fixer.png
fi

echo "Setting up PolicyKit policy for pkexec..."
cat > /usr/share/polkit-1/actions/com.ps3controllerfixer.pkexec.policy << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE policyconfig PUBLIC
 "-//freedesktop//DTD PolicyKit Policy Configuration 1.0//EN"
 "http://www.freedesktop.org/standards/PolicyKit/1/policyconfig.dtd">
<policyconfig>
  <action id="com.ps3controllerfixer.pkexec.run">
    <description>Run PS3 Controller Fixer</description>
    <message>Authentication is required to run PS3 Controller Fixer</message>
    <defaults>
      <allow_any>auth_admin</allow_any>
      <allow_inactive>auth_admin</allow_inactive>
      <allow_active>auth_admin_keep</allow_active>
    </defaults>
    <annotate key="org.freedesktop.policykit.exec.path">/usr/local/bin/ps3-controller-fixer</annotate>
    <annotate key="org.freedesktop.policykit.exec.allow_gui">true</annotate>
  </action>
</policyconfig>
EOF

echo "Updating desktop database..."
update-desktop-database /usr/share/applications 2>/dev/null || true

echo ""
echo "====================================="
echo "Installation Complete!"
echo "====================================="
echo ""
echo "You can now:"
echo "  1. Launch from Applications menu -> System -> PS3 Controller Fixer"
echo "  2. Run from terminal: ps3-controller-fixer"
echo ""
echo "Note: The application will ask for your password (via pkexec)"
echo "      to perform Bluetooth operations."
echo ""
