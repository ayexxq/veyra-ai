#!/bin/bash
set -e

HERE="$(cd "$(dirname "$0")" && pwd)"

if [ -f "$HERE/Veyra" ]; then
    SRC="$HERE/Veyra"
elif [ -f "$HERE/Veyra-linux/Veyra" ]; then
    SRC="$HERE/Veyra-linux/Veyra"
else
    echo "Could not find Veyra. Unzip Veyra-linux.zip first, then run install.sh from the same folder."
    exit 1
fi

mkdir -p ~/.local/bin ~/.local/share/applications ~/.local/share/icons/hicolor/512x512/apps
cp "$SRC" ~/.local/bin/Veyra
chmod +x ~/.local/bin/Veyra

# Copy the icon if the release includes one
if [ -f "$HERE/veyra.png" ]; then
    cp "$HERE/veyra.png" ~/.local/share/icons/hicolor/512x512/apps/veyra.png
fi

cat > ~/.local/share/applications/veyra.desktop << EOF
[Desktop Entry]
Name=Veyra
Icon=veyra
Exec=$HOME/.local/bin/Veyra
Terminal=false
Type=Application
Categories=Utility;
EOF

echo "Veyra installed. Open it from your app menu, or run: Veyra"