cd "$(dirname "$0")/../branding/art"
identify -format '%f %wx%h alfa=%A opak=%[opaque]\n' *.png
montage wallpaper-?.png login.png grub.png slide-?.png -resize 640x360 -tile 3x -geometry +6+6 -background '#222' "$1/sheet.jpg"
convert logo.png -background '#0B0F14' -flatten -resize 400x400 "$1/a.png"; convert logo.png -background white -flatten -resize 400x400 "$1/b.png"; convert logo.png -background '#0B0F14' -flatten -resize 32x32 -scale 400x400 "$1/c.png"
convert "$1/a.png" "$1/b.png" "$1/c.png" +append "$1/logo.jpg"
