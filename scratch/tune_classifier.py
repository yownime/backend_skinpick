import json
import os
from supabase import create_client

SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://zpxbexcrusagoqomrtuf.supabase.co")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "sb_publishable_jFJpquLhpnElSfdaXjZuqA_JQs4r49I")
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def classify_product(product):
    name = product.get("name", "").lower()
    desc = product.get("description", "").lower()
    
    # 1. Specific brand/product overrides (First Priority)
    if "originote" in name or "originote" in desc:
        return "Moisturizer" # In database, ID 1 is "The Originote" Hyalucera Moisturizer
    if "l'occitane" in name or "l’occitane" in name:
        return "Moisturizer"
    if "the ordinary" in name:
        return "Serum"
    if "somethinc" in name:
        if "saviour" in name or "saviour" in desc or "moisturizer" in desc or "moisturizer" in name:
            return "Moisturizer"
        return "Serum"
    if "hanasui" in name:
        if "serum" in name or "serum" in desc:
            return "Serum"
        return "Moisturizer"
    if "azarine" in name:
        # Check if sunscreen
        if "sunscreen" in name or "sunscreen" in desc or "sunblock" in desc:
            return "Sunscreen"
        return "Moisturizer"
    if "cosrx" in name:
        if "cleanser" in name:
            return "Cuci Muka"
        return "Serum"
    if "la roche" in name:
        return "Moisturizer" # Effaclar Duo+ is a moisturizer
    if "derma angel" in name:
        return "Serum" # Treat as treatment/serum step
    if "haum" in name:
        return "Moisturizer"
    if "scora" in name:
        return "Moisturizer"
    if "sariayu" in name:
        return "Moisturizer"
    if "natur miracle" in name:
        return "Serum"
        
    # 2. Check name
    if any(k in name for k in ["cleanser", "wash", "facial foam", "pembersih", "facial gel", "exfoliating gel", "soap"]):
        return "Cuci Muka"
    if any(k in name for k in ["toner", "toning", "pads", "pad"]):
        return "Toner"
    if any(k in name for k in ["sunscreen", "sunblock", "uv shield", "spf"]):
        return "Sunscreen"
    if any(k in name for k in ["moisturizer", "moisturizing", "cream", "pelembap", "hydrator", "water cream", "night cream", "day cream", "mattifying cream"]):
        return "Moisturizer"
    if any(k in name for k in ["serum", "ampoule", "essence"]):
        return "Serum"
        
    # 3. Check description
    if any(k in desc for k in ["pembersih wajah", "facial wash", "facial foam", "mencuci wajah", "sabun wajah", "sabun muka"]):
        return "Cuci Muka"
    if any(k in desc for k in ["toner wajah", "toner eksfoliasi", "toning"]):
        return "Toner"
    if any(k in desc for k in ["sunscreen", "sunblock", "uv shield", "melindungi dari sinar matahari"]):
        return "Sunscreen"
    if any(k in desc for k in ["pelembap wajah", "krim pelembap", "moisturizer", "menjaga kelembapan", "kelembapan ekstra", "water cream"]):
        return "Moisturizer"
        
    return "Serum" # Default fallback

try:
    res = supabase.table("products").select("*").execute()
    products = res.data
    
    for p in products:
        cat = classify_product(p)
        print(f"ID {p['id']}: {p['name']} -> {cat} (DB Skin Type: {p['skin_type']})")
except Exception as e:
    print("Error:", e)
