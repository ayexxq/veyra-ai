#!/bin/bash
set -e
mkdir -p ~/.local/bin ~/.local/share/applications
cp "$(dirname "$0")/Veyra" ~/.local/bin/Veyra
chmod +x ~/.local/bin/Veyra
cat > ~/.local/share/applications/veyra.desktop << EOF
[Desktop Entry]
Name=Veyra
Exec=$HOME/.local/bin/Veyra
Terminal=false
Type=Application
Categories=Utility;
EOF
echo "Veyra installed. Open it from your app menu, or run: Veyra"