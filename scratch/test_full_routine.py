import json
import os
import numpy as np

SUPABASE_URL = os.environ.get("SUPABASE_URL", "https://zpxbexcrusagoqomrtuf.supabase.co")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "sb_publishable_jFJpquLhpnElSfdaXjZuqA_JQs4r49I")
from supabase import create_client
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def classify_product(product):
    name = product.get("name", "").lower()
    desc = product.get("description", "").lower()
    
    # 1. Cuci Muka (Facial Wash / Cleanser)
    # Check name first for strong indicators
    if any(k in name for k in ["cleanser", "wash", "facial foam", "facial wash", "pembersih", "facial gel", "exfoliating gel"]):
        return "Cuci Muka"
    # Then check description
    if any(k in desc for k in ["pembersih wajah", "facial wash", "facial foam", "mencuci wajah", "sabun wajah", "sabun muka"]):
        return "Cuci Muka"
        
    # 2. Toner
    if any(k in name for k in ["toner", "toning", "pads", "pad"]):
        return "Toner"
    if any(k in desc for k in ["toner wajah", "toner eksfoliasi", "toning"]):
        return "Toner"
        
    # 3. Sunscreen
    if any(k in name for k in ["sunscreen", "sunblock", "uv shield", "spf"]):
        return "Sunscreen"
    if any(k in desc for k in ["sunscreen", "sunblock", "uv shield", "melindungi dari sinar matahari", "melindungi dari paparan sinar matahari"]):
        return "Sunscreen"
        
    # 4. Moisturizer
    if any(k in name for k in ["moisturizer", "moisturizing", "cream", "pelembap", "hydrator", "water cream", "night cream", "day cream", "mattifying cream"]):
        return "Moisturizer"
    if any(k in desc for k in ["pelembap wajah", "krim pelembap", "moisturizer", "menjaga kelembapan", "kelembapan ekstra"]):
        return "Moisturizer"
        
    # 5. Serum (Default/Fallback)
    return "Serum"

def get_recommendations_v2(skin_type):
    # Fetch all products
    res = supabase.table("products").select("*").execute()
    all_products = res.data
    
    # Fetch ingredients
    with open("ingredients.json", "r") as f:
        ingredients_master = json.load(f)["ingredients"]
        
    results = []
    for p in all_products:
        p_ingredients = p.get("ingredients", [])
        product_ingredient_weights = []
        details = []
        for ing_name in p_ingredients:
            master_ing = next((i for i in ingredients_master if i["name"] == ing_name), None)
            if master_ing:
                weight = master_ing["weights"].get(skin_type.lower(), 1)
                product_ingredient_weights.append(weight)
                details.append({"ingredient": ing_name, "weight": weight})
        
        if not product_ingredient_weights:
            s_i = 1.0
        else:
            n = len(product_ingredient_weights)
            s_i = np.prod(np.power(product_ingredient_weights, 1/n))
            
        s_i = s_i * (p.get("rating", 1)**0.2) * (p.get("price", 100000)**-0.1)
        
        results.append({
            **p,
            "wp_score": float(s_i),
            "calculation_details": details
        })
        
    # Normalize score
    total_s = sum(r["wp_score"] for r in results)
    for r in results:
        r["wp_score"] = r["wp_score"] / total_s if total_s > 0 else 0
        
    # Sort all products
    sorted_products = sorted(results, key=lambda x: x["wp_score"], reverse=True)
    
    # Group by steps
    steps = ["Cuci Muka", "Toner", "Serum", "Moisturizer", "Sunscreen"]
    grouped = {step: [] for step in steps}
    
    for p in sorted_products:
        cat = classify_product(p)
        grouped[cat].append(p)
        
    return grouped

if __name__ == "__main__":
    grouped = get_recommendations_v2("dry")
    for step, items in grouped.items():
        print(f"\nSTEP: {step} ({len(items)} items)")
        for i, item in enumerate(items[:3]):
            print(f"  {i+1}. {item['name']} (WP: {item['wp_score']:.4f}, DB Skin Type: {item['skin_type']})")
