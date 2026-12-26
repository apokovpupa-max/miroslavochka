#!/usr/bin/env python3
from pathlib import Path
import cairosvg
source=Path('icons/app-icon.svg')
for name,size in [('apple-touch-icon.png',180),('icon-192.png',192),('icon-512.png',512)]:
    cairosvg.svg2png(url=str(source),write_to=str(Path('icons')/name),output_width=size,output_height=size)
    print(f'Generated icons/{name} ({size}x{size})')
