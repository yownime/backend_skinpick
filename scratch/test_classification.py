import json
import os
from supabase import create_client

SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://zpxbexcrusagoqomrtuf.supabase.co")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "sb_publishable_jFJpquLhpnElSfdaXjZuqA_JQs4r49I")
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def classify_product(product):
    name = product.get("name", "").lower()
    desc = product.get("description", "").lower()
    
    if any(k in name or k in desc for k in ["cleanser", "wash", "facial foam", "pembersih", "cuci muka", "soap", "exfoliating gel"]):
        return "Cuci Muka"
    elif any(k in name or k in desc for k in ["toner", "toning", "cica pad"]):
        return "Toner"
    elif any(k in name or k in desc for k in ["serum", "ampoule", "essence"]):
        return "Serum"
    elif any(k in name or k in desc for k in ["moisturizer", "moisturizing", "cream", "pelembap", "hydrator", "water cream", "krim"]):
        return "Moisturizer"
    elif any(k in name or k in desc for k in ["sunscreen", "sunblock", "uv shield", "spf"]):
        return "Sunscreen"
    else:
        return "Serum" # Default

try:
    res = supabase.table("products").select("*").execute()
    products = res.data
    
    skin_types = ["dry", "oily", "combination", "sensitive", "normal", "oily_sensitive"]
    steps = ["Cuci Muka", "Toner", "Serum", "Moisturizer", "Sunscreen"]
    
    for st in skin_types:
        print(f"\nSKIN TYPE: {st.upper()}")
        filtered = [p for p in products if p["skin_type"].lower() == st.lower()]
        grouped = {step: [] for step in steps}
        for p in filtered:
            cat = classify_product(p)
            grouped[cat].append(p["name"])
            
        for step in steps:
            print(f"  {step}: {len(grouped[step])} products -> {grouped[step]}")
            
except Exception as e:
    print("Error:", e)
