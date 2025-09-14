#!/usr/bin/env python3
"""
Script pour générer les icônes PWA de PTDL
Utilise Pillow pour créer des icônes de différentes tailles
"""

from PIL import Image, ImageDraw, ImageFont
import os

# Couleurs PTDL
PRIMARY_COLOR = "#007bff"
WHITE = "#ffffff"
DARK = "#343a40"

# Tailles d'icônes requises pour PWA
ICON_SIZES = [16, 32, 72, 96, 128, 144, 152, 180, 192, 384, 512]

def create_base_icon(size=512):
    """Crée l'icône de base PTDL"""
    # Créer une image carrée
    img = Image.new('RGBA', (size, size), PRIMARY_COLOR)
    draw = ImageDraw.Draw(img)
    
    # Calculer les dimensions
    margin = size // 8
    inner_size = size - (2 * margin)
    
    # Dessiner le fond arrondi
    draw.rounded_rectangle(
        [(margin//2, margin//2), (size - margin//2, size - margin//2)],
        radius=size//8,
        fill=PRIMARY_COLOR
    )
    
    # Dessiner l'icône Kanban stylisée
    board_width = inner_size // 3
    board_height = inner_size // 2
    board_x = margin + (inner_size - board_width * 3) // 2
    board_y = margin + (inner_size - board_height) // 2
    
    # Trois colonnes Kanban
    for i in range(3):
        x = board_x + i * board_width
        # Colonne
        draw.rectangle(
            [(x, board_y), (x + board_width - size//32, board_y + board_height)],
            fill=WHITE,
            outline=None
        )
        
        # Cartes dans chaque colonne
        card_height = board_height // 6
        for j in range(2 + i):  # Nombre différent de cartes par colonne
            card_y = board_y + size//16 + j * (card_height + size//32)
            if card_y + card_height <= board_y + board_height - size//16:
                draw.rectangle(
                    [(x + size//32, card_y), (x + board_width - size//16, card_y + card_height)],
                    fill=PRIMARY_COLOR,
                    outline=WHITE
                )
    
    return img

def create_favicon(base_img):
    """Crée le favicon à partir de l'image de base"""
    favicon = base_img.resize((32, 32), Image.Resampling.LANCZOS)
    return favicon

def create_apple_touch_icon(base_img):
    """Crée l'icône Apple Touch à partir de l'image de base"""
    apple_icon = base_img.resize((180, 180), Image.Resampling.LANCZOS)
    return apple_icon

def main():
    """Génère toutes les icônes PWA"""
    # Créer le dossier images s'il n'existe pas
    images_dir = os.path.dirname(os.path.abspath(__file__))
    
    print("Génération des icônes PWA pour PTDL...")
    
    # Créer l'icône de base
    base_icon = create_base_icon(512)
    
    # Générer toutes les tailles
    for size in ICON_SIZES:
        icon = base_icon.resize((size, size), Image.Resampling.LANCZOS)
        filename = f"icon-{size}x{size}.png"
        filepath = os.path.join(images_dir, filename)
        icon.save(filepath, "PNG", optimize=True)
        print(f"Cree: {filename}")
    
    # Créer le favicon
    favicon = create_favicon(base_icon)
    favicon_path = os.path.join(images_dir, "favicon.ico")
    favicon.save(favicon_path, "ICO", sizes=[(16,16), (32,32)])
    print("Cree: favicon.ico")
    
    # Créer l'Apple Touch Icon
    apple_icon = create_apple_touch_icon(base_icon)
    apple_path = os.path.join(images_dir, "apple-touch-icon.png")
    apple_icon.save(apple_path, "PNG", optimize=True)
    print("Cree: apple-touch-icon.png")
    
    # Créer les icônes de raccourcis
    shortcuts = {
        "shortcut-dashboard.png": "📊",
        "shortcut-tasks.png": "✓",
        "shortcut-ai.png": "🤖"
    }
    
    for filename, emoji in shortcuts.items():
        shortcut_icon = create_shortcut_icon(emoji)
        shortcut_path = os.path.join(images_dir, filename)
        shortcut_icon.save(shortcut_path, "PNG", optimize=True)
        print(f"Cree: {filename}")
    
    print(f"\nToutes les icones PWA ont ete generees dans {images_dir}")
    print("Les icones sont pretes pour l'installation PWA!")

def create_shortcut_icon(emoji, size=96):
    """Crée une icône de raccourci avec emoji"""
    img = Image.new('RGBA', (size, size), PRIMARY_COLOR)
    draw = ImageDraw.Draw(img)
    
    # Fond arrondi
    draw.rounded_rectangle(
        [(0, 0), (size, size)],
        radius=size//6,
        fill=PRIMARY_COLOR
    )
    
    # Essayer d'ajouter l'emoji (simplifié pour la démo)
    try:
        font_size = size // 2
        # Utiliser une police système par défaut
        font = ImageFont.load_default()
        
        # Centrer le texte
        bbox = draw.textbbox((0, 0), emoji, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        x = (size - text_width) // 2
        y = (size - text_height) // 2
        
        draw.text((x, y), emoji, fill=WHITE, font=font)
    except:
        # Fallback: dessiner un rectangle simple
        margin = size // 4
        draw.rectangle(
            [(margin, margin), (size - margin, size - margin)],
            fill=WHITE
        )
    
    return img

if __name__ == "__main__":
    try:
        main()
    except ImportError:
        print("Pillow n'est pas installe.")
        print("Installez-le avec: pip install Pillow")
        print("\nOu creez les icones manuellement:")
        print("- Tailles requises:", ICON_SIZES)
        print("- Couleur principale:", PRIMARY_COLOR)
        print("- Format: PNG avec transparence")
